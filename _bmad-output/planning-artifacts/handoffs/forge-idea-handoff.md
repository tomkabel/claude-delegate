/bmad-forge-idea

## Intent (already answered, skip discovery)

- **Idea:** `claude-delegate`, a delegation layer that lets Claude Code hand heavy work (research, test runs and triage, log reading, implementation) to worker agents running on Melious-hosted models (GLM 5.3, DeepSeek V4.x Flash, Kimi K3). Claude stays orchestrator, architect, planner, reviewer and synthesizer, and must be usable from any Claude Code task or workflow, not just this repo.
- **Session goal:** test it and make it better. Turn the research recommendation into locked decisions that can feed `bmad-spec`, or kill parts that don't hold. Target exit: **Hardened**, with `forged-idea.md`.
- **New or existing:** new project. Repo `/home/notroot/Documents/claude-delegate` has no code yet, only BMad setup.

## Source material (read before the first question; treat as source of truth)

1. `/home/notroot/Documents/claude-delegate/idea.md`: the original brain dump.
2. `/home/notroot/Documents/claude-delegate/_bmad-output/planning-artifacts/research/technical-delegating-claude-code-work-to-melious-h-2026-10-15/research.md`: the completed technical research, D1–D5 with 97 sources. Read the Executive summary, D5, Cross-dimension insights, Recommendations and Open questions in full.
3. The same folder's `digests/` (d1–d5c) and `imports/` (the user's Melious benchmarks). Open these only when a branch needs the underlying evidence.
4. `~/research/ai-systems/melious-ai/`: the user's benchmark scripts and results.

## Settled by the research (don't reopen without new evidence)

- Claude Code can't route one subagent to another provider natively: there's no per-subagent endpoint, and `ANTHROPIC_BASE_URL` covers the whole session. Swapping the whole session to Melious removes Claude from the loop, so it's ruled out.
- Translation proxies (CCR, LiteLLM, OpenRouter bridges) break thinking blocks, caching and tool schemas. Melious `/v1/messages` drops `cache_control` and thinking. Workers must run in their **own native harness on Melious's OpenAI-compatible endpoint**.
- The SoTA shape:
  - The worker is called as a tool with a bounded brief.
  - Artifacts go to disk and the worker returns a summary of 1–2k tokens.
  - Writes are single-threaded or one writer per worktree.
  - Parallelism goes to read-only work.
  - Claude verifies every "done" claim mechanically, because workers falsely report success.
- Workers use a Melious API key only, never Claude subscription OAuth (Anthropic policy).
- Codex CLI, Goose, Crush and Aider are out as worker harnesses.
- DeepSeek V4 Pro 0813 is no longer served on Melious.

## Research recommendation under test

An out-of-process `delegate` CLI wrapper plus a Claude Code skill that encodes the brief contract and the verification steps. The wrapper owns worktrees, turn and time budgets, status parsing and verification. Worker harnesses sit behind a per-harness adapter: **pi lean** by default, Hermes as the second adapter, OpenCode as runner-up. Upgrade to an MCP server with the Tasks extension only if the CLI proves too limited. Default models: GLM 5.3 for implementation, DeepSeek V4 Flash with `reasoning_effort: low` for bulk, Kimi K3 for long-horizon work. All configurable.

## Branches to forge, in dependency order

1. **The problem itself.** What is the binding constraint: Claude usage limits, cost, speed, or context-window pollution? Claude Code already has a native Agent tool that runs Haiku and Sonnet. Why isn't that enough? If the answer is weak, the project shrinks or dies here.
2. **Delegation boundary.** Which task classes go to workers and which never leave Claude? Who decides per task: Claude's judgment through the skill, a rule in CLAUDE.md, or the user? The research says never let the cheap model decide when to escalate.
3. **Worker harness.** pi wins only under the "wrapper owns plumbing" weighting. Hermes wins under the stated weights, and the user already runs Hermes daily as their second harness, which the matrix never scored. pi's weak points: YOLO with no sandbox, exit 0 on provider errors, and open GLM issue #10299. Decide the v1 default and whether shipping two adapters on day one is justified (YAGNI).
4. **Transport and blocking.** Choose between a synchronous CLI call (Bash timeouts), Claude Code background Bash, and an MCP server (25k output cap, per-server timeout; MCP Tasks client support is unverified). What does Claude do while a worker runs?
5. **Write model and merge.** Read-only fan-out versus worktree writes. Who merges a worker's worktree, and what happens on conflict or a half-finished timeout? Work must be idempotent.
6. **Verification contract.** What counts as "done", mechanically? Exit status, files present, diff, tests passing, a clean-context Claude review. What does Claude do on failure: retry, escalate, or do it itself?
7. **Economics and concurrency.** Pay-as-you-go versus the Melious coding plans, which cap GLM 5.3 at 1–2 concurrent generations and would throttle any fan-out. Is there a per-task budget ceiling? GLM throughput is disputed (36, 120 or 337 tok/s).
8. **Scope and distribution.** Global install (`~/.claude/skills` plus a CLI on PATH) or per-project? What is the smallest v1 that proves value, and what are its success and kill metrics (cost saved, Claude tokens saved, task pass rate)?
9. **Model drift.** Melious models and throughput change monthly. Decide on a config format, a re-probe or benchmark cadence, and fallback when a model id disappears.

## Open spikes from the research

These are discoverable facts. Check them yourself rather than asking the user, or record them as assumptions with a spike owner.

- Does pi v1.2.0 still exit 0 on provider errors in `--mode json`, and does #10299 bite on a 10-step task?
- What are OpenCode's real footprint and exit codes? It was never probed.
- Is Claude Code an MCP Tasks client?
- Does Melious honour `parallel_tool_calls`, and what unit is `x-ratelimit-limit: 240`?
- Can CCR keep the main loop on a claude.ai login? Only matters if CCR stays an optional experiment.

## Constraints on the session

- The user prefers terse output and lazy, minimal designs: no abstractions without a second implementation, and YAGNI on scaffolding. Use this as a lens against over-building, for example on the two-adapter question.
- The research is dated 2026-10-15. Most version-class claims need re-checking by **2026-11-01**.
- On a Hardened exit, write `forged-idea.md` as input for `bmad-spec`.
