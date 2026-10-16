# Review — ARCHITECTURE-SPINE (claude-delegate), rubric lens

Reviewed: `ARCHITECTURE-SPINE.md` (draft, 2026-10-16) against `SPEC.md`, `flows.md`, `stack.md`, `rejected-alternatives.md`.
Lens: are the M1/M2 divergence points fixed, are AD Rules enforceable and do they prevent their stated divergence, can Deferred items let units diverge, are all capabilities covered, and is any dimension (deployment, environments, operations) silent?

## Verdict

**Not ready. Revise before epics.** The pipeline/port/state-machine skeleton is sound, and every CAP maps to a module. Four critical gaps remain:

- AD-3's own exception (unsandboxed git on worktrees) is a sandbox escape.
- The patch extraction rule drops new files.
- Worktree and scratch identity across retries, fallbacks and rate-limit re-runs is undefined, which is exactly where M1 and M2 will diverge.
- The sandbox's view of the repo's `.git` is unspecified.

Two Deferred items (turn limit, 429) claim they "can't diverge", but the AD-2 port signature cannot carry what they need.

## Rubric scorecard

| Check | Result |
|---|---|
| Every real M1/M2 divergence point fixed | **Partial.** Missing: per-run worktree identity, scratch per attempt, rebase-conflict vs retry, patch extraction command, `.git` binding, toolchain binds, dependency bootstrap, failure-output format |
| Every AD Rule enforceable | **Mostly.** AD-3 contradicts itself (C1). The AD-2 signature is too narrow (H2). The AD-11 identity formula is wrong for submodules (H6). The module graph contradicts AD-10 (M9) |
| Each Rule prevents its stated divergence | AD-5 does not prevent leaks for scratch (C4, M6). AD-6 is fine. AD-7 does not cover rebase conflict or re-run worktrees (C4, H1) |
| Deferred cannot cause divergence | **Fails** for turn limit and 429 (H2). Run-dir retention interacts with unbounded scratch retention (M6) |
| Every SPEC capability covered | All 12 mapped. CAP-8 is only half-covered (H4). CAP-11 has no verification rule (H3, M10). CAP-4 "resolve then land" has no path (H1) |
| Silent dimensions | Environments (dev vs installed), operations (key provisioning, status/inspection, preflight, upgrades) and dependency bootstrap are silent. Deployment is covered (one paragraph) |

---

## Critical

### C1 — Unsandboxed git on worker-written trees is a host code-execution path (AD-3, AD-12)

**Problem.** AD-3 says "Nothing else may call `subprocess` on worker-written content", then exempts "git plumbing on worktrees". Apply steps 2–3 (`git commit`, `git rebase` in scratch), `git diff` on the worker worktree, and `land`/`sweep` all run unsandboxed on trees the worker controls. Concrete escapes:

- The worker adds a `repo: local` hook to `.pre-commit-config.yaml`. The wrapper's scratch `git commit` runs the user's pre-commit framework on the host. `pre-rebase` and `post-rewrite` hooks fire the same way.
- The worker rewrites the worktree's `.git` file to point at a gitdir it authored, with `core.fsmonitor`, `diff.external` or `core.hooksPath` set. The wrapper's next `git diff` or `git status` executes it.
- `commit.gpgsign=true` in the user's config pops pinentry, or fails, inside a background task.

**Fix.** Add to AD-3: every git call that touches a worktree goes through one `worktree.git(wt, *args)` helper, which:

- uses the gitdir recorded at creation (`--git-dir=<common>/worktrees/<name> --work-tree=<wt>`) and never reads the worktree's `.git` file;
- always passes `-c core.hooksPath=/dev/null -c core.fsmonitor=false -c commit.gpgsign=false -c diff.external= `;
- adds `--no-verify` to commit and `--no-ext-diff --no-textconv` to diff;
- runs with `GIT_CONFIG_NOSYSTEM=1`.

Ban direct `subprocess` git outside this helper. A lint or test can enforce that with a grep for `"git"` outside `worktree.py`.

### C2 — The sandbox's view of the user repo's `.git` is unspecified (AD-3)

**Problem.** A linked worktree needs `<repo>/.git` (objects, refs) and `<repo>/.git/worktrees/<name>` (index, HEAD) to run any git command. pi and Hermes both use git heavily. AD-3 binds only "rw worktree, ro toolchain", which leaves two choices:

- One implementer binds the common dir rw so git works. The worker can then write `<repo>/.git/hooks/*` or `<repo>/.git/config`, giving host RCE the next time the user commits.
- Another binds nothing, so the worker's git is broken and first-try pass rates drop.

**Fix.** Pin it in AD-3:

- `<common>` is `--ro-bind`.
- `<common>/worktrees/<name>` is `--bind` (rw).
- `extensions.worktreeConfig` must be off in the common config, so a worker-written `config.worktree` is ignored.

Add a CAP-11 test: the worker runs `touch <common>/hooks/x`, which must fail, and `git status`, which must succeed.

### C3 — "Save `git diff` as a patch" drops every new file the worker created (AD-4, AD-12, flows Worker run step 4)

**Problem.** Plain `git diff` in the worker worktree omits untracked files, so a Hermes task that adds `foo_test.py` loses it silently. Binary files and mode changes are also lost unless `--binary` is used. One implementer will write `git diff`, another `git add -A && git diff --cached`. That is a correctness divergence on the core M2 artifact.

**Fix.** Make it a Rule in AD-12. Extraction is:

- `git add -A`, respecting `.gitignore`;
- then `git diff --cached --binary --full-index <base_sha>` via the C1 helper;
- `patch.diff` for land is `git diff --binary --full-index <onto_sha> <scratch HEAD>`.

Add a fixture test where the worker creates a new file and a binary file, and both survive land.

### C4 — Worktree and scratch identity across re-runs is undefined; the retry arrow contradicts flows (AD-4, AD-5, AD-7, pipeline diagram)

**Problem.** Four rules conflict:

- AD-7 re-runs on `model_unavailable` and `rate_limited` with the *same attempt number*.
- AD-4 names worker worktrees `<id>-a<n>`. A fallback re-run either collides with that name or reuses a tree the failed model already half-edited.
- The diagram routes `decide → run`, which skips `provision`, but flows step 5 deletes the worker worktree right after collect.
- Patch attempt 2 needs a new scratch, but AD-4 has one `<id>-scratch` that only `land`/`reject` may remove, and sweep exempts scratch. Attempt 1's scratch therefore either collides or is orphaned forever.

**Fix.**

1. Every worker invocation provisions a fresh worktree from `base_sha` (fixed once per task, at dispatch). Name it `<id>-a<n>-r<k>`, where k counts fallback and rate-limit re-runs. Redraw the loop as `decide → provision`.
2. Scratch becomes `<id>-a<n>-scratch`. The pipeline removes a failed attempt's scratch, unless it is the kept `rebase_conflict` scratch. On final hand-back after a gate failure, remove it too.
3. Sweep removes scratch whose `result.json` status is not `passed` or `rebase_conflict` and whose owner is dead.

---

## High

### H1 — Rebase conflict sits outside the state machine, and "resolve" has no landing path (AD-7, AD-12, CAP-4)

**Problem.** AD-12 ends a conflicting run with exit 1 `rebase_conflict`, and AD-7 never mentions it. One unit will treat it as a gate failure and retry, another will hand back. CAP-4 says Claude may *resolve* the conflict in scratch, but `land <id>` applies a `patch.diff` that was never produced for a conflicted run, and acceptance never ran.

**Fix.**

- In AD-7: `rebase_conflict` goes straight to hand-back. No retry, since a new worker run rebases onto the same HEAD.
- In AD-12: `land <id>` on a `rebase_conflict` run requires that no rebase is in progress in scratch. It then recomputes `onto_sha` and `patch.diff`, runs the acceptance gate via `sandbox.run`, and only then applies. This also explains the `land → sandbox` arrow, which is otherwise unexplained.

### H2 — The AD-2 port cannot carry what Hermes and the Deferred items need, so "can't diverge" is false

**Problems.**

- **Hermes usage.** Token counts come from `--usage-file`. `classify(exit_code, stdout, stderr)` cannot read a file, and AD-3 puts HOME on an empty tmpfs that is gone after exit. M2 will widen the port ad hoc.
- **429 reset.** AD-7 waits until `x-ratelimit-reset` "if the adapter parsed it", but `(Outcome, Usage)` has no field for it.
- **Turn limit.** pi's stack flags have no max-turns option. Enforcing it means counting JSON events live and killing the process, which needs a streaming hook in `sandbox.run`. AD-2 and AD-3 have none. Deferring this changes the port shape later.
- **AD-3 contradiction.** `prepare` "writes its throwaway agent dir", but bwrap's tmpfs starts empty.

**Fix.** Amend AD-2/AD-3:

- `agent_home` is a host dir, `runs/<id>/attempt-<n>/home` (or under `$XDG_RUNTIME_DIR` if it holds a literal key, see M12). It is `--bind`-mounted as HOME and deleted after `classify`.
- `classify(exit_code, stdout, stderr, agent_home) -> (Outcome, Usage, retry_after_s | None)`.
- `sandbox.run(..., on_line=adapter.watch)`, where `watch(line) -> Outcome | None` lets an adapter stop a run (turn limit). Default is `None`.

Remove the turn-limit and 429 bullets from Deferred, or reword them to "values adapter-local, port fixed".

### H3 — Toolchain binds are unspecified; harness binaries live under `$HOME`; no fail-closed rule (AD-3, AD-11)

**Problem.** "ro toolchain" names no paths. pi (npm global) and Hermes (uv/pip) usually sit under `~/.local`, `~/.npm-global`, `~/.nvm` or `~/.cargo`, right next to `~/.npmrc`, `~/.cargo/credentials.toml` and `~/.config/gh`. Implementers will bind `$HOME/.local` or all of `$HOME`, breaking CAP-11. DNS and TLS (`/etc/resolv.conf`, which can point into `/run/systemd/resolve`, plus `/etc/ssl`), `/proc`, `/dev` and `/tmp` are also unstated. Nothing says what happens when bwrap fails, for example when unprivileged user namespaces are disabled. A "fallback to unsandboxed" is the predictable divergence.

**Fix.**

- Add `[sandbox] ro_binds = [...]` to AD-11, with defaults `/usr /etc /opt /run/systemd/resolve` plus the resolved harness install dirs. Never bind `$HOME` itself. Always use `--proc /proc --dev /dev --tmpfs /tmp`.
- Rule: if the bwrap preflight fails, refuse with `reason: sandbox_unavailable`, exit 2. Never run unsandboxed.
- Make the CAP-11 check (`env`, `cat ~/.ssh/*`, `ls ~/.config/gh ~/.config/gcloud`) a required integration test and a step of `probe` (see H4). It costs nothing because no model call is needed.

### H4 — `probe` exercises only one harness; role→kind is undefined (AD-13, AD-2, CAP-8)

**Problem.** AD-13 runs "a built-in brief and artifact", which is a read task, so pi only. Hermes drift, which is CAP-8's main concern after Hermes upgrades, is never probed. Roles and kinds are orthogonal (`--kind patch --role bulk` is legal), so "each role × each model" doesn't say which harness runs.

**Fix.** Probe runs each role × model × kind it is configured for:

- read: built-in artifact brief through pi;
- patch: a trivial edit with `--accept 'test -f probe.txt'` through Hermes, including scratch and rebase.

Add the sandbox leak check from H3. In M1 only the read leg exists, and M2 adds the patch leg by rule.

### H5 — Dependency bootstrap for worktrees is silent (AD-3, CAP-11, egress constraint)

**Problem.** Worktrees contain only tracked files: no `.venv`, `node_modules` or build caches. HOME is empty. Acceptance commands and worker test loops fail, or reinstall everything on every run. The tempting fix is to ro-bind the user's untracked `.venv` or `node_modules`, but then untracked content becomes readable and can reach Melious, which violates the "only tracked files reach Melious" constraint.

**Fix.** Add a per-repo key `[repos."<path>"] setup = "<cmd>"` (e.g. `uv sync`, `npm ci`). It runs in `sandbox.run` after provision and before the worker. Shared package caches come only from explicit `cache_binds` under `$XDG_CACHE_HOME/claude-delegate/pkg/`, never from the user's tree. Rule: no bind may expose untracked files of the user repo.

### H6 — Opt-out identity misses submodules and nested paths (AD-11, CAP-12)

**Problem.** For a submodule, `git-common-dir` is `<parent>/.git/modules/<x>`, so `/..` yields `<parent>/.git/modules`. That matches neither the submodule path nor the parent, and an opted-out parent's submodules slip through. Repos created with `--separate-git-dir` break the same way. Exact-equality matching can't express "everything under `~/work/employer/`". `~` expansion in TOML is unstated.

**Fix.** Refuse if any expanded and realpath'd `opt_out` entry is equal to, or an ancestor of, any of these:

- `realpath(--show-toplevel)`;
- `realpath(--show-superproject-working-tree)`, if non-empty;
- `realpath(--git-common-dir)`.

Expand `~` with `os.path.expanduser`. Add tests for submodule, linked worktree, subdirectory and nested-under-opted-out-dir.

### H7 — Artifact collection follows worker-controlled symlinks outside the sandbox (AD-8)

**Problem.** The wrapper copies `--artifact` paths into `runs/<id>/artifacts/` unsandboxed. If the worker makes `report.md` a symlink to `~/.ssh/id_ed25519`, the host secret lands in the run dir that Claude reads and may quote back. A `..` in `--artifact` has the same effect.

**Fix.** In AD-8:

- reject `--artifact` values that are absolute or contain `..`;
- at collect time, open with `O_NOFOLLOW` and require a regular file whose `realpath` is inside the worktree;
- otherwise the gate fails with `artifact_invalid`.

---

## Medium

### M1 — Rate-limit waits are unbounded (AD-7, CAP-9)

`rate_limited → wait → same attempt` has no cap, so a persistent 429 makes a task run forever, against CAP-9's "every task is bounded". **Fix:** add a task-level `max_rate_limit_wait_s` (role TOML, default e.g. 900). When it is exceeded, hand back with `reason: rate_limited`.

### M2 — Run dir doesn't record the repo; ordering and PID reuse in sweep (AD-4, AD-5)

`land <id>`, `reject <id>` and `sweep` operate on worktrees registered in *some* user repo, but the run dir records no repo path. Each will either guess from cwd or diverge. Two further problems:

- `owner.pid` must be written before `git worktree add`, or a concurrent sweep can remove a just-created tree.
- A bare PID can be reused, so a dead owner can look alive.

**Fix.**

- Add `repo` (realpath toplevel) and `owner` (`pid` plus `/proc/<pid>/stat` start time) to the AD-4 layout.
- Write `owner` first.
- `land`/`reject`/`sweep` always use the recorded repo.
- Sweep tolerates "already removed" errors so concurrent sweeps don't fail.

### M3 — Log granularity loses re-run cost and review outcome (AD-10, success signal)

One record per attempt with one `model` field cannot represent a fallback re-run or a rate-limit re-run, each of which burns tokens on a different model. `cost_eur` will be wrong or summed inconsistently. The kill criterion ("review plus redo costs more than native") needs land/reject outcomes, which are never logged. **Fix:**

- Write one record per worker *run*: `id, attempt, run, model, …`. First-try = `attempt == 1` and the gate passed.
- Add `event: run | land | reject` records to the same file, using the same flock.

### M4 — "Failure output appended to the brief" is undefined (AD-7, CAP-6)

Neither the source nor the size is specified. M1 has artifact-missing messages and M2 has acceptance output that can be megabytes, so each unit will invent its own. **Fix:** `failure_summary = reason + last 8 KiB of (acceptance stdout+stderr | harness stderr)`, built only in `pipeline.decide` and appended under a fixed `## Previous attempt failed` heading.

### M5 — Crash and signal exits collide with "handed back" (AD-9)

An uncaught exception exits with a traceback and code 1, which Claude reads as `handed_back`. There is no rule that the `Result` line is printed on SIGTERM or a crash. **Fix:**

- Exit `4` means `internal_error`.
- `cli.main` wraps everything and always emits a `Result` line (`status: error`, `reason: internal_error | signal`).
- `result.json` is written in the same path.

### M6 — Scratch worktrees accumulate without bound (AD-5, Deferred retention)

Scratch is exempt from sweep and removed only by `land`/`reject`. Every `passed` patch Claude never lands, and every `rebase_conflict` Claude abandons, stays registered in the user's `git worktree list` forever. **Fix:** sweep removes scratch older than `scratch_ttl_s` (TOML, default 7 days) and marks `result.json` `expired`. Keep run dirs per the existing Deferred item.

### M7 — Land semantics need four more pins (AD-12)

1. State the base: `base_sha` = the target repo's `HEAD` at dispatch. Uncommitted edits are never included.
2. State that acceptance ran against `onto_sha`. If HEAD has moved since, `land` re-runs acceptance or reports `stale: true` in the Result. Pick one.
3. Make land idempotent: if `result.json` says `landed`, a second land exits 0 without re-applying, instead of failing `--check` with a misleading exit 3.
4. Take an `flock` on `runs/../land-<repo-hash>.lock` so two concurrent lands into one tree serialize.

### M8 — Network residual of `--share-net` is undocumented (AD-3, CAP-11)

`--share-net` gives the worker the host's network namespace. That includes localhost services, the LAN and tailnet hosts (for example the self-hosted services on `asus`), and abstract unix sockets. SPEC accepts "network allowed (Melious)", but CAP-11 promises the worker "cannot reach the user's credentials", and unauthenticated local services are reachable. **Fix:** either add an explicit accepted-residual line to AD-3 (localhost, LAN and tailnet are reachable; no allowlisting in v1), or move to `--unshare-net` with `pasta` and a Melious-only egress rule. Adding the residual line is the lazy, honest option.

### M9 — Module graph contradicts the ADs (Invariants diagram)

- AD-10 computes `cost_eur` from TOML prices "only in `log`", but there is no `log → config` arrow and infrastructure modules may not import each other.
- The `land → sandbox` arrow has no use under AD-12. It does under H1.
- No module owns Apply steps 1–3 (scratch, apply, commit, rebase), sweep, or the guard.

**Fix:** state that `pipeline` passes prices into `log.append(record, prices)`. Assign scratch, rebase and sweep to `worktree`, and the guard to `pipeline`.

### M10 — Environments and operations are silent

- **Key provisioning.** Where `MELIOUS_API_KEY` comes from (exported in the shell Claude Code inherits? read from a file?) is unstated. Missing key → refuse with `reason: no_api_key`.
- **Dev vs installed.** `uv tool install --editable .` means in-flight background tasks run whatever is mid-edit in this repo. State the rule: editable for development, a non-editable reinstall for real use, or accept the risk explicitly.
- **Inspection.** No `delegate status` or list exists. Claude has to know task ids from Result lines. At minimum, the skill documents `ls $XDG_STATE_HOME/claude-delegate/runs` and `result.json`.
- **XDG_RUNTIME_DIR.** It has no spec default (Conventions says "spec defaults when unset"). Fall back to `$XDG_CACHE_HOME/claude-delegate/run` with mode 0700.
- **Config evolution.** Schema errors refuse to start, but there is no `version` key. Add `schema = 1`.
- **CAP-11 verification.** The Tests convention covers only adapter fixtures. Add `tests/test_sandbox.py` running real bwrap, and the probe step from H3.

### M11 — AD-12 changes a binding flow; the assumption needs sign-off

flows.md Apply step 4 is part of the run, and the spine says flows sequences are binding. AD-12 moves step 4 to a separate `land` command. The motivation (Claude reviews before the tree changes) is good. **Fix:** get explicit user sign-off on the `[ASSUMPTION]` and amend flows.md, or the spine contradicts its own first paragraph.

### M12 — Hermes profile may persist a literal API key (AD-2, AD-4)

If the Hermes custom provider cannot reference an env var the way pi's `models.json` does (`"$MELIOUS_API_KEY"`), `prepare` writes the key to disk inside the run dir under `$XDG_STATE_HOME`, which is kept forever. **Fix:** rule that agent homes containing secrets live under `$XDG_RUNTIME_DIR` (tmpfs, 0700) and are deleted in `finally`. Prefer env references when the harness supports them.

---

## Low

- **L1 — AD-4 layout omits files other ADs require:** `onto_sha` (AD-12), `repo`/`owner` (M2), attempt `home/` (H2). Make AD-4 the single list.
- **L2 — Acceptance limits:** AD-8 says limits come from the role, but no key covers the acceptance command's wall-clock. Add `accept_wall_clock_s`. Also have `classify` distinguish `turn_limit` from `timeout` in the log (same transition), or first-try analysis can't separate them.
- **L3 — Melious base URL:** not a config key. Both adapters will hardcode it, possibly differently. Add `melious_base_url` to TOML, or one constant in `task`.
- **L4 — Stack table:** bubblewrap `0.13.1` is identical to uv `0.13.1`. Likely a copy error; verify with `bwrap --version`.
- **L5 — Guard scope:** AD-11 runs the guard before `sweep`, so `delegate sweep` refuses inside an opted-out repo for no benefit. Scope the guard to `run` and `probe`. Define the non-git cwd case as `refused`, `reason: not_a_repo`.
- **L6 — Status vocabulary:** Conventions lists `passed`/`handed_back`/`refused` only. Add `landed`, `rejected`, `expired`, `error` (from M5, M6, M7).
- **L7 — CAP-10 skill contract:** AD-8 doesn't require the skill to mandate `run_in_background`. Foreground Bash has a hard 10-minute cap and Hermes runs are measured at ~1,000 s. Add it to AD-8 as a skill obligation.
- **L8 — Process-group kill:** with `--new-session` inside bwrap, the child is not in the wrapper-created process group. State that killing bwrap plus pid-namespace teardown (`--unshare-pid`, `--die-with-parent`) is the mechanism, so nobody "fixes" it with `os.killpg` on the wrong group.
- **L9 — Filters:** the user's own clean/smudge filters (git-lfs, git-crypt) run on worker content during wrapper git calls. Add `-c filter.*` neutralization to the C1 helper, or note LFS repos as unsupported.

---

## Capability coverage

| CAP | Mapped | Gap |
|---|---|---|
| 1 | yes | H7 (artifact symlinks) |
| 2 | yes | none (AD-6 enforceable) |
| 3 | yes | C3, C4 |
| 4 | yes | H1, M7, M11 |
| 5 | yes | C1 (acceptance runs sandboxed, but its git setup does not) |
| 6 | yes | C4, H1, M4 |
| 7 | yes | C4 (re-run worktree), M3 (switch cost) |
| 8 | partial | H4 |
| 9 | yes | H2 (turn limit), M1, M3 |
| 10 | yes | L7 |
| 11 | partial | C2, H3, H5, M8 |
| 12 | partial | H6 |
