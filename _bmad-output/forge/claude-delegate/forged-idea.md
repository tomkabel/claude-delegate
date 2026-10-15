# claude-delegate — forged idea (Hardened, 2026-10-15)

**Problem.** Opus (high/xhigh effort) and native subagents share one Claude account's tok/s throughput, so the orchestrator stalls under contention. The Agent tool is also missing in some sessions. Quota and Melious credits barely matter. A worker only needs to roughly match Sonnet's speed.

**Boundary.** Cheap-to-verify work goes to Melious workers: search, research artifacts, test triage, logs, and implementation against tests. Planning, architecture, security review, final review and synthesis stay on Claude. Claude decides per task through the skill. Global CLAUDE.md says to prefer `delegate`, and the native Agent tool is a fallback only.

**Harness.** Two adapters, split by write mode:
- pi (lean flags) handles read-heavy fan-out.
- Hermes (`-w`, exit codes, `--usage-file`) handles implementation.
- pi can't be held read-only because it needs bash, so every pi run gets a disposable worktree.

**Transport.** A `delegate` CLI on PATH, always run through Claude Code's background Bash. No MCP server in v1.

**Write and merge.** The worker writes only inside its own worktree. The wrapper saves the patch and the base SHA, then deletes the worktree, which makes the task idempotent. To apply:
1. Create a scratch worktree at the base SHA.
2. Apply the patch and commit.
3. Rebase onto HEAD. A conflict stays in the scratch worktree for Claude to resolve or reject.
4. Apply the result to the user's tree. If it conflicts with uncommitted edits, refuse and report.

**Verify.** The wrapper's gate checks, in order:
- the harness status: the Hermes exit code, or pi's last `stopReason` (never pi's exit code);
- that the declared artifacts exist;
- that the brief's acceptance command passes in the scratch worktree.

Then Claude reads the patch, or spot-checks the citations in a read-only artifact. Claude never reads the worker's summary. On failure: one retry with the failure output appended, then Claude does the task itself.

**Economics.** Pay-as-you-go. The concurrency cap defaults to 4 and is configurable. Each task gets a wall-clock and turn limit, and its cost is logged. There is no euro ceiling.

**Drift.** A TOML file maps each role to an ordered model list:
- implement: GLM 5.3
- bulk: DeepSeek V4 Flash at `reasoning_effort: low`
- long-horizon: Kimi K3

On `model_not_found` or `INFERENCE_3103`, the wrapper falls back to the next model in the list. `delegate probe` runs a smoke task after upgrades and monthly.

**Scope.** Global install. M1 is pi read-only fan-out. M2 is Hermes implementation plus the patch flow.

**Metrics (2 weeks).**
- Success: at least 70% of tasks pass the gate on the first try, and Opus no longer stalls.
- Kill: under 50% pass, or Claude's review and redo work costs more than doing the task natively.

**Rejected.**
- Hermes-only and pi-only harnesses.
- OpenCode (never probed).
- MCP server: 25k-token output cap, Tasks support unverified, and it may be missing in the same sessions that lack the Agent tool.
- Foreground Bash: hard 10-minute cap.
- Branch merge (leaves orphan branches) and in-place writes.
- Plain `git apply --3way` onto HEAD: conflict markers land in the user's tree.
- Gate-only verification, a Melious judge model, and a Claude reviewer subagent (it brings the contention back).
- Coding plan: business-only, and GLM is capped at 1–2 concurrent generations.
- Euro ceiling: pi's cost reporting is unreliable.
- Delegate-everything, a fixed whitelist, and the user deciding per task.

**Open spikes.**
- Before M1: upgrade pi from 0.84.4 to 1.2.0, then re-check the exit-0-on-provider-error behaviour and #10299 on a 10-step GLM task. Also find the unit of `x-ratelimit-limit: 240`; the default of 4 is a guess.
- Before M2: test Hermes #89241 (GLM killed by the 90-second stale detector) on a long task.
