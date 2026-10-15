---
id: SPEC-claude-delegate
companions:
  - stack.md
  - flows.md
  - rejected-alternatives.md
  - ../../planning-artifacts/research/technical-delegating-claude-code-work-to-melious-h-2026-10-15/research.md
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
  - **success:** The worker wrote only inside its own worktree; the wrapper saved patch + base SHA and deleted that worktree; a timed-out or killed run leaves no worktree behind, so re-running is safe.
- **CAP-4**
  - **intent:** A delegated patch lands in the user's tree only through a scratch-worktree rebase (sequence in `flows.md`).
  - **success:** A clean rebase applies to the user's tree; a rebase conflict stays in the scratch worktree for Claude to resolve or reject; a clash with uncommitted edits is refused and reported; conflict markers never appear in the user's tree.
- **CAP-5**
  - **intent:** The wrapper gates every result before Claude reviews it (order in `flows.md`).
  - **success:** A task passes only if harness status is success, every declared artifact exists, and (implementation) the acceptance command passes in the scratch worktree after rebase; a pi run that exits 0 with an error `stopReason` fails the gate.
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
  - **success:** A task exceeding its wall-clock or turn limit is stopped and fails the gate; the per-task log holds model, role, attempt, duration, cost, and gate result — enough to compute the first-try pass rate.
- **CAP-10**
  - **intent:** Claude decides per task whether to delegate, using the cheap-to-verify rule, and prefers `delegate` over the native Agent tool.
  - **success:** A global skill in `~/.claude/skills` states the boundary and invocation; one line in global CLAUDE.md says prefer `delegate`, Agent tool as fallback only.

## Constraints

- Delegated work consumes no Claude account throughput: no native subagents and no Claude reviewer subagent in the delegate loop.
- Only cheap-to-verify work (mechanical or cheap acceptance) is delegated; planning, architecture, security review, final review, and synthesis stay on Claude.
- Claude reviews the patch, or spot-checks citations in a read-only artifact; it never reads the worker's summary.
- A worker writes only inside its own disposable worktree — every pi run included, since pi needs bash and cannot be held read-only.
- Transport is a `delegate` CLI on PATH, always invoked via Claude Code background Bash (foreground Bash has a hard 10-minute cap).
- Two adapters, split by write mode: pi (lean flags) for read-heavy fan-out, Hermes for implementation.
- Harness status: pi = last `message_end` `stopReason`, never its exit code; Hermes = exit code.
- Worker speed only needs to roughly match Sonnet.
- Melious pay-as-you-go; per-task cost is logged; no money ceiling (pi cost reporting is unreliable).
- Global install. Build order: M1 = pi read-only fan-out (CAP-1, 2, 5, 6, 7, 8, 9, 10); M2 = Hermes implementation and patch flow (CAP-3, 4).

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

- Orchestrator and subagents contend for a shared per-account tok/s ceiling — user observation, not measured.
- Concurrency default of 4 is a guess until the unit of `x-ratelimit-limit: 240` is known.

## Open Questions

- Before M1: after upgrading pi 0.84.4 → 1.2.0, does `--mode json` still exit 0 on provider errors, and does #10299 (empty GLM tool call wedges the session) appear on a 10-step GLM task?
- Before M1: what is the unit of Melious `x-ratelimit-limit: 240` (sets the real concurrency default)?
- Before M2: does Hermes #89241 (GLM killed by the 90-second stale detector) hit long implementation tasks?
- Repo content and worker bash go to a third party and run with the user's environment: which data may leave the machine, and which env vars/secrets must be stripped from worker processes?
