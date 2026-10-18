---
id: SPEC-claude-delegate
companions:
  - stack.md
  - flows.md
  - rejected-alternatives.md
  - ../../planning-artifacts/research/technical-delegating-claude-code-work-to-melious-h-2026-10-15/research.md
  - ../../planning-artifacts/architecture/architecture-claude-delegate-2026-10-16/ARCHITECTURE-SPINE.md
sources:
  - ../../forge/claude-delegate/forged-idea.md
---

> **Canonical contract.** This SPEC and the files in `companions:` are the complete, preservation-validated contract for what to build, test, and validate. Source documents listed in frontmatter are for traceability — consult them only if you need narrative rationale or prose color this contract intentionally omits.

# claude-delegate

## Why

Pain. An Opus orchestrator at high/xhigh effort and its native subagents share one Claude account's tok/s throughput, so the orchestrator stalls whenever subagents fan out; in some sessions the Agent tool is missing outright. Quota and Melious credits barely matter. Moving cheap-to-verify subagent work onto Melious-hosted worker models removes the contention while Claude stays orchestrator and reviewer. The measure is orchestrator responsiveness and wall-clock to verified done, not cost.

## Capabilities

- **CAP-1**
  - **intent:** Claude dispatches a read-heavy task (search, research artifact, test triage, log analysis) to a Melious worker without blocking itself, and receives the declared artifacts.
  - **success:** Launched from Claude Code background Bash, `delegate` returns the declared artifacts and a completion notification while Claude keeps working; the user's tree is unchanged afterwards and no worker worktree remains.
- **CAP-2**
  - **intent:** Claude fans out several delegated tasks in parallel under a concurrency cap.
  - **success:** Launching more tasks than the cap (default 4, configurable) never runs more than cap workers at once; all tasks eventually complete.
- **CAP-3**
  - **intent:** Claude delegates an implementation task carrying an acceptance command, and gets back a patch plus its base SHA.
  - **success:** The worker wrote only inside its own worktree; the wrapper saved patch (new and binary files included) + base SHA and deleted that worktree; a timed-out or killed run leaves no worktree behind, so re-running is safe.
- **CAP-4**
  - **intent:** A delegated patch lands in the user's tree only through a scratch-worktree rebase, and only when Claude runs `delegate land` after reviewing it (sequence in `flows.md`).
  - **success:** `run` never touches the user's tree; `land` applies a clean, gated patch; a rebase conflict stays in the scratch worktree for Claude to resolve (then `land` re-runs acceptance) or `reject`; a clash with uncommitted edits is refused and reported; conflict markers never appear in the user's tree.
- **CAP-5**
  - **intent:** The wrapper gates every result before Claude reviews it (order in `flows.md`).
  - **success:** A task passes only if harness status is success, every declared artifact exists, and (implementation) the acceptance command passes in the scratch worktree after rebase, no protected path changed, and the patch holds no nested repo; a pi run that exits 0 with an error `stopReason` fails the gate. Acceptance at the unpatched base is recorded.
- **CAP-6**
  - **intent:** A failed task gets exactly one retry with the failure output appended, then returns to Claude to do natively.
  - **success:** After a second gate failure the wrapper makes no third attempt and reports hand-back; the worker never escalates on its own.
- **CAP-7**
  - **intent:** Each role (implement, bulk, long-horizon) maps to an ordered model list in one TOML file, with automatic fallback.
  - **success:** On `model_not_found` or `INFERENCE_3103` the wrapper runs the next model in the role's list and logs the switch.
- **CAP-8**
  - **intent:** `delegate probe` runs a smoke task per role to catch harness or model drift.
  - **success:** The command reports pass/fail per role's model; it is run after any pi/Hermes/model upgrade and monthly.
- **CAP-9**
  - **intent:** Every task is bounded and recorded.
  - **success:** A task exceeding its wall-clock or turn limit is stopped and fails the gate; the per-task log holds model, role, attempt, duration, cost, gate result, and Claude's verdict (used, edited, redone) — enough to compute the first-try pass rate per task and whether review plus redo beats doing it natively.
- **CAP-10**
  - **intent:** Claude decides per task whether to delegate, using the cheap-to-verify rule, and prefers `delegate` over the native Agent tool.
  - **success:** A global skill in `~/.claude/skills` states the boundary and invocation; one line in global CLAUDE.md says prefer `delegate`, Agent tool as fallback only.
- **CAP-11**
  - **intent:** A worker cannot reach the user's credentials: nothing outside its worktree and toolchain, no env vars beyond an allowlist.
  - **success:** A worker task that runs `env`, `cat ~/.ssh/*`, `ls ~/.config/gh ~/.config/gcloud` sees only allowlisted vars and no credential files; it can still edit its worktree, run tests, and reach Melious.
- **CAP-12**
  - **intent:** The user can bar specific repos from delegation.
  - **success:** `delegate` run inside a repo on the TOML opt-out list refuses before any worker starts or any content leaves the machine.

## Constraints

- Delegated work consumes no Claude account throughput: no native subagents and no Claude reviewer subagent in the delegate loop.
- Only cheap-to-verify work (mechanical or cheap acceptance) is delegated; planning, architecture, security review, final review, and synthesis stay on Claude.
- Claude reviews the patch, or spot-checks citations in a read-only artifact; it never reads the worker's summary.
- A worker writes only inside its own disposable worktree — every pi run included, since pi needs bash and cannot be held read-only.
- Transport is a `delegate` CLI on PATH, always invoked via Claude Code background Bash (foreground Bash has a hard 10-minute cap).
- Two adapters, split by write mode: pi (lean flags) for read-heavy fan-out, Hermes for implementation.
- Harness status: pi = last `message_end` `stopReason`, never its exit code (pi 1.3.0 still exits 0 on a 401); Hermes = exit code.
- Melious limit is 240 requests per 60 s per key, not a concurrency cap; the wrapper backs off on HTTP 429 until `x-ratelimit-reset`.
- Worker speed only needs to roughly match Sonnet.
- Every worker runs in a bwrap sandbox (worktree read-write, toolchain read-only, empty HOME, `env -i` plus allowlist); see `flows.md`.
- A worker never sees the user's real git dir (it gets a throwaway repo of the base tree), and wrapper git runs with hooks disabled.
- Only tracked files of non-opted-out repos reach Melious; untracked files never enter a worktree.
- Melious pay-as-you-go; no money ceiling. The wrapper computes per-task cost from token counts × the role's price in the TOML, because pi and Hermes cost fields are unreliable on Melious.
- Global install. Build order: M1 = pi read-only fan-out (CAP-1, 2, 5–12); M2 = Hermes implementation and patch flow (CAP-3, 4).

## Non-goals

- MCP server transport in v1.
- Model-based verification: no Melious judge model, no Claude reviewer subagent, no gate-only acceptance.
- A euro spending ceiling, or a Melious coding plan.
- Delegating everything, a fixed task whitelist, or the user deciding per task.
- Per-project install.
- Worker-initiated escalation.

Reasons for each rejection: `rejected-alternatives.md`.

## Success signal

- After 2 weeks of real use, per the wrapper log and user judgment: ≥70% of delegated tasks pass the gate on first try, and Opus no longer stalls during fan-out.
- Kill if <50% pass first try, or Claude's review plus redo costs more than doing the work natively.

## Assumptions

- Orchestrator and subagents contend for a shared per-account tok/s ceiling — user observation, not measured. A spike before M1 measures it; if native fan-out is not ≥1.5× slower than background Bash jobs, M1 stops for a course correction.
