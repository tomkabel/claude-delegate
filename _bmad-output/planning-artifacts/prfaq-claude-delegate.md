---
title: "PRFAQ: claude-delegate"
status: "complete"
created: "2026-10-15"
updated: "2026-10-16"
stage: 5
inputs:
  - _bmad-output/forge/claude-delegate/forged-idea.md
  - _bmad-output/planning-artifacts/research/technical-delegating-claude-code-work-to-melious-h-2026-10-15/research.md
---

# claude-delegate: Opus keeps its speed while open models do the heavy lifting

## For Claude Code users who run Opus hard, delegated grunt work stops slowing the main session

**2026-12-01** — claude-delegate is a small command-line tool plus a Claude Code skill. It lets Claude hand off searches, research, test triage, log reading and spec'd implementation to open models (GLM, DeepSeek, Kimi) using your own Melious API key. Opus keeps planning, reviewing and talking to you at full speed.

Running Opus at high effort, you fan out three or four subagents to search the codebase and run tests. Then Opus itself slows to a crawl, because every subagent draws on the same account throughput it needs. You sit and watch the orchestrator stall on its own helpers. In some sessions the subagent tool isn't there at all.

Work that's cheap to check leaves the Claude account. It runs in Hermes or pi on open models, in a sandbox that can't see your secrets, and comes back as a file or a patch, never as prose you have to trust. Nothing lands in your tree until its tests pass and Claude has read the diff.

> "Opus should spend its turns on decisions. Workers do the legwork, and Claude checks the receipts."
> — the author

### How It Works

You work in Claude Code as usual. When a task fits, Claude runs `delegate` in the background with a short brief, keeps working, and gets notified when the result lands. Read jobs return an artifact file and work in any directory. Write jobs return a patch, which is rebased onto your HEAD in a scratch worktree, so a conflict never touches your files.

> "I stopped noticing the subagents. Opus just stays fast."
> — target user

### Getting Started

1. Install `delegate`, the skill, and whichever worker harness you already have: pi, Hermes, or both.
2. Put a Melious key in the config.
3. Add one line to `CLAUDE.md`.

`delegate probe` checks that your models still answer.

---

## Customer FAQ

### Q: Will Claude's review eat the time I saved?
A: It might. That's the kill condition. Claude reads diffs and spot-checks citations instead of redoing the work, and only delegates tasks that are cheap to verify. If, after two weeks, review plus redo costs more than doing the work natively, or fewer than 50% of tasks pass the gate, the tool is dropped.

### Q: Why not just use native subagents with Sonnet or Haiku?
A: They draw on the same Claude account throughput as Opus, which is the cause of the stall. They're also missing in some sessions. claude-delegate keeps the native Agent tool only as a fallback.

### Q: Why not claude-code-router, which routes subagents to other models?
A: It runs open models inside Claude Code's harness through a translation layer that drops reasoning blocks and caching and breaks tool schemas. On top of that, nobody has confirmed it can keep your main loop on a claude.ai login. Workers here run in their own native harness on Melious's OpenAI endpoint.

### Q: How do I know a worker didn't just claim success?
A: You don't take its word for anything. The gate checks three things: the harness status (Hermes's exit code, or pi's final `stopReason`, never its exit code), that the declared files exist, and that your acceptance command passes after the rebase. Claude reads the patch, never the summary. On failure there's one retry, then Claude does the task itself.

### Q: Can a worker read my SSH keys or tokens?
A: No. Every worker runs under bubblewrap: home secrets are hidden, the project is read-only for read jobs, and the only writable paths are the job's worktree and artifact dir. This is Linux-only.

### Q: Do I need both pi and Hermes?
A: No. Either one handles every job type on its own. With both installed, pi takes the read jobs (it's faster) and Hermes takes the writes (worktrees and real exit codes).

### Q: Does it work outside a git repo?
A: Read jobs do. Write jobs refuse to run outside git, because the patch flow needs a base commit.

### Q: What does it cost?
A: Melious pay-as-you-go. GLM 5.3 is €1 in and €3 out per million tokens, about €0.02 for a typical call. Every task's cost is logged. There's no euro ceiling, but every task has time, turn and concurrency caps.

### Q: Does this break Anthropic's terms?
A: No. Workers use a Melious key only, never your Claude login. Claude Code itself stays on its normal connection.

### Q: What happens when Melious drops a model?
A: Each role has an ordered list of models. On `model_not_found` or `INFERENCE_3103`, the wrapper falls back to the next one and logs the switch. `delegate probe` catches drift after upgrades.

---

## Internal FAQ

### Q: Is the problem even real?
A: It's unmeasured. Contention is the author's observation. Before any M1 code, a one-hour spike times the same Opus xhigh turn alone and then with three Sonnet subagents running, five runs each. If the turn doesn't slow down, the project stops.

### Q: What's the hardest technical part?
A: Making worker status trustworthy. pi exits 0 on provider errors, its GLM empty-tool-call wedge (#10299) is still open, and Hermes kills GLM after 90 seconds of silence (#89241). The time and turn limits plus the gate cover all three, but each needs a spike on a 10-step task.

### Q: What's the maintenance burden?
A: pi and Hermes ship releases weekly or daily, and Melious models change monthly. Version-class claims need re-checking by 2026-11-01. The answer is `delegate probe` after every upgrade, plus model lists in config instead of code.

### Q: What would make this obsolete?
A: Claude Code gaining a per-subagent endpoint, or Anthropic lifting the shared throughput ceiling. Either one turns this into a thin config. That's acceptable, because v1 is small.

### Q: What do we say no to?
A: An MCP server, parallel writers, a Melious judge model, auto-picking models from benchmarks, and Windows or macOS sandboxing.

### Q: Who maintains it if it goes open source?
A: Only the author, and only for their own setup. OSS-ready means installable by someone else (either harness works alone, no hardcoded paths), not supported.

---

## The Verdict

**Forged in steel**
- The verification story is concrete: harness status, then artifacts, then the acceptance command, then Claude reads the diff.
- The merge flow was tested in a throwaway repo.
- Sandboxing was verified on this machine.
- The cost and Anthropic-policy answers hold up.

**Needs more heat**
- The headline promise "Opus keeps its speed" has no number behind it. The press release deliberately claims the gate, not a speedup.
- The user quote is aspirational.

**Cracks in the foundation**
- The premise itself is unmeasured. If Opus's slowdown isn't contention, the product solves nothing. Fix: run the 1-hour contention spike before M1 (decided).
- Worker reliability on GLM rests on open bugs in both harnesses. Fix: run the pi 1.2.0 and Hermes spikes on 10-step tasks before each milestone.

<!-- coaching-notes-stage-1
concept_type: personal tool with an OSS-ready shape (the customer is the author, written so another Claude Code power user could adopt it). Chosen via tiltrank; the recommended "personal internal tool" was overridden.
Research (97 sources, 2026-10-15) served as the competitive scan. No Agent tool in this session, so analysis was done inline.
-->
<!-- coaching-notes-stage-2
headline: "Opus keeps its speed" chosen over "Keep Opus thinking" (vague) and "Subagents off your quota" (dishonest: quota isn't the pain).
claim: the release promises the gate, not a speed number (nothing measured). The user quote is kept as aspirational.
-->
<!-- coaching-notes-stage-3
Gaps forced and decided:
- bwrap sandbox is a launch blocker (verified on this machine: project read-only, ~/.ssh hidden, artifact dir writable).
- Either harness works alone.
- Read jobs work in any directory; write jobs require git.
These AMEND SPEC.md (commit 3cd9a84), which says "No sandbox, YOLO" for pi and assumes both harnesses.
-->
<!-- coaching-notes-stage-4
Contention spike before M1 decided (1 hour, Opus xhigh turn solo vs with 3 Sonnet subagents, 5 runs each); stop if no slowdown.
Obsolescence tripwire: Claude Code per-subagent endpoint, or a raised throughput ceiling.
-->
