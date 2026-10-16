---
title: "PRFAQ Distillate: claude-delegate"
type: llm-distillate
source: "prfaq-claude-delegate.md"
created: "2026-10-16"
purpose: "Token-efficient context for downstream PRD/spec work"
---

## Concept
- Personal tool with an OSS-ready shape. The customer is a heavy Claude Code user running Opus at high/xhigh effort who fans out subagents.
- The pain is Opus and native subagents sharing one account's tokens/sec, so the orchestrator stalls. The secondary pain is the Agent tool missing in some sessions. Quota and cost are not the pain.

## Decisions that amend SPEC.md (commit 3cd9a84)
- **bwrap sandbox for every worker, a launch blocker.** Home secrets are hidden. The project is read-only for read jobs. The only writable paths are the worktree and the artifact dir. Linux-only. This replaces "No sandbox, YOLO".
- **Either harness works alone.** If both are installed, pi takes reads and Hermes takes writes.
- **Read jobs run in any directory** with a read-only bind. Write jobs refuse outside git, because they need a base SHA.
- **A contention spike gates M1:** time an Opus xhigh turn alone versus with 3 Sonnet subagents running, 5 runs each. Stop the project if the turn doesn't slow down.

## Positioning
- The headline is "Opus keeps its speed while open models do the heavy lifting".
- The release claims the verification gate, not a speedup number.
- Rejected framings: quota relief (dishonest) and "keep Opus thinking" (vague).
- Differentiation:
  - Native subagents share the same throughput.
  - claude-code-router translation drops reasoning and caching, and its compatibility with a claude.ai login is unconfirmed.
  - Workers run in their native harness on Melious's OpenAI endpoint.

## Out of scope
- MCP server, parallel writers, a Melious judge model, auto-selecting models, non-Linux sandboxing, and support for other users.

## Risks and open questions
- The contention premise is unmeasured, and it's the crack the whole concept rests on.
- pi exits 0 on provider errors, and #10299 (GLM empty tool call wedges the session) is open. Hermes #89241 (GLM killed after 90 s) is also open. Each needs a spike on a 10-step task.
- The unit of `x-ratelimit-limit: 240` is unknown, so the default concurrency of 4 is a guess.
- Version-class claims need re-checking by 2026-11-01.
- Obsolescence tripwire: a native per-subagent endpoint in Claude Code, or Anthropic raising the throughput ceiling.

## Verdict
- **Forged:** the verification gate, the patch and rebase flow (tested), bwrap (verified), the policy and cost answers.
- **Needs heat:** the speed claim has no number behind it.
- **Cracked:** the unmeasured premise and worker reliability on GLM. Both are fixed by spikes before code.
