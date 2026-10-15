# D5c — Harness SoTA and 2026–2027 trends (round 1, digest 1)

Format: claim | source URL | publisher | pub_date | accessed | confidence | class

## 1. Harness effect (same model, different harness)

- On the official Terminal-Bench 2.0 board (as mirrored by Codesota), Claude Opus 4.6 scores 79.8 in ForgeCode, 75.3 in Capy, 74.7 in Terminus-KIRA, 71.9 in TongAgents, 69.9 in Droid and 66.9 in Crux. That is about 13 points of spread from the harness alone. | https://www.codesota.com/benchmark/terminal-bench-2 | Codesota (mirror of tbench.ai) | 2026 (undated page) | accessed 2026-10-15 | medium-high | perf
- Terminal-Bench ranks agent+model pairs, not bare models. Top TB2.0 entries: Codex/GPT-5.5 82.0, ForgeCode/GPT-5.4 81.8, then ForgeCode, TongAgents, SageAgent, Droid, Capy and Terminus-KIRA. Third-party harnesses (ForgeCode) match or beat the vendors' own harnesses with the same model. | https://www.codesota.com/benchmark/terminal-bench-2 | Codesota | 2026 | accessed 2026-10-15 | medium-high | perf
- The tbench.ai live page now says "Terminal-Bench 4.0". Its table is rendered by JS and came back empty on scrape, so I could not read the primary board directly. | https://www.tbench.ai/leaderboard/terminal-bench/2.0 | Stanford/Laude/Harbor | live | accessed 2026-10-15 | high (that the board exists), n/a (numbers) | landscape
- The model-only TB2.0 view lists GLM-5.1 0.690, DeepSeek-V4-Pro-Max 0.679, Kimi K2.6 0.667, DeepSeek-V4-Flash-Max 0.569 (at $0.09/$0.18 per M) and GLM-5 0.562. The page does not name the harness used. | https://llm-stats.com/benchmarks/terminal-bench-2 | LLM Stats | updated 2026-10-15 | accessed 2026-10-15 | medium | perf
- Terminal-Bench 2.1 (Sept 2026): DeepSeek V4.1 Flash 90.6, Kimi K3 88.3, GLM 5.3 88.2, Claude Opus 4.8 85.0, GLM 5.3 Flash 84.3. Ranked entries ran "through Terminal-Bench's standard harness". The vendor-run Devin CLI result (92.8) is unranked. The author notes that harness and prompt configuration can move scores by about the whole 6-point top band. | https://contracollective.com/blog/terminal-bench-2-1-leaderboard-deepseek-glm-kimi-2026 | Contra Collective (consultancy blog) | 2026-09 | accessed 2026-10-15 | low-medium (secondary source; disagrees with the next row) | perf
- A competing secondary source gives different TB2.1 numbers: Claude Code+Opus 4.8 78.9 and Codex CLI+GPT-5.5 83.4. It also says OpenCode's score "is model-dependent". | https://stackfutures.com/blog/opencode-8m-users-172k-stars-coding-agents/ | StackFutures | 2026-06-12 | accessed 2026-10-15 | low | perf
- SWE-bench "Bash Only" runs a minimal single-bash-tool agent (mini-swe-agent), so "the score reflects the model's own agentic coding ability rather than the harness". Open models (data to Feb 2026): Kimi K2 Thinking 63.4, MiniMax M2 61.0, DeepSeek V3.2 60.0, GLM 4.6 55.4. Overall top is Opus 4.5 at 76.8. | https://llmrun.dev/benchmark/swe-bench-bash | llmrun.dev (aggregating swebench.com) | through Feb 2026 | accessed 2026-10-15 | medium | perf
- mini-swe-agent: an agent class of about 100 lines, bash as its only tool (no tool-calling API needed, so it works with any model), >74% on SWE-bench Verified. Used by Meta, NVIDIA, IBM, Nebius and others. The README says it "beats Claude Code and Codex on DeepSWE" and powers Ramp SWE-Bench. | https://github.com/SWE-agent/mini-swe-agent | Princeton/Stanford SWE-agent team | live README (8.5k stars) | accessed 2026-10-15 | high (README) / medium (the DeepSWE claim was not verified independently) | perf
- Zechner ran pi + Opus 4.5 on Terminal-Bench 2.0 (5 trials per task, eligible for the leaderboard) against Codex, Cursor, Windsurf and other native harnesses. He reports it was competitive (results only as a chart and a results.json gist). He also saw error rates rise during US hours. | https://mariozechner.at/posts/2025-11-30-pi-coding-agent/ | Mario Zechner (pi author) | 2025-11-30 | accessed 2026-10-15 | medium | perf

## 2. Minimal vs maximal debate

- pi's system prompt plus tool definitions come to under 1,000 tokens. It has four tools (read, write, edit, bash), optional read-only grep/find/ls, and AGENTS.md injection. On purpose it has no MCP, no plan mode and no built-in subagents. Zechner's argument: frontier models are "RL-trained up the wazoo" so "there does not appear to be a need for 10,000 tokens of system prompt". He concedes models "have some training on their native coding harness". | https://mariozechner.at/posts/2025-11-30-pi-coding-agent/ | Mario Zechner | 2025-11-30 | accessed 2026-10-15 | high | pattern
- Zechner's case against MCP: Playwright MCP costs 13.7k tokens and Chrome DevTools MCP 18k, about 7–9% of the context window, before any work starts. He recommends CLI wrappers (mcporter) instead. | same | Mario Zechner | 2025-11-30 | accessed 2026-10-15 | high | pattern
- Vercel cut its d0 agent from many specialised tools to a single bash tool (a "file system agent"). Success went from 80% to 100%, with fewer steps and tokens. | https://vercel.com/blog/we-removed-80-percent-of-our-agents-tools | Vercel | 2025-12-22 | accessed 2026-10-15 | high (vendor self-report) | pattern
- Anthropic: "Harness design is key to performance at the frontier of agentic coding." Its long-running work uses a multi-agent harness (planner/generator/evaluator, context resets, structured handoff artifacts). Prompt and harness tuning raised performance "well above baseline" but "eventually hit ceilings". | https://www.anthropic.com/engineering/harness-design-long-running-apps | Anthropic Engineering | 2026-03-24 | accessed 2026-10-15 | high | pattern
- Synthesis (mine, not a quote): the two camps fit together. A minimal loop (bash + edit) is enough per task. The extra value goes into orchestration (decomposition, resets, verification), and that is the orchestrator's job here, not the worker's. | derived from the 3 rows above | — | — | — | medium | pattern

## 2b. What open-model vendors recommend

- Z.ai GLM Coding Plan: works with "20+ agent tools" and names ZCode, Claude Code, Codex, OpenCode, Cline, AutoClaw and OpenClaw. Claude Code is listed first ("Beyond Claude Code, it also supports…"). | https://docs.z.ai/devpack/overview | Z.ai | live docs | accessed 2026-10-15 | high | landscape
- DeepSeek's coding-agents guide gives integration steps for Claude Code, OpenCode (requires >= v1.14.24) and OpenClaw. There is also a dedicated Claude Code quick-start. | https://api-docs.deepseek.com/guides/coding_agents/ | DeepSeek | live docs | accessed 2026-10-15 | high | landscape
- Moonshot ships its own harness, Kimi Code CLI. It reads AGENTS.md, supports .agents/skills, MCP, and ACP via `kimi acp` (Zed, JetBrains). | https://github.com/moonshotai/kimi-code | Moonshot AI | live README | accessed 2026-10-15 | high | landscape
- Trend (two sources: Z.ai and DeepSeek docs): open-model vendors make Claude Code compatibility the main integration path and OpenCode the second. None of them names pi, Goose, Crush or Aider. | docs.z.ai + api-docs.deepseek.com | — | — | accessed 2026-10-15 | medium-high | landscape

## 3. Plumbing standards

- The Agent Client Protocol agent list includes Claude Agent, Codex CLI, Gemini CLI, Goose, OpenCode, Kimi CLI, Pi (via the pi-acp adapter), Hermes Agent, Cline, Cursor, GitHub Copilot, Factory Droid, Junie, Kiro CLI, Qwen Code, Mistral Vibe, OpenHands, Augment and others. ACP also has a registry. Every candidate harness in this decision except Aider and Crush appears on it. | https://agentclientprotocol.com/get-started/agents | ACP (Zed Industries-led) | live | accessed 2026-10-15 | high | protocol
- pi ships headless operation via JSON streaming and an RPC mode, configures custom models/providers in JSON, and has a unified multi-provider API (pi-ai). The post lists OpenAI-compatible quirks pi works around: `max_tokens` vs `max_completion_tokens`, `developer` role support, inconsistent usage/cache reporting. | https://mariozechner.at/posts/2025-11-30-pi-coding-agent/ | Mario Zechner | 2025-11-30 | accessed 2026-10-15 | high | protocol
- AGENTS.md is read by pi (global + project) and Kimi Code (the repo itself ships AGENTS.md and .agents/skills). | pi post; https://github.com/moonshotai/kimi-code | — | — | accessed 2026-10-15 | high | protocol

## 4. Trends 2026–2027

- OpenCode: 172k GitHub stars and 8M MAU (June 2026), "most-starred" coding agent. Same source gives Claude Code ~122k and Codex CLI ~83k stars. | https://stackfutures.com/blog/opencode-8m-users-172k-stars-coding-agents/ | StackFutures | 2026-06-12 | accessed 2026-10-15 | medium (single secondary source) | landscape
- Multi-harness orchestrators treat agent CLIs as interchangeable workers. Vibe Kanban supports Claude Code, Codex, Copilot, Gemini CLI, Amp, Cursor CLI, OpenCode, Factory Droid, CCR (Claude Code Router) and Qwen Code. | https://www.vibekanban.com/docs/supported-coding-agents | Vibe Kanban (BloopAI) | live docs | accessed 2026-10-15 | high | landscape
- Benchmarks are moving to score agent+model pairs, and third-party harnesses (ForgeCode, Terminus-KIRA, SageAgent) now share the top of the board with vendor harnesses. | codesota TB2.0 + contracollective TB2.1 | — | 2026 | accessed 2026-10-15 | medium | landscape
- FORECAST (my inference, not sourced): over 2026–27 the open-model / frontier score gap on terminal tasks keeps closing (GLM 5.3 and Kimi K3 within about 2–3 points of frontier models on TB2.1, per a low-confidence source). If so, harness choice for workers will hinge on cost, headless/ACP plumbing and tool-format compatibility more than on raw score. | derived | — | — | — | low | forecast

## 5. SoTA answer for "cheap open model as worker under a strong orchestrator"

- The evidence points to three things:
  1. Use a minimal bash+edit loop. mini-swe-agent, pi and Vercel all show this keeps or improves accuracy with strong models.
  2. Pick a harness the model vendor already targets. Z.ai and DeepSeek both target the Claude Code tool format, with OpenCode second.
  3. Choose a harness with a headless JSON/RPC or ACP interface so the orchestrator can drive it.

  Harness spread on TB2.0 for one model (~13 pts) means that without a controlled run, an untested harness could cost more than the model gap. | synthesis of the rows above | — | — | — | medium | pattern

## Leads not chased
- The pi Terminal-Bench results.json gist (https://gist.github.com/badlogic/f45e8f6e481e5ab7d3a50659da84edaa) has the exact pi vs Terminus vs Codex numbers.
- DeepSWE evaluation-harness blog (https://deepswe.datacurve.ai/blog): the scrape returned almost nothing. This is where the "mini-swe-agent beats Claude Code/Codex" claim would be checked.
- Anthropic "effective harnesses for long-running agents" (2025-11-26) and InfoQ's 2026-04 coverage of the three-agent harness.
- explainx.ai "how to run GLM 5.2 coding plan agent harnesses 2026" and the harnesses.sh / tokenstead harness directories.
- The ACP registry (github.com/agentclientprotocol/registry) release cadence, as an adoption trend signal.
- Terminus-KIRA (a Terminus variant on TB2.0) and what makes it differ from Terminus-2.

## Looked for but not found
- A readable primary tbench.ai table (JS-rendered; the live page now says TB 4.0). I found no TB entries pairing GLM/DeepSeek/Kimi with pi, OpenCode, Hermes, Goose, Crush or Aider.
- A 2026 controlled study varying only the harness for an open-weight model.
- Stack Overflow 2026 survey or State-of-AI-agents share data on harnesses.
- Any vendor statement that GLM/Kimi/DeepSeek were RL-trained on a specific harness's tool schema. Only Zechner's speculation exists.
- "Harness as a service" offerings and sandbox (e2b/Daytona/Modal) adoption data were not searched (out of budget).
- Any Moonshot recommendation for a third-party harness beyond its own Kimi Code CLI.
