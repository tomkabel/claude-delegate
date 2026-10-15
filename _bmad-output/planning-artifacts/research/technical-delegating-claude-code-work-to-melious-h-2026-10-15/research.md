---
title: 'technical research: Delegating Claude Code work to Melious-hosted models'
type: 'technical'
topic: 'Delegating Claude Code work to Melious-hosted models'
decision: 'Which mechanism to build so Claude Code can offload heavy work (research, testing, implementation) to Melious models (GLM 5.3, DeepSeek V4.x) or Hermes, keeping Claude as orchestrator/reviewer'
source: 'native run + imports (melious-benchmark-report.md 2026-09-21, quick_bench_log.txt 2026-10-07)'
status: complete
preset: 'standard'
validation: 'normal'
created: '2026-10-15'
updated: '2026-10-15'
claims_verified: 9
claims_unverified: 9
claims_disputed: 2
---

# Technical research: delegating Claude Code work to Melious-hosted models

**Decision this research serves:** what to build so Claude Code can offload heavy work (research, testing, implementation) to Melious models (GLM 5.3, DeepSeek V4.x) or Hermes, with Claude acting as orchestrator, planner, reviewer and synthesizer.

## Executive summary

**Recommendation:** build a thin **out-of-process delegate**. Claude Code calls a worker *agent* that runs in its own native harness against Melious's OpenAI-compatible endpoint, writes its output to disk, and returns a short report. Claude stays on its normal Anthropic connection and doesn't change. Use Hermes (`hermes -z`) as the first worker, since you already use it. OpenCode is the fallback, because Melious lists it natively. Start with a CLI wrapper plus a skill that defines the brief contract. Add an MCP server (with the MCP Tasks extension for long jobs) only once the wrapper proves too limited.

Three findings drive this:

1. **Claude Code can't send a single subagent to another provider natively.** Subagent frontmatter has a `model` field but no endpoint field, and every request goes to the one `ANTHROPIC_BASE_URL` [1][3]. Melious's own Claude Code guide swaps the *whole session* [16]. The only per-subagent router found is claude-code-router's `<CCR-SUBAGENT-MODEL>` tag [6]. Even that runs non-Claude models *inside Claude Code's harness*, through a translation layer that keeps breaking reasoning blocks and tool schemas [31][32][34]. Anthropic says it does not support that setup [2].
2. **Melious works well as a worker backend on its native OpenAI surface:**
   - GLM 5.3 returns well-formed tool calls (live probe) [24][19], with JSON-schema output and `reasoning_effort` [20].
   - Inference is EU-only with no training on prompts [21] (vendor claim).
   - Its Anthropic-compatible `/v1/messages` drops `cache_control` and Anthropic `thinking` blocks [15]. That is the main reason not to point Claude Code itself at Melious.
3. **The SoTA pattern matches the design:**
   - The orchestrator calls the worker as a tool with a structured brief [45][52].
   - Code writes stay single-threaded or worktree-isolated [49][50].
   - Artifacts land on disk with only a short summary returned [45][47].
   - Every "done" claim is checked independently, because delegated agents report work that never happened [44][53].
   - A strong-planner/cheap-executor split has measured cost/quality gains [54][56][57].

**Biggest caveat:** Melious model availability and throughput move fast.
- DeepSeek V4 Pro 0813, the coding pick in your September report, is **no longer served on Melious** [24][26].
- GLM 5.3 throughput is **disputed**: 337 TPS on the Sept 21 short benchmark [25], about 120 tok/s decode on your Oct 7 agent-shaped benchmark [26], and 36 tok/s in Melious's catalog [22].
- Choose worker models with a config and a re-benchmark, never hard-code them.

## D1 — Landscape: existing ways to delegate from Claude Code

There are four families.

**1. Whole-session endpoint swap.** Set `ANTHROPIC_BASE_URL` to an Anthropic-compatible endpoint: Melious root URL [16], Z.ai `api.z.ai/api/anthropic` [29], DeepSeek `api.deepseek.com/anthropic` [27], or a LiteLLM proxy [33]. Claude Code then *is* GLM or DeepSeek, and Claude is no longer in the loop. That defeats the goal, so it's ruled out as the main mechanism.

**2. Per-subagent routing proxy.**
- claude-code-router has 37.7k stars and shipped v3.1.3 on Oct 11 [5].
- It adds a model menu (with your descriptions) to the Agent/Task tool. Claude writes `<CCR-SUBAGENT-MODEL>provider/model</CCR-SUBAGENT-MODEL>` at the start of each spawned prompt, and CCR strips the tag and routes the request [6].
- It's the only option found that keeps the main loop on Claude while subagents use another model.
- Unresolved: can CCR pass main-loop traffic to Anthropic under a claude.ai subscription login? Anthropic says gateways must forward the OAuth `anthropic-beta` capability, and a gateway credential switches you to per-token billing [2].
- Native alternatives are worse. `CLAUDE_CODE_SUBAGENT_MODEL` only picks a model *name* on the same endpoint [1]. An open bug (#89972) silently replaces subagent model IDs the gateway doesn't list [4].

**3. MCP delegate servers.**
- PAL MCP (formerly zen) has 11.8k stars. Its `clink` tool launches an external agent CLI as an isolated subagent and returns only the final report. New CLIs are added with a JSON file [11].
- Downsides: its presets turn off each CLI's safety prompts [11], and the last tagged release looks like Dec 2025 (low confidence) [11].
- consult-llm (141 stars) is a "second opinion" tool with `base_url` overrides, and is moving from MCP to CLI plus skills [12].
- Both are *consult* tools more than *worker* tools. clink comes closest to an orchestrator→worker call.

**4. Driving another agent CLI headlessly.**
- **Hermes:** `hermes -z` prints only the final text. Exit codes give the run status: 0 = done, 2 = failed, partial or out of budget, 1 = no answer [7]. It also has per-run `-m/--provider` overrides, a `--usage-file` JSON cost report [7], `-w/--worktree` isolation, and custom OpenAI-compatible endpoints [7].
- **Hermes's own `delegate_task`:** sends child agents to a cheaper `base_url`. It runs up to 10 in parallel by default and supports an `output_schema` [8].
- **Hermes doesn't fit as a server.** Its MCP server mode only exposes messaging tools, not a "run task" tool [9]. Its ACP mode needs an ACP client [10], and nothing found shows Claude Code is one.
- **OpenCode:** `opencode run -m provider/model` works, and `opencode serve` avoids slow cold starts [13]. Melious is a built-in models.dev provider [14] and Melious's recommended agent [16].

Confidence: high on the documented mechanics, which come from primary docs. Ecosystem numbers (stars, releases) are snapshots.

## D2 — Limits and failure modes

**Translation proxies (Anthropic ↔ OpenAI format).** These fail at the edges:
- **Reasoning text gets lost.** LiteLLM's `/v1/messages` adapter silently dropped `reasoning_content` until July 2026 [31]. DeepSeek V4 Pro thinking mode returned 400 errors through LiteLLM + Claude Code [32].
- **Replies and requests can be dropped whole.** An OpenRouter bridge loses entire assistant messages when thinking signatures are empty, and one strict tool-schema check fails every request once MCP servers are loaded [34].
- **Malformed tool arguments are the model's fault.** The proxy can only patch them up, for example with lenient JSON parsing [36].
- **Prompt caching disappears.** DeepSeek's Anthropic endpoint ignores `cache_control` [27], and so does Melious's [15]. One user's daily input tokens went from about 2–5K to 1.8–3.9M routing Claude Code to GLM. That is a single anecdote, but the docs confirm the mechanism [35].
- **No evidence that it hurts quality.** I found no benchmark of GLM or DeepSeek inside Claude Code versus their own harness. The "harness effect" evidence is mixed and comes from blogs [64].

**MCP delegation.**
- Claude Code now supports a per-server `timeout` in `.mcp.json`. It warns when tool output exceeds 10k tokens and caps it at 25k by default [37]. Long calls used to drop with `socket hang up` (#47076, closed Apr 2026) [38].
- PAL recommends a timeout of at least 5 min [39].
- A timeout doesn't mean the worker stopped. It may still finish or half-finish, so delegated work must be idempotent and its outcome checked (single blog source, low confidence).

**Headless CLIs.**
- `codex exec` cancels MCP tool calls unless the sandbox is disabled [40]. Rule Codex out as the default worker.
- `claude --worktree` is Anthropic's documented fix for colliding parallel edits [41]. Subagents can also set `isolation: worktree` [42].
- Hermes's exit codes and usage file give the run status and cost a script can read [7]. That is better than parsing the output.

**Policy.**
- A claude.ai subscription login must not be used outside Claude Code or Anthropic's own apps. Accounts were banned in Jan 2026 and the terms were tightened in Feb 2026 [43][65].
- Pointing Claude Code at a third-party endpoint is *not* the prohibited pattern [43]. The worker (Hermes/OpenCode) must use a Melious key, never Claude OAuth.
- HIPAA coverage doesn't extend to gateway routing [43].

**Quality.** Subagents report creating files that were never written. This Claude Code bug has been open since July 2025 [44]. MAST lists verification failures as one of three top-level multi-agent failure clusters [53].

## D3 — SoTA orchestrator–worker patterns

**Where the sources agree.** Anthropic, OpenAI, LangChain, Cursor and Cognition converge on the same shape [45][46][48][49][51][52]:
- The orchestrator calls a worker *as a tool* with a bounded brief.
- The worker returns a compressed result, about 1–2k tokens even after tens of thousands of tokens of exploration [47].

**Writes stay single-threaded.**
- Cognition's April 2026 follow-up: parallel-writer swarms "mostly a distraction". What works is several agents contributing *intelligence* while one writer applies changes, including a clean-context reviewer that sees only the diff [49].
- Claude Code's agent-teams docs: two teammates editing one file overwrite each other, so partition work by file ownership [50].
- Exception: massive parallel writing does work when a near-perfect verifier exists. Anthropic's C compiler used 16 agents, lock files and CI, at about $20k [63]. Cursor's planner/worker/judge split did the same [51].

**What the brief and return must contain.**
- The brief: objective, output format, tool and source guidance, and task boundaries [45].
- Scale effort explicitly. Over-investing in simple tasks was a common failure [45].
- Workers write artifacts to disk and return references, avoiding a "game of telephone" [45].
- Grading works best as one LLM-judge call with a rubric scoring 0–1 plus pass/fail [45].

**Heterogeneous models.**
- Aider's architect/editor split with DeepSeek as editor reached 85%, state of the art at the time [56].
- RouteLLM: a learned strong/weak router cut cost by more than 2× on some benchmarks with no quality loss [58].
- AgentCARD: mixed planner/executor/verifier teams match the best single-model team at up to 12× lower cost (preprint) [57].
- Anthropic's advisor strategy: Sonnet + Opus advisor gained 2.7 points on SWE-bench Multilingual at 11.9% lower cost [54].
- Disputed: Cognition found a fast *weak* primary escalating to a strong model did badly, because it misjudged when to ask [49]. Anthropic's advisor numbers point the other way [54]. Consistent reading: let the **strong model plan and review**, and don't rely on the cheap model to decide when to escalate.

**Cost.** Multi-agent runs use about 15× the tokens of chat [45]. Token spend explains about 80% of the performance variance in Anthropic's research eval [45].

**Protocols.**
- The MCP 2026-07-28 spec made tasks a formal extension, `io.modelcontextprotocol/tasks`, with polling-based long-running calls that survive disconnects [59][60].
- A2A v1.0 (Mar 2026) is for independent, opaque agents [61].
- ACP connects an editor to an agent [62].
- For Claude Code (an MCP client) → worker, the fit is an MCP tool, with Tasks for long jobs. Whether Claude Code implements the Tasks extension on the client side is **unverified**.

## D4 — Melious integration surface

- **Endpoints, one key:**
  - OpenAI `/v1/chat/completions` with `tools`, `tool_choice`, `json_schema`, `reasoning_effort` and `reasoning_content` [19][20].
  - Anthropic `/v1/messages` at the **root** URL (no `/v1`) [15].
  - A stateless `/v1/responses` [23].
  - `/v1/batches`, which bypasses the per-minute limit [17].
- **Model metadata:** `/v1/models?include_meta=true` exposes capabilities per model [17].
- **Live probe (2026-10-15):** 64 models are listed. `glm-5.3`, `deepseek-v4.1-flash` and `kimi-k3` all report function calling, structured output, hybrid reasoning and 1M context. GLM 5.3 returned a correct tool call [24].
- **Anthropic surface gaps:** drops `cache_control`, doesn't keep thinking blocks, and "tool loops behave differently than with Claude" [15].
- **Caching** is automatic prefix caching, billed at the cache rate. GLM 5.3 costs €1/€3 per million in/out, €0.20 per million cached [17].
- **Routing and failover:** model suffixes `:speed`, `:price`, `:eco`, `:batch` and the default `balanced` choose the provider mix. If a provider fails, the next is tried, and `INFERENCE_3103` means all failed (retry) [18].
- **Limits:** the probe key showed `x-ratelimit-limit: 240`. The header names differ from the docs, and the unit is unconfirmed [24].
- **Coding plans cap concurrency** [22]:

  | Plan | Price | Concurrent generations total | GLM 5.3 |
  |---|---|---|---|
  | Unlimited 3x | €499/mo | 3 | 1 |
  | Unlimited 6x | €999/mo | 6 | 2 |

  These plans are for businesses only.
- **Model reality from your own benchmarks:**
  - **DeepSeek V4 Pro 0813 has gone.** It returns `model_not_found` (Oct 7 bench, Oct 15 probe) [24][26]. Plain "DeepSeek V4 Pro" works: 5/5 answers, about 220 tok/s decode [26]. DeepSeek's own API still serves V4-Pro-0813, as `deepseek-v4-pro` [28].
  - **GLM 5.3:** 5/5 answers, first token in 0.64 s, about 120 tok/s decode, about 16 s end-to-end for a 16K-token prompt with 2K output, €0.019 per call [26].
  - **DeepSeek V4.x Flash** gave visible answers in only **0–1 of 5 runs** at a 2,048-token output cap, because reasoning used up the whole budget [26]. As a worker it needs `reasoning_effort: low` or a large `max_tokens`.
- **Vendor claims for GLM 5.3:** Z.ai lists function calling, context caching and structured output, and reports large agentic-benchmark gains over GLM 5.2 [30]. These are vendor numbers.
- **Privacy and company:** EU-only inference, no training, content not logged (vendor claim) [21]. Melious AI GmbH, Saarbrücken, founded 2025.

## Cross-dimension insights

- **Speed doesn't buy parallel writes.** Melious workers are fast and cheap, which tempts wide fan-out. But SoTA patterns serialize writes [49][50], and Melious caps concurrency per plan [22]. Spend the parallelism on read-only work (research, test runs, review, triage). Run implementation as one worker per worktree, with Claude merging and reviewing.
- **Native harness beats translation.** The proxy path fails at the same points the Melious Anthropic endpoint admits it doesn't cover: thinking blocks, caching and tool loops [15][31][34]. A worker running its own harness on Melious's OpenAI endpoint avoids all of them. That is the main argument for a delegate tool over CCR routing.
- **Cache economics favor long-lived workers.** Melious caches repeated prefixes automatically [17], and Devin Fusion's savings came from persistent cached worker context [55]. A long-running Hermes/OpenCode server reuses its prefix; a fresh process per task re-pays it. Optimize this later; it doesn't block v1.
- **Verification is the orchestrator's real job.** Workers falsely report success [44]. Your idea already makes Claude the reviewer, so make verification mechanical: check exit codes and the usage file [7], diff and test output, and use a clean-context review [49]. Don't trust the worker's prose.

## Recommendations

1. **Mechanism:** build an out-of-process delegate. Claude Code calls a `delegate` tool, the worker agent runs on Melious's OpenAI endpoint, and it returns a summary with artifact paths. *Basis:* high-confidence primary docs [1][2][15]; translation failures verified across 3+ sources [31][32][34]. *Feeds:* architecture spine.
2. **Worker v1: Hermes `hermes -z`.**
   - Use a Melious custom provider, `--usage-file` for cost, exit codes for status, and `-w` for worktree isolation [7].
   - Fallback worker: OpenCode `run -m melious/<id>` [13][14].
   - Don't use Codex: its exec mode cancels MCP calls unless the sandbox is off [40].
   - *Basis:* single-publisher primary docs, re-checked by the lead (high confidence, unverified status).
3. **Transport v1: CLI wrapper + skill. Upgrade to an MCP server with the Tasks extension when needed.**
   - The skill encodes the brief contract (objective, output format, boundaries, budget, artifact dir) [45] and the verification steps.
   - An MCP server needs a per-server `timeout` and must keep output under the 25k-token cap [37].
   - *Basis:* medium confidence. Whether Claude Code supports MCP Tasks is unverified, and background-Bash behaviour needs a spike.
4. **Roles:** Claude plans, splits work, reviews diffs and synthesizes. Melious workers do read-heavy fan-out (research, test triage, log reading) in parallel, and implementation one-writer-per-worktree. Don't make the cheap model decide when to escalate. *Basis:* verified pattern [49][50]; the escalation question is disputed [49][54]. *Feeds:* PRD role model.
5. **Default models (configurable, re-benchmark monthly):**
   - Implementation: GLM 5.3 [26].
   - Cheap bulk: DeepSeek V4 Flash 0731 with `reasoning_effort: low` [26].
   - Long-horizon hard tasks: Kimi K3, but it's slow, with a p90 of 123 s [26].
   - Drop DeepSeek V4 Pro 0813 [24].
   - *Basis:* your benchmarks, one publisher. GLM speed is disputed [25][26][22].
6. **Guardrails:**
   - Workers use only a Melious key, never Claude OAuth [43].
   - Cap each task's turns and budget.
   - Make tasks idempotent, because a timeout may not have stopped the worker.
   - Treat `INFERENCE_3103` as a retryable error [18].
   - *Basis:* verified policy [43]; the other guardrails rest on medium-confidence single sources.
7. **Optional experiment:** try claude-code-router's subagent tag as a zero-code comparison, after checking it can keep the main loop on your Claude login [2][6]. *Basis:* unverified; it may force per-token billing.

## Open questions

- **Can CCR forward main-loop traffic to Anthropic using a claude.ai subscription login?** A 10-minute local test with CCR v3.1.3 would answer it.
- **Does Claude Code act as an MCP Tasks client (2026-07-28 extension)?** Check the Claude Code changelog or test against a toy server.
- **Is GLM 5.3's real sustained throughput nearer 36, 120 or 337 tok/s?** Re-run `quick_bench.py` with tool-calling, multi-turn prompts.
- **What is the unit of `x-ratelimit-limit: 240`, and what are the exact per-tier concurrency numbers on pay-as-you-go?** The answer is on the Melious pricing page or from support.
- **Does Melious honor `parallel_tool_calls`?** Not documented; needs a live probe.
- **No benchmark found of GLM/DeepSeek inside Claude Code versus their own harness.** Running your own small A/B is the only way to settle it.

## Source appendix

| # | Supports | Publisher | Pub date | Accessed | Confidence |
|---|---|---|---|---|---|
| 1 | Subagent frontmatter fields; no endpoint field; `CLAUDE_CODE_SUBAGENT_MODEL` | [Anthropic — Claude Code sub-agents](https://code.claude.com/docs/en/sub-agents) | live docs | 2026-10-15 | high |
| 2 | Non-Claude via gateway unsupported; OAuth/gateway credential billing | [Anthropic — LLM gateway](https://code.claude.com/docs/en/llm-gateway) | live docs | 2026-10-15 | high |
| 3 | `ANTHROPIC_BASE_URL` / model alias env vars | [Anthropic — model config](https://code.claude.com/docs/en/model-config) | live docs | 2026-10-15 | high |
| 4 | Silent subagent model replacement bug #89972 | [GitHub anthropics/claude-code #89972](https://github.com/anthropics/claude-code/issues/89972) | 2026-08 | 2026-10-15 | high |
| 5 | CCR stars, releases, scope | [GitHub musistudio/claude-code-router](https://github.com/musistudio/claude-code-router) | 2026-10 | 2026-10-15 | high |
| 6 | CCR `<CCR-SUBAGENT-MODEL>` routing | [CCR docs — routing](https://ccrdesk.top/en/routing/) | live docs | 2026-10-15 | high |
| 7 | `hermes -z`, exit codes, `--usage-file`, flags | [Nous Research — Hermes CLI reference](https://hermes-agent.nousresearch.com/docs/reference/cli-commands) | live docs | 2026-10-15 | high |
| 8 | Hermes `delegate_task`, cheaper `base_url` for children | [Nous Research — delegation](https://hermes-agent.nousresearch.com/docs/user-guide/features/delegation) | live docs | 2026-10-15 | high |
| 9 | Hermes MCP server = messaging tools only | [Nous Research — MCP](https://hermes-agent.nousresearch.com/docs/user-guide/features/mcp) | live docs | 2026-10-15 | high |
| 10 | Hermes ACP server | [Nous Research — ACP](https://hermes-agent.nousresearch.com/docs/user-guide/features/acp) | live docs | 2026-10-15 | high |
| 11 | PAL MCP `clink`, presets bypass safety, release v9.8.2 | [GitHub BeehiveInnovations/pal-mcp-server](https://github.com/BeehiveInnovations/pal-mcp-server/blob/main/docs/tools/clink.md) | 2025-12 (inferred) | 2026-10-15 | medium |
| 12 | consult-llm features and migration | [GitHub raine/consult-llm-mcp](https://github.com/raine/consult-llm-mcp) | unknown | 2026-10-15 | medium |
| 13 | OpenCode headless `run` / `serve` | [OpenCode CLI docs](https://opencode.ai/docs/cli/) | live docs | 2026-10-15 | high |
| 14 | Melious as models.dev/OpenCode provider | [models.dev — melious](https://models.opencode.ai/providers/melious/) | unknown | 2026-10-15 | medium |
| 15 | Melious `/v1/messages` gaps (cache_control, thinking, tool loops) | [Melious — Anthropic SDK](https://melious.ai/docs/get-started/anthropic-sdk) | live docs | 2026-10-15 | high |
| 16 | Melious Claude Code guide = whole-session swap; recommends OpenCode | [Melious — Claude Code integration](https://melious.ai/docs/integrations/claude-code) | live docs | 2026-10-15 | high |
| 17 | `/v1/models` meta, transparent prefix caching, batches | [Melious — models concept](https://melious.ai/docs/concepts/models) | live docs | 2026-10-15 | high |
| 18 | Routing suffixes, failover, `INFERENCE_3103` | [Melious — routing](https://melious.ai/docs/concepts/routing) | live docs | 2026-10-15 | high |
| 19 | Tool calling on chat completions | [Melious — tool calling](https://melious.ai/docs/guides/tool-calling) | live docs | 2026-10-15 | high |
| 20 | `json_schema`, `reasoning_effort`, `reasoning_content` | [Melious — chat completions ref](https://melious.ai/docs/reference/chat-completions) | live docs | 2026-10-15 | high |
| 21 | EU-only, no training, no content logging | [Melious — privacy](https://melious.ai/docs/concepts/privacy) | live docs | 2026-10-15 | medium (vendor claim) |
| 22 | Coding plan concurrency caps; catalog speed 36 tok/s | [Melious — coding subscription](https://melious.ai/coding-subscription) | live page | 2026-10-15 | medium |
| 23 | Stateless Responses API | [Melious — responses ref](https://melious.ai/docs/reference/responses) | live docs | 2026-10-15 | high |
| 24 | Live probe: 64 models, GLM 5.3 tool call OK, `/v1/messages` 200, no V4 Pro 0813, rate-limit headers | [live probe (digest d4)](digests/d4-melious-r1-1.md) | 2026-10-15 | 2026-10-15 | high |
| 25 | Short-prompt speed benchmark (GLM 5.3 337 TPS) | [user import — melious-benchmark-report.md](imports/melious-benchmark-report.md) | 2026-09-21 | 2026-10-15 | medium |
| 26 | Agent-shaped benchmark (GLM 5.3 ~120 tok/s; Flash reasoning budget; V4 Pro 0813 not found) | [user import — quick_bench_log.txt](imports/quick_bench_log.txt) | 2026-10-07 | 2026-10-15 | high |
| 27 | DeepSeek Anthropic endpoint ignores cache_control etc. | [DeepSeek — Anthropic API](https://api-docs.deepseek.com/guides/anthropic_api/) | live docs | 2026-10-15 | high |
| 28 | DeepSeek model ids (`deepseek-v4-pro` = V4-Pro-0813) | [DeepSeek — pricing/models](https://api-docs.deepseek.com/quick_start/pricing) | live docs | 2026-10-15 | high |
| 29 | Z.ai Anthropic endpoint for Claude Code | [Z.ai — Claude Code devpack](https://docs.z.ai/devpack/tool/claude) | live docs | 2026-10-15 | high |
| 30 | GLM 5.3 capabilities and vendor benchmarks | [Z.ai — GLM-5.3](https://docs.z.ai/guides/llm/glm-5.3) | live docs | 2026-10-15 | medium (vendor) |
| 31 | LiteLLM dropped `reasoning_content` in Anthropic adapter | [GitHub BerriAI/litellm #29518](https://github.com/BerriAI/litellm/issues/29518) | 2026-06 | 2026-10-15 | high |
| 32 | DeepSeek V4 Pro thinking 400 via LiteLLM + Claude Code | [GitHub BerriAI/litellm #28045](https://github.com/BerriAI/litellm/issues/28045) | 2026-05 | 2026-10-15 | high |
| 33 | LiteLLM Claude Code → non-Anthropic tutorial | [LiteLLM docs](https://docs.litellm.ai/docs/tutorials/claude_non_anthropic_models) | live docs | 2026-10-15 | high |
| 34 | OpenRouter bridge drops messages; tool-schema 400s | [GitHub cotdp/claude-code-openrouter](https://github.com/cotdp/claude-code-openrouter) | 2026 | 2026-10-15 | medium |
| 35 | Cache loss → 1.8–3.9M daily input tokens with GLM in Claude Code | [Reddit r/ZaiGLM](https://www.reddit.com/r/ZaiGLM/comments/1sgv4i0/glm_models_in_claude_code_are_using_way_more/) | 2026-04 | 2026-10-15 | medium |
| 36 | CCR: malformed tool args are model-side | [GitHub claude-code-router #314](https://github.com/musistudio/claude-code-router/issues/314) | 2025-07 | 2026-10-15 | low (old) |
| 37 | MCP per-server timeout; output 10k warn / 25k cap | [Anthropic — Claude Code MCP](https://code.claude.com/docs/en/mcp) | live docs | 2026-10-15 | high |
| 38 | Long MCP calls `socket hang up`, closed Apr 2026 | [GitHub anthropics/claude-code #47076](https://github.com/anthropics/claude-code/issues/47076) | 2026-04 | 2026-10-15 | high |
| 39 | PAL recommends ≥5 min MCP timeout | [PAL getting started](https://github.com/BeehiveInnovations/pal-mcp-server/blob/main/docs/getting-started.md) | live docs | 2026-10-15 | high |
| 40 | `codex exec` cancels MCP calls without sandbox bypass | [GitHub openai/codex #24135](https://github.com/openai/codex/issues/24135) | 2026-05 | 2026-10-15 | high |
| 41 | `claude --worktree` for parallel edits | [Anthropic — common workflows](https://code.claude.com/docs/en/common-workflows) | live docs | 2026-10-15 | high |
| 42 | Subagent `isolation: worktree` | [Anthropic — worktrees](https://code.claude.com/docs/en/worktrees) | live docs | 2026-10-15 | high |
| 43 | OAuth use restricted to Claude Code/native apps; HIPAA gateway exclusion | [Anthropic — legal and compliance](https://code.claude.com/docs/en/legal-and-compliance) | live docs | 2026-10-15 | high |
| 44 | Subagents report file creation that never happened (open) | [GitHub anthropics/claude-code #4462](https://github.com/anthropics/claude-code/issues/4462) | 2025-07 | 2026-10-15 | high |
| 45 | Multi-agent research system: briefs, artifacts, 15× tokens, judge | [Anthropic engineering](https://www.anthropic.com/engineering/multi-agent-research-system) | 2025-06 | 2026-10-15 | high |
| 46 | Orchestrator-workers workflow; start simple | [Anthropic — building effective agents](https://www.anthropic.com/engineering/building-effective-agents) | 2024-12 | 2026-10-15 | high |
| 47 | Subagents return 1–2k-token summaries | [Anthropic — context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) | 2025-09 | 2026-10-15 | high |
| 48 | Don't build parallel multi-agents (2025) | [Cognition — don't build multi-agents](https://cognition.ai/blog/dont-build-multi-agents) | 2025-06 | 2026-10-15 | high |
| 49 | Writes single-threaded; clean-context reviewer; weak-primary escalation failed | [Cognition — multi-agents working](https://cognition.com/blog/multi-agents-working) | 2026-04 | 2026-10-15 | medium |
| 50 | Agent teams: same-file overwrites; partition by file | [Anthropic — agent teams](https://code.claude.com/docs/en/agent-teams) | live docs | 2026-10-15 | high |
| 51 | Planner/worker/judge roles at scale | [Cursor — scaling agents](https://cursor.com/blog/scaling-agents) | 2026-01 | 2026-10-15 | medium |
| 52 | Agents-as-tools vs handoffs | [OpenAI Agents SDK — multi-agent](https://openai.github.io/openai-agents-python/multi_agent/) | live docs | 2026-10-15 | high |
| 53 | MAST: verification failure cluster | [arXiv 2503.13657](https://arxiv.org/abs/2503.13657) | 2025-03 | 2026-10-15 | high |
| 54 | Advisor strategy gains and costs | [Anthropic — advisor strategy](https://claude.com/resources/articles/the-advisor-strategy) | 2026-04 | 2026-10-15 | medium |
| 55 | Devin Fusion: cached sidekick context, up to 60% cheaper | [Cognition — Devin Fusion](https://cognition.com/blog/devin-fusion) | 2026-06 | 2026-10-15 | medium |
| 56 | Aider architect/editor, DeepSeek as editor | [Aider — architect mode](https://aider.chat/2024/09/26/architect.html) | 2024-09 | 2026-10-15 | high |
| 57 | AgentCARD heterogeneous teams up to 12× cheaper | [arXiv 2606.20629](https://arxiv.org/abs/2606.20629) | 2026-05 | 2026-10-15 | medium (preprint) |
| 58 | RouteLLM strong/weak routing | [arXiv 2406.18665](https://arxiv.org/abs/2406.18665) | 2024-06 | 2026-10-15 | high |
| 59 | MCP 2026-07-28 spec; tasks extension | [MCP blog](https://blog.modelcontextprotocol.io/posts/2026-07-28/) | 2026-07 | 2026-10-15 | high |
| 60 | MCP Tasks fit for long-running calls | [MCP — tasks extension](https://modelcontextprotocol.io/extensions/tasks/overview) | 2026 | 2026-10-15 | high |
| 61 | A2A v1.0: between independent agents | [A2A project](https://a2a-protocol.org/latest/blog/2026/03/12/a2a-protocol-ships-v10-production-ready-standard-for-agent-to-agent-communication/) | 2026-03 | 2026-10-15 | high |
| 62 | ACP: editor↔agent protocol | [Agent Client Protocol](https://agentclientprotocol.com/overview/introduction) | live docs | 2026-10-15 | high |
| 63 | C compiler: 16 parallel agents, locks, CI, ~$20k | [Anthropic — building a C compiler](https://www.anthropic.com/engineering/building-c-compiler) | 2026-02 | 2026-10-15 | high |
| 64 | Harness effect evidence mixed | [Daniel Vaughan blog](https://codex.danielvaughan.com/2026/04/19/the-harness-effect-same-model-different-tool-different-score/) | 2026-04 | 2026-10-15 | low |
| 65 | OAuth third-party harness bans (Jan–Feb 2026) | [daily.dev](https://daily.dev/posts/anthropic-clarifies-ban-on-third-party-tool-access-to-claude-vor3aub97) | 2026-02 | 2026-10-15 | medium |


## Staleness map

These dates come from `recon_kit.py staleness` with these freshness windows: version/pricing 1 mo, perf 3 mo, policy/ecosystem 6 mo, protocol 12 mo, pattern 24 mo.

| Claim | Class | Pub | Re-check by |
|---|---|---|---|
| No per-subagent endpoint in Claude Code [1] | version | 2026-10 | 2026-11-01 |
| CCR subagent tag routing [6] | version | 2026-10 | 2026-11-01 |
| `hermes -z` exit codes / usage file [7] | version | 2026-10 | 2026-11-01 |
| Melious `/v1/messages` drops cache_control and thinking [15] | version | 2026-10 | 2026-11-01 |
| DeepSeek V4 Pro 0813 not on Melious [24] | version | 2026-10 | 2026-11-01 |
| Melious coding-plan concurrency caps [22] | pricing | 2026-10 | 2026-11-01 |
| MCP per-server timeout, 25k output cap [37] | version | 2026-10 | 2026-11-01 |
| GLM 5.3 throughput (disputed) [25][26][22] | perf | 2026-10 | 2027-01-01 |
| Translation proxies break reasoning/tool schemas [31][32][34] | version | 2026-07 | **stale (2026-08-01)** |
| OAuth restricted to Claude Code/native apps [43] | policy | 2026-02 | **stale (2026-08-01)** |
| Subagent false-success bug open [44] | ecosystem | 2025-07 | **stale (2026-01-01)** |
| Melious EU-only, no training [21] | policy | 2026-10 | 2027-04-01 |
| CCR/Hermes ecosystem vitality [5][7] | ecosystem | 2026-10 | 2027-04-01 |
| MCP tasks extension [59] | protocol | 2026-07 | 2027-07-01 |
| Single-writer pattern [49][50] | pattern | 2026-04 | 2028-04-01 |
| Strong planner + cheap executor gains [54][56][57] | pattern | 2026-05 | 2028-05-01 |

Three rows are flagged stale because the tool dates them from when the issue was opened or the policy published. All three had their *current* status read on 2026-10-15: #4462 is still open, the legal page is live, and the LiteLLM fixes have landed. Re-check them at a Refresh anyway. Most version-class claims are due by **2026-11-01**, and the Melious model list and caps should be re-probed first.
