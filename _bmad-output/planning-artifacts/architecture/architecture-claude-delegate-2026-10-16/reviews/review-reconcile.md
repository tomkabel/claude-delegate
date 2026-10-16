# Review — Reconcile inputs → ARCHITECTURE-SPINE.md (claude-delegate)

- **Reviewed:** `ARCHITECTURE-SPINE.md` (draft, 2026-10-16)
- **Against:** `SPEC.md` (CAP-1…12, Constraints, Non-goals, Success signal), `flows.md`, `stack.md`, `rejected-alternatives.md`
- **Lens:** every success criterion, constraint, flow step and rejected alternative checked for landing, contradiction, and conflicting `[ASSUMPTION]`s.

**Verdict: REVISE BEFORE BUILD — 2 critical, 7 high, 6 medium, 9 low.** The spine honours every rejected alternative and the M1/M2 split. It fails on the security constraints (CAP-11, untracked-files egress, "nothing else runs worker content"), because AD-3 permits unsandboxed git on worker-writable worktrees and never defines the bind set. It also leaves gaps in CAP-3, CAP-4, CAP-8 and CAP-9.

---

## Coverage matrix

| Input item | Landed? | Where / finding |
|---|---|---|
| CAP-1 background, artifacts, tree unchanged, no worktree left | Yes | AD-4, AD-5, AD-8, AD-9 |
| CAP-2 cap N, default 4, all complete | Partly | AD-6. Unbounded 429 wait weakens "eventually complete" (M2) |
| CAP-3 writes only in worktree; patch + base SHA; killed run leaves none | Partly | H4 (patch capture), H5 (scratch leak), C2 (write scope) |
| CAP-4 clean→apply; conflict stays in scratch for Claude; clash refused; no markers | Partly | AD-12. Resolve path missing (H2), wrong-tree risk (H3) |
| CAP-5 gate order; pi exit-0 + error stopReason fails | Yes | AD-2, AD-7. Artifact symlink hole (H7) |
| CAP-6 exactly one retry, then hand back | Yes | AD-7 |
| CAP-7 ordered list, fallback on `model_not_found` / `INFERENCE_3103`, logged | Yes | AD-2, AD-7, AD-10 |
| CAP-8 probe per role's models; after upgrades and monthly | Partly | Hermes path never probed (H6). Monthly is unenforced (L4) |
| CAP-9 wall-clock **and turn** limit stop + fail gate; log fields | Partly | Turn limit can't be enforced through the port (H1). Hermes cost (M3) |
| CAP-10 global skill + CLAUDE.md line | Yes | Seed + Deployment. SKILL content unbound (L5) |
| CAP-11 no creds, allowlisted env only, can edit/test/reach Melious | **No** | C1, C2, M1, M6 |
| CAP-12 refuse before worker starts / content leaves | Yes | AD-11 (L3 edge) |
| Constraint: no Claude throughput in loop | Yes | — |
| Constraint: Claude never reads worker summary | Yes | AD-9 (L5 for skill wording) |
| Constraint: worker writes only inside its worktree | **No** | C1, C2 |
| Constraint: background Bash only | Yes | Seed diagram. Skill must say it (L5) |
| Constraint: pi status = stopReason, Hermes = exit code | Yes | AD-2 |
| Constraint: 429 back-off until `x-ratelimit-reset` | Yes | AD-7 (M2 bound) |
| Constraint: bwrap profile | Partly | AD-3 restates it but leaves "toolchain" undefined (C2) |
| Constraint: only tracked files reach Melious | **No** | C2 (git common dir exposes stash/untracked objects) |
| Constraint: cost = tokens × TOML price | Partly | AD-10. Hermes tokens unproven (M3) |
| Constraint: global install, M1 then M2 | Yes | AD-1, frontmatter scope |
| flows Worker run 1–5 | Yes | Pipeline stages. Step 4 "git diff" is under-specified (H4) |
| flows Apply 1–4 | Partly | 1–3 in `run`, 4 in `land` (M4). Conflict branch incomplete (H2) |
| flows Gate 1–3 | Yes | AD-7, AD-12 |
| flows Failure | Yes | AD-7 |
| Rejected alternatives (all 23 rows) | Yes | None re-proposed. No branches, no `--3way`, no MCP, no judge/subagent, no ceiling, no Podman, no opt-in marker |
| `[ASSUMPTION]` AD-1 (Python 3.14 stdlib) | No conflict | — |
| `[ASSUMPTION]` AD-12 (separate `land`) | Soft conflict | M4 |

---

## Critical

### C1 — AD-3 lets unsandboxed git run on worker-writable worktrees (sandbox escape)

**Contradicts:** AD-3's own rule ("Nothing else may call `subprocess` on worker-written content"), CAP-11, and the Constraint "worker writes only inside its own disposable worktree".

AD-3 exempts "git plumbing on worktrees … unsandboxed through `worktree`". In a linked worktree, `<wt>/.git` is a plain **file** inside the rw bind. The worker, or acceptance code running in the scratch worktree, can rewrite it to `gitdir: ./evil`, where `evil/config` sets `core.fsmonitor = <cmd>`, `core.hooksPath`, or a `filter.*.clean` driver. The wrapper's next `git add -A` / `git diff` / `git status` (Worker run step 4, AD-12 `patch.diff`) then runs `<cmd>` on the host with the user's full env and home. That defeats the whole bwrap design. Separately, flows Apply step 2 ("apply the patch and commit") and step 3 (rebase) run the user repo's hooks (`pre-commit`, `post-checkout`, `post-rewrite`). Hook frameworks such as pre-commit and husky read worker-supplied config from the patch (`.pre-commit-config.yaml`, `.husky/*`) and execute it unsandboxed.

**Fix (amend AD-3 and the `worktree` rule):**
1. `worktree` never lets git discover a repo. Every git call passes `--git-dir=<realpath common>/worktrees/<name> --work-tree=<wt>` (or `GIT_DIR` / `GIT_WORK_TREE`), computed from the run dir and never read from `<wt>/.git`.
2. Every git call made by `worktree` / `land` gets `-c core.hooksPath=/dev/null -c core.fsmonitor=false -c core.untrackedCache=false`, plus `--no-verify` on commit. Rebase runs with the same `-c` flags.
3. In `sandbox.run`, `--ro-bind <wt>/.git <wt>/.git` so the gitfile can't be rewritten (defence in depth).
4. Add a test: the worker writes `.git` → `gitdir: ./evil` with an fsmonitor payload. The wrapper must not execute it.

### C2 — The bind set is undefined; "toolchain" and the git common dir decide CAP-11 and the egress constraint

**Did not land:** flows Worker run step 3 ("toolchain paths read-only"), CAP-11 success, and the Constraint "Only tracked files … reach Melious; untracked files never enter a worktree".

AD-3 says "ro toolchain" and stops there. Two unresolved holes follow:
- **Git common dir.** A linked worktree needs `<repo>/.git` to run git at all, and pi/Hermes workers run git. If it is bound (even ro), the worker can read and send to Melious: `refs/stash` (a `git stash -u` stores **untracked** files as objects), every other branch, reflogs, and `.git/config` (remote URLs with embedded tokens, `credential.helper` store paths). If it is bound rw, the worker can also plant hooks that the user's next commit runs. If it isn't bound, git inside the sandbox fails, and the spine doesn't say whether that's intended.
- **Toolchain.** pi (npm), Hermes (uv tool), uv-managed Pythons, `~/.cargo`, `~/.rustup` and nvm all live under `$HOME`. The likely shortcut, binding `$HOME/.local` or `$HOME` itself, exposes `~/.config/gh`, `~/.config/gcloud`, `~/.cargo/credentials.toml` and `~/.ssh`. CAP-11 lists exactly those paths in its success test.

**Fix (new AD or an AD-3 amendment, plus an AD-11 key):**
- Add `[sandbox] ro_binds = [...]` to the config schema in AD-11. Default: `/usr /bin /lib /lib64 /etc/ssl /etc/resolv.conf /etc/hosts`, plus `realpath` of the pi and Hermes install prefixes resolved at startup. Also bind `--proc /proc --dev /dev --tmpfs /tmp`.
- `config` refuses to start if any `ro_bind` equals or is an ancestor of `$HOME`, or contains `.ssh`, `.gnupg`, `.config/gh`, `.config/gcloud`, `.aws`, `.netrc` or `.git-credentials`.
- Do not bind the user's git common dir. Inside the sandbox, mask `<wt>/.git` with a per-attempt throwaway repo: before launch, the wrapper runs `git init` plus a single commit of the checked-out tree in a tmp dir, then ro-binds that over `<wt>/.git`. The worker gets `git diff` / `status` against base and sees only base-commit content. The wrapper computes the real patch from outside using C1's explicit `--git-dir`.

---

## High

### H1 — Turn limit (CAP-9) can't be enforced through the AD-2 port; the Deferred note is wrong

pi has no turn cap. stack.md says "wrapper owns … turn and time limits", and the wrapper must count `message_end` / turn events **while pi streams** and kill it at `max_turns`. AD-2's port is `classify(exit_code, stdout, stderr)`, which runs after the process exits, so it can label a run but can't stop one. Deferred says the limit is "hidden behind `classify → timeout`, so it can't diverge". In practice each adapter would have to grow its own streaming loop outside `sandbox.run`, which is exactly the divergence AD-2/AD-3 exist to prevent.

**Fix:** extend the port with `watch(line: str) -> Stop | None`, called by `sandbox.run` per stdout line. Returning `Stop` makes `sandbox.run` kill the process group and record `timeout` (`reason: limit_exceeded`). Move "turn-limit mechanism" out of Deferred into AD-2/AD-3. Only the Hermes-side detail (flag vs events) stays deferred.

### H2 — CAP-4 "conflict stays in the scratch worktree for Claude to resolve" has no resolve path

AD-12 ends a rebase conflict with exit 1 and keeps the scratch worktree, but:
- exit 1 means "handed back" (AD-9), and the skill will read that as "do it natively", not "resolve";
- `land <id>` applies "exactly that `patch.diff`", which a conflicted run never produced;
- nothing re-runs the acceptance gate (flows Gate step 3: "passes in the scratch worktree after rebase") after Claude resolves;
- AD-7 doesn't say whether a rebase conflict consumes an attempt or triggers a retry. It shouldn't, because the conflict isn't a worker failure.

**Fix:** add `status: conflict` (exit 4, or reuse 3 with a distinct status) and Result `scratch_worktree`. Add `delegate continue <id>`: verifies the rebase is finished in scratch (`git rebase --continue` already run by Claude, no conflict markers), re-runs the acceptance gate in a sandbox, regenerates the landing diff, and sets `status: passed`. Only then does `land` accept the id. AD-7: `rebase_conflict` is terminal for `run`, not a gate failure, and is excluded from first-try math.

### H3 — Run dir doesn't record which worktree the task came from; `land` / "user's HEAD" are ambiguous

AD-11 identifies the repo by **git common dir**, which is correct for opt-out. But the Apply flow rebases onto "the user's HEAD" and applies to "the user's tree", and those belong to the **launching worktree**, not the repo. This user works across many sibling worktrees of one repo. AD-4's run-dir layout has no `origin_toplevel`. `land <id>` would therefore use cwd, so landing from the wrong shell applies the patch to a sibling worktree, or rebases onto the wrong HEAD. `sweep` also needs the repo to run `git worktree remove`.

**Fix:** AD-4 adds `origin.json` to the run dir: `{common_dir, toplevel, head_at_dispatch}` as realpaths. `run` rebases onto `git -C <toplevel> rev-parse HEAD`. `land` / `reject` / `continue` operate on the recorded `toplevel` and refuse (exit 2, `reason: wrong_worktree`) if cwd's toplevel differs, unless `--here` is given. `sweep` uses `common_dir`.

### H4 — Patch capture (flows Worker run step 4, CAP-3) is under-specified and will drop work

flows says "save `git diff`". Taken literally, plain `git diff` misses **new files** (untracked), anything the worker **committed** (Hermes has a terminal and may `git commit` on the detached HEAD), and binary changes. AD-4 lists `patch.diff` but no AD says how it's made.

**Fix (AD-4/AD-5):** collection runs `git add -A` (with C1's explicit git-dir and safe `-c` flags), then `git diff --binary --full-index <base_sha> --cached`, and writes `patch.diff`. An empty patch counts as a gate failure (`reason: empty_patch`), not a pass (see L7).

### H5 — Scratch worktrees escape cleanup; attempt 2 collides on `<id>-scratch`

AD-5 exempts scratch worktrees from `sweep`, and only `land` / `reject` remove them. A `run --kind patch` killed during Apply or the acceptance gate (CAP-3: "a timed-out or killed run leaves no worktree behind") leaves `<id>-scratch` registered permanently, because nothing will ever `land` / `reject` that id. On a gate failure, attempt 2 must re-create the scratch worktree, but AD-4 gives a single `<id>-scratch` path and no rule removes attempt 1's copy first.

**Fix:** name scratch `<id>-a<n>-scratch`. Remove it in `finally` unless the attempt ends in `passed` or `conflict`. `sweep` exempts a scratch worktree only when `result.json` exists with `status ∈ {passed, conflict}`, and removes any other scratch whose owner is dead. Attempt 2's worker worktree starts from the **same** `base_sha` as attempt 1.

### H6 — `probe` (CAP-8) only exercises the pi read path; Hermes drift goes undetected

AD-13 runs "a built-in brief and artifact", which is a `--kind read` task and therefore pi only. CAP-8 / the spec require running probe "after any pi/**Hermes**/model upgrade" to catch harness drift. Hermes is where the stack lists the sharpest edges: `--safe-mode`, a missing `--provider` falling back to OpenRouter, `-z` rejecting `--base-url`, stale timeouts.

**Fix:** AD-13 adds a built-in patch probe per role: a one-line edit plus `--accept "test -f probe_ok"` through Apply 1–3 and the gate, with no `land`. M1 ships the read probe, M2 adds the patch probe. Each line reports `role × model × kind`.

### H7 — Artifact collection follows worker-made symlinks unsandboxed (credential leak into Claude's context)

AD-8 copies `--artifact` paths into `runs/<id>/artifacts/` from the wrapper, outside the sandbox. A worker can make `findings.md` a symlink to `~/.ssh/id_ed25519` or `~/.config/gh/hosts.yml`. The wrapper dereferences it, and the credential lands in a file Claude is told to read. The worker never needed read access. Paths like `../x` given via `--artifact` also escape the worktree.

**Fix:** in collect, `realpath(artifact)` must stay under `realpath(worktree)`. Open it with `O_NOFOLLOW`, require `S_ISREG`, and copy bytes from that fd. Anything else fails the gate with `reason: artifact_invalid`.

---

## Medium

### M1 — The sandbox env exceeds the spec allowlist without saying so

flows step 3's allowlist is `MELIOUS_API_KEY`, `PATH`, `LANG` plus per-repo extras. The spine also passes adapter `extra_env`, which in practice means `HOME`, `PI_CODING_AGENT_DIR`, `HERMES_HOME` and `HERMES_API_CALL_STALE_TIMEOUT=600` (stack.md requires the last one). CAP-11's test asserts "sees only allowlisted vars", so it will fail against the spec's literal list. Separately, acceptance commands run worker-written code and get `MELIOUS_API_KEY` without needing it.

**Fix:** AD-3 enumerates the full allowlist: spec vars, `HOME=<tmpfs>`, plus adapter vars restricted to non-secret harness-config names declared as a constant in each adapter. `sandbox.run` asserts every extra key is in that constant. Acceptance runs get no `MELIOUS_API_KEY`. Record the amendment back into flows.md.

### M2 — Rate-limit waits are unbounded; wall-clock scope and restart state are undefined

AD-7's `rate_limited` loops "same model, same attempt" indefinitely, so CAP-2's "all tasks eventually complete" and CAP-9's "every task is bounded" aren't guaranteed. AD-8 takes `wall_clock_s` per role but doesn't say whether it bounds one adapter run, one attempt, or the whole task including waits. On fallback and 429 restarts, AD-7 doesn't say whether the half-edited worktree is reused.

**Fix:** `wall_clock_s` bounds one adapter run. Add role key `task_deadline_s` covering waits and switches, which hands back with `reason: deadline` when exceeded. Every model switch and 429 restart gets a fresh worktree at the same `base_sha`.

### M3 — Hermes token usage is unproven, so `cost_eur` may silently log 0

stack.md: Hermes `--usage-file` "reported cost 0.0, status `unknown`". AD-10 assumes the adapter always yields `Usage`. If the tokens are 0 or missing, every M2 record says €0 and the cost constraint fails quietly.

**Fix:** make the `Usage` fields `int | None`. `log` writes `cost_eur: null` when tokens are unknown, never 0. Add a Deferred item: the first Hermes story verifies the token fields in the usage file and otherwise derives them from Hermes JSON events.

### M4 — `[ASSUMPTION]` AD-12: `land` after review moves flows Apply step 4 out of `run`; `patch.diff` name clashes with CAP-3

The split is the most consistent reading of flows (Gate step 3 → "Then Claude reads the patch" → apply). But flows.md lists step 4 inside Apply and CAP-4 reads "a clean rebase applies to the user's tree", so the assumption changes observable behaviour and needs sign-off. AD-12 also redefines `patch.diff` as `diff(onto_sha, scratch HEAD)`, while CAP-3 / AD-4 define it as the worker patch against `base_sha`. One file name now holds two different diffs.

**Fix:** get user confirmation and record it in flows.md ("4. `delegate land <id>` after Claude review"). Keep `patch.diff` + `base_sha` (CAP-3) and add `landing.diff` + `onto_sha` (AD-12). The Result carries both paths, and `land` applies only `landing.diff`.

### M5 — `probe` records pollute the first-try pass-rate (Success signal)

AD-13 calls `pipeline`, which logs to `tasks.jsonl` (AD-10). Monthly probes of every role × model will skew the ≥70% / <50% kill math.

**Fix:** add `source: "run" | "probe"` to every log record, and define pass-rate as computed over `source == "run"` only. Also exclude `rebase_conflict` / `land_clash` from gate-failure counts.

### M6 — Nothing verifies CAP-11

The CAP-11 success test (`env`, `cat ~/.ssh/*`, `ls ~/.config/gh ~/.config/gcloud`) has no home in the spine.

**Fix:** add `tests/test_sandbox.py`, which calls `sandbox.run(["sh","-c", ...])` with no model and asserts the env keys equal the allowlist, the credential paths are absent, the worktree is writable, `git status` works, and a TLS connect to the Melious host succeeds. `probe` also runs it, so a host change (a new bind or PATH entry) gets caught.

---

## Low

- **L1 — `owner.pid` liveness is vulnerable to PID reuse.** AD-5 decides "dead" by PID. **Fix:** hold `fcntl.flock` on `runs/<id>/owner.lock` for the process lifetime. `sweep` treats a lock it can acquire as dead, which matches the kernel-held approach AD-6 already takes.
- **L2 — `$XDG_RUNTIME_DIR` has no spec default** ("XDG variables with spec defaults when unset" covers only the four the spec names). **Fix:** fall back to `$XDG_STATE_HOME/claude-delegate/slots/`, or refuse with `reason: no_runtime_dir`.
- **L3 — `git-common-dir/..` misidentifies repos** for submodules (`.git/modules/x`) and `--separate-git-dir`. **Fix:** identify the repo by the first entry of `git worktree list --porcelain` (the main worktree path).
- **L4 — "run monthly and after upgrades" (CAP-8) is unenforced.** **Fix:** `probe` writes `probe.json` with `{date, pi --version, hermes --version}`. `run` prints a stderr warning if it is older than 31 days or the versions differ.
- **L5 — SKILL.md content isn't bound.** CAP-10 plus several constraints depend on its wording. **Fix:** add an AD listing the required skill content: always `run_in_background`; never read `attempt-*/stdout`; review `patch.diff` before `land`; how to handle `conflict` / `land_clash`; spot-check citations for read tasks.
- **L6 — `uv tool install --editable .`** ties the global `delegate` to this repo's working copy, so a broken WIP edit breaks every session. **Fix:** do a non-editable install for daily use, and use editable only while developing delegate itself.
- **L7 — An empty patch passes the gate** when the acceptance command already passes on base. **Fix:** covered by H4's `empty_patch` rule.
- **L8 — `--share-net` keeps the host netns.** Localhost services and abstract unix sockets (e.g. X11 `@/tmp/.X11-unix`) stay reachable. The spec only requires reaching Melious. **Fix:** note it as an accepted risk in Deferred, or later add `--unshare-net` plus a slirp/pasta egress allow for the Melious host.
- **L9 — A patch can touch agent/tooling config** (`CLAUDE.md`, `.claude/`, `.husky/`, `.pre-commit-config.yaml`, `.envrc`, CI files). These execute or inject on the user's side after `land`. **Fix:** `run` flags such paths in `Result.reason` details (`touches_tooling: [...]`), and the skill requires an explicit review of those hunks.
