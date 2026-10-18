# Boundary & Edge Case Sweep: claude-delegate Epics 1–2

- **Target:** `_bmad-output/planning-artifacts/epics.md`, Stories 1.1–1.9 and 2.1–2.5.
- **Context:** SPEC.md, flows.md, stack.md, ARCHITECTURE-SPINE.md (AD-1..17).
- **Method:** each extreme in the brief was tested against each story's ACs. A finding is listed only when no AC, and no spine rule that an AC already cites, pins the behaviour. Findings the spine explicitly defers are listed under "Skipped" and not proposed.

## Verdict

The happy paths and the main failure paths are well specified. The gaps sit at the boundaries:

- **Inputs nobody validates:** `concurrency = 0`, `models = []`, unknown `--role`, an empty brief, and a read task with no artifact.
- **Artifact edge cases that defeat the gate:** a tracked file declared as an artifact passes without the worker writing anything, a symlinked parent directory escapes the worktree, and a FIFO hangs the collector.
- **Git-state extremes:** an unborn HEAD crashes dispatch, and a plain `rebase onto_sha` replays unrelated commits after the user switches branch.
- **Resource exhaustion:** ENOSPC can truncate `patch.diff` into a patch that still applies, uncapped logs can fill the disk, and `setup` has no time limit.
- **Cleanup that can wedge every command:** a worker that runs `chmod 000` blocks worktree removal, and a sweep that fails on a deleted origin repo makes every invocation fail.

None of these needs a new architectural mechanism. Three need a one-line spine amendment, marked **[spine]**: a new reason token or a new gate rule.

## Sweep by extreme

Notation: **Gap** = what no AC pins. **Covers** = the story the fix belongs in.

### 1. Empty or huge brief

| Case | Gap | Covers |
|---|---|---|
| `--brief` file is empty, missing or unreadable | No AC. The worker runs on an empty prompt, burns both attempts and hands back. | 1.4 (usage refusal) |
| Brief > 128 KiB | pi `-p` and Hermes `-z` take the prompt as one argv string. Linux `MAX_ARG_STRLEN` is 128 KiB, so `execve` fails with E2BIG. Attempt 2 appends a further 8 KiB summary, so a 125 KiB brief passes attempt 1 and crashes on attempt 2. | 1.4, 2.2 |
| Brief that isn't valid UTF-8 | `brief.md` is copied and then concatenated with the summary. Decoding can raise, which gives exit 5 instead of a refusal. | 1.4 |
| Failure summary "last 8 KiB" cut in the middle of a multibyte character | The truncated bytes may not decode. | 1.6 |

### 2. Zero or one model in a role; role and kind mapping

| Case | Gap | Covers |
|---|---|---|
| `models = []` | The schema AC (1.1) covers only `schema = 1` and syntax. An empty list goes straight to `fallback_exhausted` at runtime, and probe prints zero lines yet "passes". | 1.1 |
| `--role` not in config | No AC. Likely a `KeyError`, exit 5. | 1.1 |
| One model that hits `model_unavailable` | Covered in principle by "exhausted list hands back", but no test uses a one-model list, which is the most common real config. | 1.6 |
| Model entry without prices | `cost_eur` would be `null` forever, and that is indistinguishable from "tokens unknown". | 1.1 (schema: prices required) |
| 2.5 "roles configured for patch tasks" | The AD-11 schema has no per-role kind, so this phrase has no referent. Read literally, probe runs Hermes patch probes on `bulk` (DeepSeek Flash) and pi read probes on `implement`. | 2.5 (define the rule: every role × model × both kinds) |

### 3. Concurrency 0 or 1

| Case | Gap | Covers |
|---|---|---|
| `concurrency = 0` or negative | `slot-<i>` for `i < 0` gives no slots, so every delegate polls forever. Background Bash never notifies, and Claude waits indefinitely. | 1.1 (schema: `concurrency >= 1`) |
| `concurrency = 1` with a patch task | Works: AD-6 holds the slot only while a sandboxed process runs. No AC proves that worker → release → scratch acceptance re-acquires the slot without deadlock. | 1.7 |
| `land` of a `conflict` task re-runs acceptance "under a slot" while 4 background runs hold every slot | `land` is typically foreground. Foreground Bash has a 10-minute cap, and slot wait + `accept_wall_clock_s` can exceed it. A kill then lands mid-apply (see §15). | 2.4, 2.5 (skill: run `land` in background) |
| `concurrency` lowered while higher-index slots are held | Briefly over cap. Harmless and self-healing. | none (accepted) |

### 4. Huge repo (LFS is deferred, see Skipped)

| Case | Gap | Covers |
|---|---|---|
| AD-15 builds a throwaway repo (`init` + commit of the whole base tree) under `agent_home` = `$XDG_RUNTIME_DIR/claude-delegate/home/…` | `/run/user/<uid>` is a tmpfs, typically 10% of RAM. A multi-GB tree gets ENOSPC on `git commit`, or causes memory pressure × `concurrency`. No AC defines the outcome. The ponytail note covers speed, not space. | 1.3 (fail cleanly with `no_space`) **[spine: reason token]** |
| Provisioning (`worktree add` + throwaway repo) is outside `wall_clock_s` | A huge tree provisions unbounded. Low severity: it's local I/O. | none (note only) |

### 5. Non-UTF-8, binary-only and odd diffs

| Case | Gap | Covers |
|---|---|---|
| Paths with non-UTF-8 bytes, newlines or spaces in `landing.diff`, artifacts or `touches_tooling` | git quotes such paths unless you use `-z`. A parser that splits on `\n` or reads `diff --git a/…` lines misses or mangles them, so a `.github/` path with a quoted name escapes `touches_tooling`. The Result line must also stay one line, and printing with `ensure_ascii=False` on a non-UTF-8 surrogate raises, giving exit 5. | 2.3, 1.1 |
| Binary-only patch | Covered: `--binary --full-index` with the four-change AC in 2.2. | none |
| Mode-only change (`chmod +x`) or a new symlink | Not empty, so it passes `empty_patch`. A new symlink in `landing.diff` pointing at `~/.ssh/id_ed25519` lands in the user's tree, and Claude or tools may later read through it. Nothing flags it. | 2.3 (add symlinks and new exec bits to `touches_tooling`) |
| Worker writes new files only under `.gitignore`d paths | `add -A` drops them, so the result is `empty_patch` or a silently partial patch. That is correct behaviour, but the gate reason gives no hint, so the retry repeats the mistake. | 2.2 (summary names ignored paths) |
| User's `~/.gitconfig` has `diff.noprefix=true`, `diff.mnemonicPrefix`, `color.ui=always`, `core.autocrlf=true`, or no `user.email` | AD-14 sets only `GIT_CONFIG_NOSYSTEM=1`, so global config still shapes `patch.diff` and `landing.diff`. With no prefixes, `apply -p1` fails. With colour, ANSI codes end up in the patch. With no identity, the scratch `commit` fails ("Please tell me who you are"). | 1.3 |
| `.gitattributes` written by the worker activates a filter defined in global config (`git lfs install` sets `filter.lfs.*` globally) on a repo that isn't an LFS repo | The wrapper's unsandboxed `add -A` runs `git-lfs clean` on worker content and writes into the user's real git dir. The spine defers LFS and git-crypt *repos*. This is any repo on a host with global LFS config, triggered by the worker. | 1.3 / 2.2 **[spine: AD-14 flag]** |

### 6. Detached HEAD, unborn branch or shallow clone in the user repo

| Case | Gap | Covers |
|---|---|---|
| Unborn branch (`git init`, no commits) | `base_sha = HEAD` doesn't resolve, which likely gives exit 5 after `origin.json` is written and before cleanup. | 1.1 (refuse `no_head`) **[spine: reason token]** |
| Detached HEAD | Works: `base_sha` and `onto_sha` are SHAs. No test proves it. | 2.3 (one test) |
| User switches branch, or resets HEAD backward, between dispatch and the scratch stage | AD-12 says "rebase onto `toplevel` HEAD". A plain `git rebase <onto_sha>` from scratch (base + patch commit) replays **every commit reachable from `base_sha` but not from `onto_sha`**, so `landing.diff` silently includes another branch's work. Only `git rebase --onto <onto_sha> <base_sha>` replays just the patch commit. | 2.3 |
| Shallow clone | `worktree add` at `base_sha` works, and `rebase --onto` needs only `base_sha`, which is present. Covered once the rebase is `--onto`. | none |
| Dirty tree at dispatch | The worker sees `base_sha`, not Claude's uncommitted edits. Claude often delegates triage of code it just edited, and the worker then analyses stale code. That is correct behaviour but a guaranteed misuse, and nothing warns about it. | 1.4 (stderr warning), 1.9 (skill line) |

### 7. Submodules

| Case | Gap | Covers |
|---|---|---|
| Delegating from a superproject whose submodule path is in `opt_out` | AD-11 checks ancestors of the toplevel, not descendants. Safety depends on `worktree add` never populating submodules, and no AC asserts that. A future "helpful" `submodule update` would leak an opted-out repo to Melious. | 1.3 |
| Worker writes files inside an uninitialised submodule directory | `add -A` errors or skips (the path is a gitlink), which can raise in capture and give exit 5. | 2.2 |
| cwd inside a submodule of an opted-out superproject | Covered (1.1, five cases). | none |

### 8. Paths with spaces, newlines and collisions

| Case | Gap | Covers |
|---|---|---|
| `--artifact a/x.md --artifact b/x.md` | "Copied to `runs/<id>/artifacts/`" doesn't say whether the relative path is preserved. If the copy flattens paths, these collide and one artifact silently replaces the other. | 1.4 |
| Duplicate `--artifact` args, or an artifact path with a newline | No AC. The prompt lists "write these files" one per line, so a newline in a name splits it. | 1.4 (refuse control characters in artifact paths) |
| Toplevel or `$HOME` containing spaces | argv-based bwrap and git calls are fine. `[repos."<path>"]` lookup by realpath: a linked worktree's toplevel ≠ the key, so `setup` and `env_extra` are silently skipped. | 2.2 (lookup by `repo_id`) |
| `land <id>` / `reject <id>` with `id = ../../x` | The id is joined into `runs/<id>`, a path traversal into an arbitrary dir's `result.json`. Claude may pass an id copied from untrusted worker output. | 2.4 |

### 9. Clock skew

| Case | Gap | Covers |
|---|---|---|
| `ratelimit-until` is an absolute wall-clock time; the clock steps (NTP or suspend) | A backward step makes every delegate wait the skew. A forward step clears the wait early. If `max_wait_s` is measured on the wall clock, it misfires the same way. | 1.6 (clamp to ≤ now + max(retry_after_s, 60); measure waits with monotonic) |
| `duration_s` and `wall_clock_s` across a suspend | Must be monotonic, or a suspended laptop kills every running task on resume. No AC says which clock. | 1.2, 1.5 |
| Two tasks in the same second | 6 hex digits = 1/16M collision chance. `mkdir` must be exclusive and regenerate on `EEXIST`. | 1.1 |
| `probe.json` dated in the future | It is never stale. Minor. | 1.8 (treat a future date as stale) |

### 10. Disk full

| Case | Gap | Covers |
|---|---|---|
| ENOSPC while writing `patch.diff` or `landing.diff` | A text patch truncated at a hunk boundary **still applies**, so acceptance can pass on half a change and `land` applies it. This is silent data corruption in the user's tree. | 2.2, 2.3 |
| ENOSPC or a short write on `tasks.jsonl` | A partial line is left behind, and the next record is appended to the same line. 1.5's "every line valid JSON" breaks without any interleaving. | 1.5 |
| ENOSPC on `result.json` | The Result line must still print, with exit 5. AD-9 order isn't pinned: if stdout is written first and raises EPIPE (Claude's Bash gone), `result.json` is never written. | 1.1 |
| Unbounded `run-*/stdout`, `stderr`, `accept.log` (worker or acceptance looping on output) | Fills the disk. That is the trigger for the previous three rows. | 1.2 (cap captured output per stream; keep the tail) |

### 11. XDG dirs on different filesystems

| Case | Gap | Covers |
|---|---|---|
| tmp + rename across filesystems | The tmp file must live in the target's directory, or `rename` gives EXDEV. Not pinned. | 1.1 |
| Relative `XDG_*` value (`XDG_STATE_HOME=state`) | The XDG spec says to ignore it. Otherwise state follows cwd, and `land` from another directory can't find the run. | 1.1 |
| Runtime dir is a small tmpfs | See §4. | 1.3 |
| `XDG_STATE_HOME` on NFS | `flock` on `owner.lock` and `tasks.jsonl` may be advisory-only or fail. Single-host tool. | none (note only) |

### 12. Concurrent `land` and `run`

| Case | Gap | Covers |
|---|---|---|
| `land <id>` while that task's `run` is still in progress (Claude jumps the gun) | `land` needs `owner.lock`, which the run holds. If it blocks, a foreground `land` hangs until the run ends. It should refuse immediately. | 2.4 |
| Sweep from another invocation expires a kept scratch while Claude reviews; `land` then gets the lock | It must refuse cleanly (`not_landable`, status `expired`), not crash on a missing dir. | 2.4 |
| SIGTERM, SIGHUP or the 10-minute foreground kill arrives during `git apply` in `land` | `apply` writes files one by one, so a kill leaves a half-applied patch in the user's tree, and the status is not `landed`. | 2.4 |
| Two `land`s of different tasks touching one file | Covered: land lock, then `apply --check` fails, giving exit 3. | none |
| `land` vs a concurrent `run` dispatch in the same repo | Safe: `land` never commits, so HEAD is stable. | none |

### 13. Artifact named the same as a tracked file

| Case | Gap | Covers |
|---|---|---|
| `--artifact README.md` (tracked, non-empty at `base_sha`) | Every worktree already has it, so the gate's "regular, non-empty file" check **passes even if the worker did nothing**. That is a false `passed`, and Claude reads stale repo content as worker output. | 1.4 |
| `--artifact .git` or `x/.git/…` | At collect time (on the host) `<wt>/.git` is the real gitfile: regular and non-empty, so it passes. | 1.4 |
| Artifact whose **parent** component is a symlink (`out -> /home/u`) | `O_NOFOLLOW` checks only the final component. Collect runs unsandboxed, so it reads a host file outside the worktree. | 1.4 |
| Artifact that is a FIFO, socket or device | `open()` of a FIFO for reading blocks forever, so collect hangs and the task never notifies. | 1.4 |
| `--artifact` on `--kind patch` | AD-8 allows it. `add -A` then sweeps the artifact into `patch.diff`, so it lands in the user's tree. | 2.2 |

### 14. Worker deleting the whole tree

| Case | Gap | Covers |
|---|---|---|
| Read task: worker runs `rm -rf .` | Harmless: the worktree is discarded and the artifacts are missing, so `artifact_invalid` and a retry. | none |
| Patch task: worker deletes every tracked file; acceptance is weak (`test -f out`, `true`) | The gate passes, and `landing.diff` is a whole-repo deletion. Claude has to review a huge diff, and `touches_tooling` lists half the repo. | 2.3 **[spine: gate rule]** |
| Worker runs `chmod -R 000` on dirs, or leaves read-only dirs | `worktree remove --force --force` gets EACCES, so the worktree leaks. Sweep retries forever and leaks again. | 1.3 |
| Worker tries to delete `<wt>/.git` | It is a read-only bind mount target: EBUSY. Capture uses the explicit `--git-dir`, so it's unaffected. Covered by AD-14 and AD-15. | none |
| Worker fills the disk from inside the worktree | See §10. | 1.2 |

### 15. Acceptance (or setup) that never exits

| Case | Gap | Covers |
|---|---|---|
| Acceptance exceeds `accept_wall_clock_s` | The mechanism is covered (AD-3), but 2.3 has no AC for the outcome: which reason, and does it consume the retry? | 2.3 |
| Acceptance or worker reads stdin | Neither the sandbox nor the ACs pin stdin. Under a test runner or a terminal, `read` blocks until the wall clock. pi `-p` may also slurp piped stdin into the prompt. | 1.2 (stdin = `/dev/null`) |
| `setup` never exits | AD-16 names no limit for `setup`, and AD-7's table has no row for setup failure. A deterministic `uv sync` failure would burn the retry on an identical failure. | 2.2 **[spine: limit + reason `setup_failed`, hand back without retry]** |
| Acceptance backgrounds a server | Covered by PID-namespace teardown (1.2). | none |

### 16. Melious down

| Case | Gap | Covers |
|---|---|---|
| Connection refused, DNS failure, TLS error, 5xx | 1.4's fixture list has none of these. How pi reports them (`stopReason`, exit code, stderr only?) is unmeasured, and misclassifying one as `ok` with a missing artifact is possible. | 1.4, 2.1 (fixtures) |
| Melious accepts the connection and never answers | Covered by `wall_clock_s` and the Hermes stale timeout. | none |
| 401 (bad or rotated key) | `harness_error`, then a pointless retry, then hand back. That is acceptable, but the `reason` should say `auth` so Claude stops delegating. | 1.4 (classify detail) |
| `probe` while Melious is down | Must still report the leak check separately, so a sandbox regression isn't hidden behind "all models failed". | 1.8 |

### Cross-cutting: invocation robustness

| Case | Gap | Covers |
|---|---|---|
| Preflight sweep throws (origin repo deleted or moved, admin dir unreadable) | Sweep runs on **every** invocation, so one bad run dir makes every `delegate` command fail and become unusable. | 1.3 |
| `delegate` killed with `-9` or OOM, so there is no Result line | The skill has no rule for this. Claude may parse stderr or retry blindly. | 1.9 |
| Two concurrent `delegate probe`s share `probe-repo/` | Their worktrees and edits collide. | 1.8 |

## Skipped (explicitly deferred by the spine)

- **git-lfs / git-crypt repos.** "Treat those repos as unsupported". The worker-activated filter case in §5 is a different trigger and is kept.
- **Egress filtering.** Melious-down is in scope only for classification, not for network policy.
- **Run-dir retention and `sweep --older-than`.** Disk growth from kept `runs/` is deferred. ENOSPC *integrity* (§10) is not.
- **AD-15 provisioning speed on large repos** (the ponytail note). The *space* failure on tmpfs (§4) is kept.
- **429 header visibility.** Already assigned to 1.4 and 2.1.
- **Hermes usage-file token fields.** Already assigned to 2.1; `null` until then.
- **Scheduled probe, non-Linux, MCP.**

## Proposed changes

Ordered by severity. "Add AC" means append to the story, and every existing AC stays. Items marked **[spine]** also need the one-line spine amendment named; route those through `bmad-architecture` (update) before the story is built.

### P1. Story 2.3: replace the first AC (rebase only the patch commit)

**Given** a captured patch, and the user has switched branch or reset HEAD since dispatch so that `base_sha` is not an ancestor of `onto_sha`
**When** the scratch stage runs
**Then** scratch `<id>-a<n>-scratch` is created at `base_sha`, the patch is applied and committed, and it is rebased with `rebase --onto <onto_sha> <base_sha>` so that only the patch commit is replayed
**And** `landing.diff` contains only the patch's paths, never commits from `base_sha`'s history
**And** all of this goes through hardened `worktree.git` with hooks off (AD-12, AD-14).

### P2. Story 1.4: add AC (a tracked file can't be an artifact)

**Given** `--artifact <p>` where `<p>` exists in the `base_sha` tree, or any component of `<p>` is `.git`, or `<p>` contains a control character, or the same `<p>` is given twice
**When** `delegate run` parses arguments
**Then** it exits 2 with `status: refused`, `reason: usage`, before any worktree is created.

### P3. Story 1.4: replace the artifact-collection AC (no escape, no hang, no collision)

**Given** declared artifacts
**When** collection runs
**Then** each path is opened component by component, relative to the worktree dir fd, with `O_NOFOLLOW` on every component and `O_NONBLOCK`, then `fstat`ed
**And** only a regular, non-empty file is copied to `runs/<id>/artifacts/<same relative path>`
**And** a symlink at any component, a FIFO, socket or device, an absolute path, `..`, or a missing file fails the gate with `artifact_invalid` within 1 s, without blocking (AD-8).

### P4. Story 1.1: add AC (config bounds)

**Given** `config.toml` with `concurrency < 1`, a role whose `models` list is empty, or a model entry missing `price_in_eur_per_mtok` or `price_out_eur_per_mtok`
**When** any `delegate` command runs
**Then** it exits 2 with `status: refused`, `reason: config_invalid`, naming the offending key on stderr.

**Given** `--role <r>` where `<r>` is not in config
**When** `delegate run` or `delegate probe --role <r>` runs
**Then** it exits 2 with `reason: usage`.

### P5. Story 2.2: add AC (setup is bounded and not retried) [spine: AD-7 row + AD-16 limit]

**Given** a repo `setup` that never exits or exits non-zero
**When** a worker run or the scratch stage provisions
**Then** setup is killed at the role's `accept_wall_clock_s` through the same SIGTERM/SIGKILL path
**And** the task hands back with exit 1, `reason: setup_failed` and the last 8 KiB of setup output in `run_dir`, with no retry and no worker model call.

### P6. Stories 2.2 and 2.3: add AC (patch integrity under ENOSPC)

**Given** the filesystem fills while `patch.diff` or `landing.diff` is being written
**When** capture or the scratch stage runs
**Then** the file is written to a tmp file in the same directory, fsynced and renamed only on a complete write
**And** the task ends `status: error`, `reason: no_space`, exit 5, with no `patch.diff` or `landing.diff` left in place, and `land` refuses it with `not_landable`.

### P7. Story 1.4 (and 2.2 for Hermes): add AC (brief bounds)

**Given** a `--brief` file that is missing, empty, or not valid UTF-8
**When** `delegate run` parses arguments
**Then** it exits 2 with `reason: usage`.

**Given** a 1 MiB brief, and an attempt-2 brief with the 8 KiB failure summary appended
**When** the adapter launches the harness
**Then** the prompt reaches the harness intact without passing through a single argv string (via file or stdin), and no E2BIG occurs.

**Given** `--kind read` with no `--artifact`
**When** `delegate run` parses arguments
**Then** it exits 2 with `reason: usage` (a read task's only output is its artifacts).

### P8. Story 1.3: add AC (cleanup survives a hostile worker)

**Given** a worker that ran `chmod -R 000` on directories in its worktree, or left read-only dirs
**When** the run ends or sweep runs
**Then** the wrapper restores owner `rwx` on every directory under the worktree (without following symlinks) before `worktree remove`, and the worktree and its admin entry are gone.

### P9. Story 1.3: add AC (sweep never bricks the CLI)

**Given** a run dir whose origin repo has been deleted or moved, or whose admin entry is unreadable
**When** any `delegate` invocation's preflight sweep reaches it
**Then** the worktree directory is deleted directly, the failure is logged to stderr, and the invocation continues to its own work
**And** no sweep error ever changes another command's exit code.

### P10. Story 1.3: add AC (global git config can't change wrapper git output)

**Given** a user `~/.gitconfig` with `diff.noprefix=true`, `color.ui=always`, `core.autocrlf=true`, `filter.lfs.*` set, and no `user.email`
**When** the wrapper captures a patch, commits and rebases in scratch, and generates `landing.diff`
**Then** every git call runs with `GIT_CONFIG_GLOBAL=/dev/null`, `core.attributesFile=/dev/null`, and explicit `-c user.name=delegate -c user.email=delegate@localhost`
**And** the diffs have `a/` and `b/` prefixes and no ANSI codes, the commit succeeds, and a worker-written `.gitattributes` with `filter=lfs` executes no filter (AD-14). **[spine: AD-14 flag list]**

### P11. Story 1.1: add AC (unborn HEAD) [spine: reason token]

**Given** cwd is a repo with no commits (unborn branch)
**When** `delegate run` runs
**Then** it exits 2 with `reason: no_head`, before writing `origin.json` or creating any worktree.

### P12. Story 2.4: add AC (land id, busy task, atomic apply)

**Given** `land <id>` or `reject <id>` where `<id>` doesn't match `^\d{8}T\d{6}Z-[0-9a-f]{6}$`
**When** it runs
**Then** it exits 2 with `not_landable`, without touching any path.

**Given** a task whose `run` still holds `owner.lock`
**When** `land <id>` runs
**Then** it exits 2 with `not_landable` immediately (non-blocking lock), without waiting.

**Given** a kept scratch that sweep expired between Claude's review and `land`
**When** `land` runs
**Then** it exits 2 with `not_landable`, and the Result `reason` is `expired`.

**Given** SIGTERM, SIGINT or SIGHUP arrives while `land` is applying `landing.diff`
**When** the signal arrives
**Then** the signals are deferred until `apply` finishes, so the tree ends either fully applied (`landed`) or byte-identical to before.

### P13. Story 1.2: add AC (stdin, output caps, monotonic limits)

**Given** a sandboxed command that reads stdin, and another that writes 10 GiB to stdout
**When** `sandbox.run` runs them
**Then** stdin is `/dev/null`, so the first gets EOF immediately
**And** each captured stream keeps at most a configured cap (default 64 MiB), the tail only, so the disk never fills from captured output
**And** `wall_clock_s` is measured on `time.monotonic()`.

### P14. Story 2.3: add AC (acceptance timeout outcome; symlinks and exec bits flagged)

**Given** acceptance exceeding `accept_wall_clock_s`
**When** the scratch stage runs
**Then** acceptance is killed through the sandbox teardown, the gate fails with `accept_timeout`, and it feeds the AD-7 retry like any acceptance failure.

**Given** `landing.diff` adds a symlink (mode 120000) or sets a mode to 100755, or contains paths that are non-UTF-8 or contain spaces or newlines
**When** the Result is written
**Then** `touches_tooling` also lists every new symlink and new executable path, with paths parsed from `git diff --name-status -z`
**And** the Result is one valid JSON line (`ensure_ascii=True`).

### P15. Story 2.3: add AC (mass deletion) [spine: AD-7 gate rule]

**Given** a patch that deletes more than 50% of the tracked files at `base_sha`, or every tracked file
**When** the gate runs
**Then** it fails with `mass_deletion` and feeds the retry. A brief that intends deletion still lands it on the native path after hand-back.

### P16. Story 1.3: add AC (submodules never populated)

**Given** a superproject with a submodule whose path is in `opt_out`
**When** a worker worktree is provisioned from the superproject
**Then** submodule directories are empty in the worktree and in the throwaway repo, `submodule update` is never run, and no file from the submodule enters the sandbox.

**Given** a worker that writes files inside an uninitialised submodule directory
**When** patch capture runs
**Then** capture doesn't crash: those paths are excluded, and if nothing else changed the gate fails `empty_patch`.

### P17. Story 1.3: add AC (throwaway repo on a small runtime tmpfs) [spine: reason token]

**Given** `$XDG_RUNTIME_DIR` has less free space than the base tree
**When** the throwaway repo is built for a worker run
**Then** provisioning fails with `status: error`, `reason: no_space`, the partial agent home and worktree are removed, and no worker starts.

### P18. Story 1.6: add AC (clock steps)

**Given** the wall clock steps backward by 1 h while `ratelimit-until` is set
**When** delegates wait
**Then** no process waits longer than `max(retry_after_s or 60, …)` measured on `time.monotonic()`, and the total-wait check against `max_wait_s` uses monotonic time.

### P19. Story 1.1: add AC (write order, XDG hygiene, id collision)

**Given** stdout is a closed pipe (EPIPE)
**When** `delegate` exits
**Then** `result.json` was already written (tmp in the same directory, then rename) before the stdout line was attempted.

**Given** `XDG_STATE_HOME=state` (relative)
**When** `paths` resolves
**Then** the relative value is ignored, as if unset (XDG spec).

**Given** two dispatches producing the same task id
**When** `runs/<id>` is created
**Then** creation is exclusive and the second regenerates its id.

### P20. Story 1.5: add AC (log append under ENOSPC)

**Given** the disk fills during a `tasks.jsonl` append
**When** the write is short
**Then** the file is truncated back to its pre-append length under the flock, so no partial line remains, and the failure goes to stderr without changing the task's Result.

### P21. Story 2.2: add AC (`--artifact` on patch, repo config lookup, ignored files)

**Given** `--kind patch` with `--artifact <p>`
**When** capture runs
**Then** `<p>` is collected as an artifact and excluded from `patch.diff`, so it never reaches the user's tree.

**Given** `[repos."<main worktree path>"]` config, and `run` invoked from a linked worktree of that repo
**When** the run is provisioned
**Then** `setup` and `env_extra` are found by `repo_id`, not by toplevel.

**Given** a worker whose only new files are under `.gitignore`d paths
**When** the gate fails with `empty_patch`
**Then** the failure summary lists those ignored paths, so attempt 2 sees why.

### P22. Story 1.4 and Story 2.1: add fixtures (Melious down, 401)

**Given** recorded fixtures for connection refused, DNS failure, HTTP 503 and 401
**When** `classify` runs
**Then** each returns `harness_error`, never `ok`, with `detail` of `unreachable`, `server_error` or `auth` respectively.

### P23. Story 1.4 and Story 1.9: add AC (dirty-tree warning and skill line)

**Given** the user's tree has uncommitted changes to tracked files at dispatch
**When** `delegate run` starts
**Then** stderr warns that the worker sees `base_sha` only, and the stdout Result is unaffected.

SKILL.md additionally states:
- the worker sees committed HEAD only, so commit or include the relevant edits in the brief first;
- if the background task ends with no Result line (kill -9 or OOM), treat it as `error` and do the task natively;
- run `land` with `run_in_background` too, because a conflict `land` re-runs acceptance.

### P24. Story 1.8: add AC (probe isolation)

**Given** Melious is unreachable
**When** `delegate probe` runs
**Then** the leak check's pass/fail is printed on its own line before any model line, and is unaffected.

**Given** two concurrent `delegate probe` invocations
**When** the second starts
**Then** it exits 2 with `reason: probe_running` (lock on `probe-repo/`) and leaves the first unaffected.

**Given** a `probe.json` with a date in the future
**When** `run` starts
**Then** it warns as stale.

### P25. Story 2.5: replace the first AC (define which roles get patch probes)

**Given** a config with N roles and their models
**When** `delegate probe` runs
**Then** it prints one line per role × model × `patch` for every role (the schema has no per-role kind), running a built-in one-line edit with `--accept 'test -f probe.txt'` through scratch and the gate, without landing
**And** `probe.json` records the Hermes version, which triggers the staleness warning on mismatch (AD-13).
