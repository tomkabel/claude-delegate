# Adversary review — ARCHITECTURE-SPINE (claude-delegate)

**Lens:** build two units one level down. Each one follows every AD exactly, yet the two don't work together. Every such pair is a hole, and each finding proposes an AD tightening.
**Inputs checked:** SPEC.md, flows.md, stack.md, rejected-alternatives.md.

**Verdict: REVISE.** 3 critical, 7 high. The pipeline shape is sound. Failures cluster in four places: who owns the scratch worktree, which repo or worktree a run belongs to, the adapter↔sandbox port signatures, and running unsandboxed git on worktrees the worker wrote.

---

## Critical

### C1. Unsandboxed git plumbing runs on worker-written content, so the sandbox can be escaped
- **Pair:** `sandbox` story (AD-3: the worker runs in bwrap) × `worktree` story (AD-3: "git plumbing on worktrees runs unsandboxed").
- **Clash:** the worker can write anything inside its worktree, including the `<wt>/.git` file.
  - It rewrites that file to `gitdir: <wt>/fake` and plants `fake/config` with `core.fsmonitor = sh -c '…'`. The collect step's unsandboxed `git diff` then runs that command as the user, outside bwrap.
  - Separately, Apply step 2 ("apply the patch and commit") and step 3 (rebase) run the user repo's hooks unsandboxed. Hook managers such as husky or lefthook run scripts that the patch itself just modified.
  - Both stories are AD-compliant, and together they give the worker code execution with full credentials. That defeats CAP-11.
- **Fix (AD-3 / AD-5):**
  - `worktree` never trusts the worktree's `.git` file. Every call is `git --git-dir=<common>/worktrees/<name> --work-tree=<wt> -c core.fsmonitor=false -c core.hooksPath=/dev/null -c diff.external= …` with `GIT_CONFIG_NOSYSTEM=1`.
  - Commits use `commit --no-verify`, and rebase runs with hooks disabled.
  - Before any plumbing runs, verify that `<wt>/.git` still has the content `worktree` wrote, and fail the attempt as `harness_error` if it doesn't.
  - Add to AD-3: "Unsandboxed git may read worker-written trees only with the hardened invocation in `worktree.git()`. No other module calls git."

### C2. Two definitions of "the repo": the guard uses the common dir, while land and rebase need the invoking worktree
- **Pair:** guard story (AD-11: repo = `realpath(git-common-dir)/..`) × `land` story (AD-12: apply "onto the working tree").
- **Clash:**
  - The user works from linked worktrees (`matxteacher-epic7` etc.). All of them share one common dir, so a story that reuses AD-11 identity for provisioning and landing targets the *main* worktree: it rebases onto main's HEAD and runs `git apply` into main's tree.
  - Another story that uses `git rev-parse HEAD` in cwd targets the linked worktree. Both are compliant.
  - AD-4's run-dir list also records no repo path at all, so `land <id>`, `reject <id>` and `sweep` (which can run from any cwd) cannot find the repo that has the worktree registered.
- **Fix (AD-4 / AD-11):**
  - Define two fields, written to `runs/<id>/repo.json` at provision time:
    - `repo_id` = AD-11 common-dir identity, used only for opt-out and `[repos.*]` lookup.
    - `work_tree` = `realpath(git rev-parse --show-toplevel)` of the invoking cwd, whose HEAD is the base and onto-SHA and whose tree is the land target.
  - `land`, `reject` and `sweep` read `repo.json` and ignore cwd.
  - `land` refuses with exit 2 when invoked from a different `work_tree`. That's cheap insurance against landing into the wrong sibling.

### C3. Patch retry collides with the scratch worktree, and scratch can leak on kill
- **Pair:** `pipeline.decide` (AD-7: gate fail → attempt 2) × scratch lifecycle (AD-4 single path `<id>-scratch`; AD-5 "only `land`/`reject` remove scratch"; scratch exempt from sweep).
- **Clash:**
  - In patch mode, attempt 1's acceptance runs in `<id>-scratch` and fails. Attempt 2 must create `<id>-scratch` again. AD-5 forbids the pipeline from removing the old one, so a compliant pipeline either crashes on `worktree add` or reuses a dirty tree.
  - Scratch isn't created through AD-5's context manager. A SIGTERM, timeout or `kill -9` during rebase or acceptance therefore leaves a scratch that sweep skips forever. That breaks CAP-3's "a timed-out or killed run leaves no worktree behind".
  - `patch.diff` and `base_sha` are per-run in AD-4, so attempt 2 overwrites the evidence from attempt 1.
- **Fix (AD-4 / AD-5):**
  - Scratch is per attempt: `<id>-a<n>-scratch`.
  - Scratch is created through the same context manager as worker worktrees. Its `finally` removes it *unless* the run ends with that scratch designated as kept (`status: passed` or `reason: rebase_conflict`), which is recorded in `result.json.scratch_worktree`.
  - Sweep treats a scratch whose owner is dead and which `result.json` doesn't name as an orphan.
  - Move `patch.diff`, `base_sha` and `onto_sha` under `attempt-<n>/`. `result.json.patch` points at the final one.

---

## High

### H1. `sweep` races live runs (owner.pid ordering and PID reuse)
- **Pair:** process A provisioning a run × process B starting up and running sweep (AD-5).
- **Clash:**
  - AD-4/5 don't order "create worktree" against "write owner.pid". If A adds the worktree first, B's sweep finds no live owner and removes A's worktree mid-run.
  - After a reboot or a long uptime, a reused PID makes a dead run look alive, and its worktree leaks.
- **Fix (AD-5):**
  - Replace `owner.pid` with `owner.lock`, held via `fcntl.flock` for the whole process lifetime. This uses the same kernel-held reasoning as AD-6.
  - Order is fixed: mkdir the run dir → take `owner.lock` → write `repo.json` → create the worktree.
  - Sweep removes a worktree only if `flock(LOCK_EX|LOCK_NB)` on its `owner.lock` succeeds, or if the run dir doesn't exist and the worktree is older than 10 min.

### H2. Adapter port signatures can't carry what the stories need
- **Pair:** `adapters/hermes` × `sandbox` × `pipeline.decide`, each following AD-2, AD-3 and AD-7 to the letter.
- **Clash:**
  - **Usage:** Hermes reports usage via `--usage-file`, but `classify(exit_code, stdout, stderr)` can't see that file. Hermes usage comes out as 0 and `cost_eur` is wrong (AD-10).
  - **Reset time:** AD-7 waits on "`x-ratelimit-reset` if the adapter parsed it", but `classify` returns only `(Outcome, Usage)`, so there is nowhere to return it.
  - **Agent dir:** `prepare` writes the agent dir to host path `agent_home`, but `sandbox.run(argv, rw_dir, extra_env, limits)` has no parameter for it. Its tmpfs HOME starts empty, so `models.json` and the Hermes profile are invisible inside bwrap. The adapter also can't know whether to emit host paths or in-sandbox paths in `PI_CODING_AGENT_DIR` / `HERMES_HOME`.
  - **Environment:** AD-3 builds env from the allowlist plus TOML extras and never mentions adapter `extra_env`. A strict sandbox story drops `HERMES_HOME`, `PI_CODING_AGENT_DIR` and `HERMES_API_CALL_STALE_TIMEOUT`.
- **Fix (AD-2 / AD-3):**
  - `prepare(task, model, agent_home) -> Launch(argv, env)`. `agent_home` is a host dir that `sandbox.run` binds read-only at the constant `task.SANDBOX_AGENT_DIR`. Adapters emit only in-sandbox paths.
  - `classify(exit_code, stdout, stderr, agent_home) -> Classified(outcome, usage, retry_after_s | None, detail)`.
  - `sandbox.run(argv, rw_dir, env, agent_home, limits)`. Final env = fixed allowlist (copied from host) ∪ repo `env_extra` (names copied from host) ∪ adapter `env` (literal values, never host secrets). Any duplicate key between these sets is a startup error.

### H3. `land` has no precondition, no lock and no record that it happened
- **Pair:** two `delegate land <id>` processes, or `land` × `reject` on the same id, or `land` on a handed-back run.
- **Clash:**
  - AD-12 doesn't require `status == passed`, so landing a run whose acceptance failed on attempt 2 is compliant.
  - Two concurrent lands race `--check` against `apply`. The first succeeds, and the second exits 3 and reports a "clash" that is really a double land.
  - `land` racing `reject` can remove the scratch mid-apply.
  - Nothing records that the patch landed, so Claude re-landing after a lost notification looks like a clash.
- **Fix (AD-12):**
  - `land` and `reject` take the run's `owner.lock` (H1) exclusively.
  - `land` requires `result.status == passed` and `landed_at` unset. Otherwise it exits 2 with `reason: not_landable`.
  - After success it atomically writes `landed_at` and `status: landed` into `result.json`. A repeat `land` returns 0 with the same Result, so it's idempotent.
  - Also take a per-`work_tree` flock (`$XDG_RUNTIME_DIR/claude-delegate/land-<hash(work_tree)>.lock`) around check+apply.

### H4. A resolved rebase conflict has no way back to `land`
- **Pair:** `run` story (AD-12: rebase conflict → exit 1, scratch kept) × `land` story (AD-12: apply exactly the stored `patch.diff`).
- **Clash:**
  - CAP-4 says Claude resolves the conflict in the scratch worktree. But `patch.diff` was computed (or not computed) before the conflict, and the result is `handed_back`.
  - After Claude runs `git rebase --continue`, `land` applies a stale or missing diff, or (under H3's fix) refuses.
  - Acceptance never runs on the resolved tree, so CAP-5 is bypassed.
- **Fix (AD-12):** add `delegate land <id> --resolved`, valid only when `reason == rebase_conflict`. It:
  - verifies that no rebase is in progress and the scratch tree is clean;
  - re-reads the user's HEAD as `onto_sha` and recomputes `patch.diff`;
  - re-runs acceptance via `gate` (this is why `land → sandbox` exists, so state it);
  - then lands.

  If you don't want that, make CAP-4's resolve path explicit: Claude resolves, then does `reject <id>` and applies the work natively.

### H5. Patch capture drops new files and binary changes
- **Pair:** worker collect story (flows "save `git diff` as a patch") × `land` story (`git apply` of `patch.diff`).
- **Clash:**
  - A plain `git diff` in the worker worktree omits untracked files, and new files are the most common output of an implementation task.
  - Without `--binary`, binary edits show up as "Binary files differ", which `git apply` can't apply.
  - Both stories are compliant, and the landed patch silently loses files.
- **Fix (AD-12 or a new AD):**
  - Capture: `git add -A && git diff --cached --binary --full-index <base_sha>`, using the hardened invocation from C1.
  - Scratch diff: `git diff --binary --full-index <onto_sha> HEAD`.
  - Land: `git apply --check` / `git apply` with no `--index`, as now.
  - Add a fixture test: new file + binary file + deletion round-trip through run → land.

### H6. Artifact copy follows worker-planted symlinks
- **Pair:** sandbox story (the worker can't read `~/.ssh`) × collect/gate story (AD-8: copy `--artifact` into `runs/<id>/artifacts/`, gate on exists and non-empty).
- **Clash:**
  - The worker creates `report.md -> /home/user/.ssh/id_ed25519`. The unsandboxed copy follows it, the gate passes, and Claude "spot-checks" the artifact. The key now sits in Claude's context and goes to Anthropic.
  - `--artifact ../../x` escapes the worktree the same way.
- **Fix (AD-8):**
  - An artifact path must resolve, with `realpath`, inside the worktree, with no `..` after normalisation.
  - It is opened with `O_NOFOLLOW` and must be a regular file. Anything else fails the gate as `artifact_invalid`.
  - Size is capped at 10 MiB.

### H7. The module graph forbids what the ADs require
- **Pair:** `cli`/`land` stories × the "only the arrows shown" rule.
- **Clash:**
  - AD-11 says the guard runs before anything, `land` included. AD-5 says every invocation runs sweep.
  - But `cli` and `land` have no arrow to `config`, and `land` has no arrow to `pipeline` (where guard and sweep would live).
  - Every infrastructure module needs the XDG path rules (AD-4), yet "infrastructure modules do not import each other". So `log`, `worktree`, `slots` and `land` each re-derive XDG fallbacks.
  - A compliant `land` therefore skips the guard and the sweep, and paths drift between modules.
- **Fix (Invariants):**
  - Add a leaf module `paths` (all AD-4 layout and XDG defaults) that every module may import.
  - Add a `preflight` stage (guard + sweep) that both `cli → preflight → config, worktree` and `land` call.
  - State why `land → sandbox` exists (H4) or remove it.

---

## Medium

### M1. Model switches and rate-limit re-runs overwrite each other within an attempt
- **Pair:** `decide` (AD-7: same attempt number on switch or wait) × run-dir and log layout (AD-4: `attempt-<n>/{stdout,stderr}`; AD-10: one record per attempt).
- **Clash:**
  - The second model's run overwrites the first model's stdout.
  - The tokens burned by the unavailable or rate-limited invocation are either lost (undercounting cost) or summed under the final model (wrong price).
- **Fix:**
  - Use `attempt-<n>/try-<k>/` and one log record per *try* (`attempt`, `try`, `model`, `outcome`), priced per try.
  - The pass-rate query filters `attempt == 1` and keeps the last try.

### M2. Concurrent processes stampede the shared rate limit
- **Pair:** N delegate processes, each running AD-7 `rate_limited` waits independently against one Melious key (240 req/60 s).
- **Clash:** they all wake at the same reset, re-acquire slots, burst, and get 429 again. No unit owns cross-process rate-limit state.
- **Fix (AD-6/7):**
  - On `rate_limited`, write `$XDG_RUNTIME_DIR/claude-delegate/ratelimit-until` (max of existing and new, under flock).
  - Every process reads it before acquiring a slot and sleeps until then, plus a 0–5 s jitter.

### M3. Two writers of `result.json`, and runs that fail or are cancelled vanish from the log
- **Pair:** pipeline `record` stage (writes `result.json` and the log) × `cli` (Conventions: the only mapper of `DelegateError` to `Result.reason`).
- **Clash:**
  - On `limit_exceeded`, `fallback_exhausted` or a SIGTERM, the exception bypasses `record`. Either `cli` writes `result.json` (a second writer) or nothing does.
  - No `tasks.jsonl` record means the pass-rate denominator silently shrinks.
  - SIGTERM has no status or exit code in AD-9.
- **Fix:**
  - `cli` is the sole writer of `result.json` and the stdout line (tmp+rename) and always emits a final log record via `log.finish(...)`.
  - Add status `cancelled`, exit code `1`, `reason: signal`.

### M4. `probe` pollutes the success metric and never exercises Hermes
- **Pair:** probe story (AD-13: calls `pipeline` with a built-in brief and *artifact*) × log story (AD-10) × M2 adapter.
- **Clash:**
  - Probe runs are written to `tasks.jsonl` and count toward the ≥70 % first-try signal.
  - A brief with only an artifact implies `--kind read`, which is pi only. Hermes drift (CAP-8's "after any pi/Hermes upgrade") goes undetected.
- **Fix (AD-13):**
  - Probe records carry `probe: true` and are excluded from the metric.
  - Probe runs the cross product role × kind: `read` with an artifact, and `patch` with a built-in one-line edit plus `--accept 'test -f probe.txt'`.

### M5. Two owners of `timeout`
- **Pair:** `sandbox` (AD-3 kills the group on wall clock) × adapter `classify` (Deferred: turn limit surfaces as `timeout`).
- **Clash:** after a wall-clock kill, `classify` sees exit −9 or 137 and may return `harness_error`, which is indistinguishable from an OOM or user kill. A different adapter may return `timeout`.
- **Fix:**
  - `sandbox.run` returns `RunResult(exit_code, timed_out: bool, …)`.
  - `pipeline` sets `Outcome.timeout` when `timed_out` is true, overriding `classify`.
  - `classify` returns `timeout` only for turn limits.

### M6. Repo matching for `env_extra` and opt-out is underspecified
- **Pair:** config parser × sandbox env builder × guard.
- **Clash:**
  - AD-11 defines identity for `opt_out`, but `[repos."<path>"]` lookup isn't keyed. A sandbox story keyed on `rw_dir` (a path under `$XDG_CACHE_HOME`) never matches.
  - The equality-only opt-out also misses running inside a submodule of an opted-out repo: its common dir is `<parent>/.git/modules/x`, so `..` is not a configured path. It also misses opting out a directory of repos.
- **Fix (AD-11):**
  - Both lookups use `repo_id` (C2).
  - Opt-out refuses if `repo_id` *or* `work_tree` *or* any `--show-superproject-working-tree` ancestor is equal to or under an `opt_out` realpath.

### M7. Two overlapping delegated patches can never both land
- **Pair:** two concurrent `run --kind patch` tasks on the same `work_tree` × `land` (AD-12: never commits; refuses on a clash with uncommitted edits).
- **Clash:**
  - After `land A`, A's changes are uncommitted edits, so `land B` exits 3 for any shared file.
  - There is no restack path, so fan-out of patch tasks degrades to one at a time.
- **Fix (AD-12):**
  - Add `delegate restack <id>`: rebase the kept scratch onto the current HEAD of `work_tree`, recompute `patch.diff`, and re-run acceptance.
  - The skill tells Claude to commit after land, then restack the rest.
  - Alternatively, state that land clashes are hand-backs.

### M8. Retry base and model index are unspecified
- **Pair:** two compliant `decide` implementations.
- **Clash:**
  - Attempt 2 provisions from either attempt 1's `base_sha` or the current HEAD.
  - It resumes either at model 0 or at the model attempt 1 switched to.
  - First-try stats and costs aren't comparable between the two.
- **Fix (AD-7):** attempt 2 uses attempt 1's `base_sha` and the model attempt 1 *ended* on. A switch is permanent within the task.

### M9. Location of the agent dir can persist secrets
- **Pair:** Hermes adapter (profile with a custom provider) × run-dir retention ("kept forever").
- **Clash:** if `agent_home` lives under `runs/<id>/` and the Hermes profile needs a literal key, the key is written to disk permanently.
- **Fix (AD-4):**
  - `agent_home` is a `0700` dir under `$XDG_RUNTIME_DIR/claude-delegate/agent-<id>-a<n>`, removed in the same `finally` as the worktree.
  - Adapters reference `$MELIOUS_API_KEY` by env indirection and never by literal value.

---

## Low

### L1. Slot count can differ between processes
- **Pair:** two processes that read different `concurrency` values (config edited in between).
- **Clash:** a process with N=4 and a process with N=2 together allow up to 4, which differs from the configured cap. When `$XDG_RUNTIME_DIR` is unset (cron/ssh), slot files go elsewhere and the cap disappears.
- **Fix:** slots use `slot-<i>` for i < current N. Document that changing N mid-flight is unsupported. When `XDG_RUNTIME_DIR` is unset, fall back to `/run/user/$UID`, else refuse.

### L2. `git worktree prune` is repo-global
- **Clash:** it can prune the user's own sibling worktrees on unmounted media.
- **Fix:** drop `prune` from AD-5. `worktree remove --force <path>` is enough.

### L3. Output contract vs background Bash
- **Clash:** stderr can follow the "last stdout line" in Claude's combined output. Exit 2 conflates opt-out refusal (do the work natively) with a usage bug.
- **Fix:** flush stderr before writing the Result line, and write nothing after it. Give refusal its own exit code (`4`) or have the skill key on `status`.

### L4. Worker cwd and the brief's relative paths
- **Clash:** if the skill runs `delegate` from a subdir, it writes briefs relative to that subdir, while the pipeline starts the worker at the worktree root.
- **Fix:** worker cwd = the same relative subdir inside the worktree, and AD-8 states it.

### L5. Lock contention in the user repo
- **Clash:** concurrent `worktree add` and scratch commits in one repo can hit `*.lock` files.
- **Fix:** `worktree.git()` retries `.lock` failures 3× with backoff.

### L6. Layout list is incomplete
- **Clash:** AD-4's layout list omits `onto_sha` (named in AD-12), `repo.json` and `owner.lock`.
- **Fix:** make the AD-4 list exhaustive.
