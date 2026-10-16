# Review — currency lens — ARCHITECTURE-SPINE.md (claude-delegate)

Date: 2026-10-16. Reviewer lens: every committed technology, version, flag and tool behavior checked against upstream (Firecrawl) and this host (`--version`, `--help`, throwaway-repo experiments in `/tmp`).

**Verdict: REVISE — 0 critical, 6 high, 7 medium, 6 low.** The pinned versions are current except Hermes. Upstream says 0.22.1 was built from the wrong commit. The bigger problems are git and bwrap behaviors that the spine leaves implicit. Implemented literally, they drop new files from patches, run repo hooks unsandboxed on worker-written content, and let submodules of opted-out repos past the guard. Each was reproduced on this host.

## Verification ledger

| Claim in spine / stack | Evidence | Status |
|---|---|---|
| Python ≥3.14 (host 3.14.8) | host `python3.14 --version` = 3.14.8; python.org: 3.14.8 released 2026-09-30 (latest 3.14.x); 3.15.0 released 2026-10-09 | Confirmed (3.15 now exists, see L1) |
| uv 0.13.1 | host `uv 0.13.1 (2026-10-13)`; GitHub releases latest = 0.13.1 | Confirmed current |
| `uv tool install --editable` | `uv tool install --help`: `-e, --editable` present | Confirmed |
| bubblewrap 0.13.1 | host `/usr/bin/bwrap` 0.13.1 (pacman 0.13.1-1.1); GitHub latest = 0.13.1 | Confirmed current |
| bwrap CVE exposure | CVE-2026-41163 (Apr 2026) affects setuid installs of 0.11.0–0.11.1 only; 0.12.0+ refuses setuid; host binary is mode 0755 | Not affected |
| `--unshare-all --share-net --die-with-parent --new-session` | all four in `bwrap --help` (0.13.1); `--share-net` "can only combine with --unshare-all" | Flags exist; semantics see H5, M1, M2 |
| `env -i` + allowlist | bwrap has native `--clearenv` / `--setenv`; test sandbox showed 5 env lines | Works; see L4 |
| git ≥2.56.0 | host 2.56.0; git-scm.com latest source release = 2.56.0 | Current; floor unjustified (L3) |
| detached worktrees, `worktree remove --force`, `prune` | standard since git 2.17 | Confirmed |
| `git apply --check` then `git apply`, never `--3way` | verified in throwaway repo | Works with caveats H2, M3 |
| `fcntl.flock` slots + log append | Linux flock: lock belongs to the open file description and is released when the last fd closes, including on process death. Python fds are non-inheritable (PEP 446) and `close_fds=True` by default, so bwrap does not inherit slot locks | Confirmed; see L2 |
| pi ≥1.3.0 | npm `@earendil-works/pi-coding-agent` 1.3.0 "published 13 hours ago" (≈2026-10-15) = latest; host 1.3.0 | Confirmed current |
| pi flags in stack.md | `pi --help`: `-p`, `--mode json`, `--no-session`, `--no-skills`, `--no-context-files`, `--no-extensions`, `--no-prompt-templates`, `--no-mcp`, `--provider`, `--model`, env `PI_CODING_AGENT_DIR` all present | Confirmed |
| pi `supportsDeveloperRole`, exit 0 on 401 | not in `--help`; changelog has no exit-code change. Not reproduced here (it needs a provider call) | Unconfirmed; user measurement only (M6) |
| pi turn limit | no turn-limit flag in `pi --help` | Confirms Deferred item: count turns from JSON events |
| Hermes 0.22.1 | host `Hermes Agent v0.22.1 (2026.9.24)`; upstream **v0.22.2 released 2026-10-15: "v0.22.1 was built from the wrong commit"** | **Out of date (H1)** |
| Hermes `-z --usage-file -t --ignore-rules --provider -m`, `--safe-mode` | all on top-level `hermes --help`; `--usage-file` "written even if the run fails" | Confirmed |
| Hermes "`-z` does not take `--base-url`" | `--base-url` only under `hermes chat`, not top-level | Confirmed |
| Hermes turn limit | `--max-turns` / `--run-budget` exist only on `hermes chat`; top-level `hermes --max-turns 5` → "'5' is not a hermes command". `agent.max_turns` in config.yaml (default 500) | Resolves part of a Deferred item (M5) |
| Hermes exit codes 0/1/2, `HERMES_API_CALL_STALE_TIMEOUT` | not in `--help` | Unconfirmed; user measurement on the wrong-commit build (H1) |

## Critical

None.

## High

### H1 — Hermes 0.22.1 is a withdrawn-in-spirit build; pin 0.22.2
Upstream release notes for v0.22.2 (2026-10-15): "v0.22.1 was built from the wrong commit. It shipped unreleased gateway work … 0.22.2 is the release 0.22.1 was meant to be." The host binary reports `v0.22.1 (2026.9.24)`. That date tag belongs to v0.21.5's release, which fits a mis-built artifact. Every Hermes measurement in stack.md (exit codes, stale detector 90 s / 600 s, the 990–1,097 s runs, `--usage-file` cost 0.0) was taken on that build. 0.22.2 also changes stall timers ("stall timers skip time the machine was asleep").
**Fix:** In the Stack table, change `Hermes Agent | 0.22.1` to `0.22.2`. Add a line making the M2 adapter story re-run the stack.md Hermes measurements (exit codes, stale timeout, usage file) on 0.22.2 before writing `classify` fixtures. Record the fixtures in `tests/fixtures/hermes/` from 0.22.2, not 0.22.1.

### H2 — Worker patch collection drops new files and binaries
flows.md Worker run step 4 says "save `git diff` as a patch". Tested here: plain `git diff` in a worktree omits untracked files the worker created, and a diff without `--binary` fails on apply ("cannot apply binary patch to 'bin.dat' without full index line"). AD-12's `patch.diff = git diff <onto_sha> <scratch HEAD>` has the same binary gap. A worker that adds a new module would pass the gate (if the acceptance command ran in the worker tree) and still hand back an incomplete patch.
**Fix:** Add to AD-5 or a new `worktree` rule: patch = `git -C <wt> add -A && git -C <wt> diff --cached --binary --full-index <base_sha>`. That covers worker commits too, because it diffs from `base_sha`. AD-12: `git diff --binary --full-index <onto_sha> <scratch HEAD>`. Add one test with a new text file plus a binary file.

### H3 — Unsandboxed git plumbing runs user repo hooks on worker-written content
AD-3 says "nothing else may call `subprocess` on worker-written content" and "git plumbing on worktrees runs unsandboxed". Tested here: a `pre-commit` hook in the user repo fired on `git commit` inside a linked worktree. Apply step 2 (commit) and step 3 (rebase, which fires `post-rewrite` / `pre-rebase`) therefore execute the user's hooks over worker-written files, outside the sandbox. pre-commit frameworks commonly run linters and tests, which executes worker code. `git worktree add` also fires `post-checkout`.
**Fix:** AD-3/AD-5 rule: every git call made by `worktree` / `land` on a worker-derived tree runs as `git -c core.hooksPath=/dev/null …` with `commit --no-verify`. Add a test that installs a canary hook and asserts it never runs.

### H4 — Repo identity via `git-common-dir/..` misses submodules: opt-out bypass
AD-11 identifies the repo as `realpath(git rev-parse --git-common-dir)/..`. Tested here: inside a submodule the common dir is `<super>/.git/modules/subm`, so the identity becomes `<super>/.git/modules`. If `<super>` is opted out, `delegate` run in its submodule is not refused, and that code goes to Melious (CAP-12 fails). `--separate-git-dir` repos fail the same way. Also, without `--path-format=absolute` the command returns a relative path (`../.git` from a subdir, verified).
**Fix:** Refuse if any of these is equal to or under an `opt_out` realpath: `git rev-parse --path-format=absolute --show-toplevel`, the main worktree path (first entry of `git worktree list --porcelain`), and `git rev-parse --show-superproject-working-tree` (repeat up the chain). Use path-prefix matching, not equality, so subdirectories of an opted-out path also match.

### H5 — "Toolchain read-only" would expose credentials: harnesses live under `$HOME`
On this host, `pi` is `~/.local/share/pnpm/bin/pi`, `hermes` is `~/.local/bin/hermes` (a sh launcher into `~/.hermes/hermes-agent`), and `python3` is a pyenv shim in `~/.pyenv`. `~/.hermes` also holds `.env`, five `.env.*` backups and `auth.json`. The obvious ro-bind of `~/.hermes` or `~/.local` to make the harness runnable would hand those files to the worker, which breaks CAP-11.
**Fix:** AD-3 must list the toolchain binds explicitly: `/usr` plus the exact install subtrees (`~/.hermes/hermes-agent`, the pnpm store/bin path for pi, the node runtime). Never bind `~/.hermes` or `~/.local` whole. `delegate probe` should run `ls ~/.hermes/.env ~/.ssh` inside the sandbox and fail if anything is visible.

### H6 — Sandbox has no decision on the worktree's gitdir
A linked worktree's `.git` is a file pointing to `<repo>/.git/worktrees/<id>`. With only the worktree bound, `git status` inside the sandbox fails (verified: `GIT_FAIL`). Harnesses and tests often call git. Binding the gitdir read-write would let the worker write `<common>/config` (`core.hooksPath`, `core.fsmonitor`), which runs code on the wrapper's next unsandboxed git call or the user's. Binding it read-only exposes `.git/config`, which may hold tokens in remote URLs.
**Fix:** AD-3 picks one and states it. Recommended: no gitdir in the sandbox, with the brief telling the worker that git is unavailable. If git is needed, ro-bind `<common>/objects`, `<common>/refs`, `<common>/worktrees/<id>` and a sanitized config via `--ro-bind-data`. Never bind the gitdir read-write.

## Medium

### M1 — Wall-clock kill does not work the way AD-3 describes
AD-3: "starts a new process group and enforces the wall-clock limit by killing that group". `--new-session` makes the sandboxed child call `setsid`, so it sits in a different session and process group from bwrap. Verified: bwrap pgid ≠ worker sid. The worker died only because `--unshare-pid` (part of `--unshare-all`) plus `--die-with-parent` tear down the PID namespace when bwrap exits.
**Fix:** Reword AD-3: kill = SIGTERM, then SIGKILL after a grace period, sent to the bwrap process (group). Containment relies on PID-namespace teardown plus `--die-with-parent`. Add a test that a background `sleep` inside the sandbox is gone after the timeout.

### M2 — `--die-with-parent` is per-thread (PR_SET_PDEATHSIG)
The parent-death signal fires when the thread that spawned bwrap exits, not the process. If `pipeline` ever spawns attempts from worker threads (for example a `ThreadPoolExecutor` in `probe`, or a timer thread), bwrap gets SIGKILL when that thread finishes. That looks like a random `harness_error`.
**Fix:** Add a rule to AD-3: `sandbox.run` spawns from the main thread only, or the spawning thread lives until the child is reaped.

### M3 — `git apply` from a subdirectory silently skips paths
`git help apply` (verified): "When running from a subdirectory in a repository, patched paths outside the directory are ignored." If `delegate land` is called from a subdir, part of the patch is dropped and the command still exits 0.
**Fix:** AD-12: `land` runs `git -C <toplevel> apply`, with toplevel read from the run dir, never from cwd.

### M4 — `sweep` cannot find the owning repo
AD-4's run-dir file list has no repo path. If a worker worktree directory is already gone, `git worktree prune` must run in the owning repo, and `sweep` can be invoked from anywhere. Locked worktrees need `remove --force --force`.
**Fix:** AD-4: add `repo` (absolute common dir) to the run dir. AD-5: sweep runs `git -C <repo> worktree remove --force --force <wt>` then `git -C <repo> worktree prune`.

### M5 — Hermes turn limit is knowable now; un-defer it
`--max-turns` is not accepted with `-z` (verified). The supported limit is `agent.max_turns` in `config.yaml`, default 500.
**Fix:** Deferred → AD-2: the Hermes adapter writes `agent.max_turns = role.max_turns` into the throwaway `HERMES_HOME/config.yaml`. Keep the deferral only for pi, which has no flag and needs event counting.

### M6 — Unbounded `pi ≥1.3.0` while the status contract depends on its event schema
The pi changelog shows breaking extension/event changes between minors (e.g. `TurnEndEvent` changes, removed `shouldStopAfterTurn`). The gate depends on `message_end.stopReason` and on "exits 0 on a 401", and neither appears in `--help` or the changelog. 1.3.0 was published about a day ago.
**Fix:** Pin `pi == 1.3.0`, the same as Hermes. Upgrade only through the spec's probe rule. Record a 401 fixture in `tests/fixtures/pi/` in the first adapter story.

### M7 — `--share-net` shares the host network namespace, not just "Melious"
The worker can reach host loopback services, Tailscale peers (e.g. the self-hosted Firecrawl at `asus:3002`), local DB or Docker TCP endpoints, and abstract-namespace UNIX sockets. flows.md says "network allowed (Melious)". The spec accepts this, but the spine doesn't name it.
**Fix:** Add one sentence to AD-3 recording it as an accepted risk, so later stories don't assume egress is restricted. Revisit with pasta/slirp4netns only if needed.

## Low

### L1 — Python 3.15.0 is out (2026-10-09)
≥3.14 still holds and nothing in the stdlib list needs 3.15. Drop `[ASSUMPTION]` from AD-1, since the host confirms 3.14.8 is the latest 3.14.x. Add `--python 3.14` to the `uv tool install` line so uv doesn't pick a different interpreter.

### L2 — `$XDG_RUNTIME_DIR` has no default
The XDG spec defines no fallback for it, so "XDG variables with spec defaults" doesn't cover it. It is unset under cron and some SSH sessions. **Fix:** Fall back to `$XDG_STATE_HOME/claude-delegate/slots/` (mode 0700). Also state that lock fds are never passed via `pass_fds`.

### L3 — git floor ≥2.56.0 is the host version, not a requirement
`--path-format=absolute` (2.31) and `worktree remove` (2.17) are the real needs. **Fix:** State the floor as the minimum feature version, or label it "tested on 2.56.0".

### L4 — PATH-resolved `bwrap` is a shim on this host
`~/.local/bin/bwrap` is a 269-byte bash wrapper that strips `--argv0` before exec'ing `/usr/bin/bwrap`, and it comes first on PATH. **Fix:** `sandbox` invokes `/usr/bin/bwrap` by absolute path, or one path from config. Build the env with `--clearenv` plus `--setenv` and `Popen(env=…)` rather than `env -i`. Include `HOME=<tmpfs>` explicitly; the allowlist in flows.md omits it.

### L5 — `git apply --check` before `git apply` is redundant
`git apply` is already all-or-nothing. Keep it if you want the separate exit-3 path, but don't rely on it for atomicity.

### L6 — Hermes `--worktree` / `--checkpoints` exist
They would create worktrees or checkpoint state outside the wrapper's control. **Fix:** Add them to AD-2's "never pass" list next to `--safe-mode`.
