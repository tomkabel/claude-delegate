# D4 — Melious API integration surface (round 1, digest 1)

Accessed 2026-10-15. Melious docs pages carry no visible publication date; "n.d." = undated live page (treated as current as of access).
Format: claim | source | publisher | pub_date | accessed | confidence | class

## 1. Endpoints

- Melious API is a superset of OpenAI `/v1/chat/completions` and Anthropic `/v1/messages`; same base URL and same key for both | https://melious.ai/docs | Melious | n.d. | accessed 2026-10-15 | high | version/compat
- Anthropic Messages endpoint live: POST https://api.melious.ai/v1/messages with `x-api-key` + `anthropic-version` returned HTTP 200 for model `glm-5.3` | live probe 2026-10-15 | — | 2026-10-15 | accessed 2026-10-15 | high | version/compat
- Anthropic base URL must be the root `https://api.melious.ai` (no `/v1`); a trailing `/v1` causes a hang on first token | https://melious.ai/docs/get-started/anthropic-sdk ; https://melious.ai/docs/integrations/claude-code | Melious | n.d. | accessed 2026-10-15 | high | version/compat
- Messages endpoint supports system (string/blocks), multi-turn, Anthropic-shape `tools` + `tool_choice` with `tool_use`/`tool_result`, SSE streaming (`message_start`, `content_block_delta`, `input_json_delta`, `message_stop`), vision, stop sequences/temperature/top_p/top_k; `count_tokens` implemented | https://melious.ai/docs/get-started/anthropic-sdk | Melious | n.d. | accessed 2026-10-15 | high | version/compat
- Messages endpoint gaps: `cache_control` dropped silently; Anthropic `thinking` block shape not preserved (reasoning comes out as output text); less common fine-grained tool streaming events may be absent | https://melious.ai/docs/get-started/anthropic-sdk ; https://melious.ai/docs/integrations/claude-code | Melious | n.d. | accessed 2026-10-15 | high | version/compat
- `claude-*` names are mapped: contains `opus` -> main model, `sonnet` -> secondary, `haiku` -> lightweight (admin-configurable); response echoes the original name, actual model only visible in Melious usage tracking; sending a real model ID bypasses mapping | https://melious.ai/docs/get-started/anthropic-sdk | Melious | n.d. | accessed 2026-10-15 | high | version/compat
- OpenAI Responses API: POST /v1/responses exists (for Codex CLI); stateless — `store` always false, `previous_response_id` rejected, GET/DELETE /v1/responses/{id} return 404; full history must be resent | https://melious.ai/docs/reference/responses | Melious | n.d. | accessed 2026-10-15 | high | version/compat
- Other endpoints documented: embeddings, rerank, images, audio transcriptions, vector_stores, files, `/v1/batches` | https://melious.ai/docs/concepts/models ; https://melious.ai/docs/reference/vector_stores ; https://melious.ai/docs/concepts/rate-limits | Melious | n.d. | accessed 2026-10-15 | high | version/compat
- GET /v1/models lists ids; `?include_meta=true` adds `_meta.capabilities` (function_calling, structured_output, streaming), `_meta.context_length`, `_meta.max_output_tokens`, `_meta.reasoning_type`, `_meta.pricing` | https://melious.ai/docs/concepts/models | Melious | n.d. | accessed 2026-10-15 | high | version/compat
- /v1/models returned 64 models; glm/deepseek/kimi ids present: glm-5, glm-5.1, glm-5.3, glm-5.3-flash, deepseek-r1-0528, deepseek-v3.2, deepseek-v4-flash-0731, deepseek-v4.1-flash, kimi-k2.5, kimi-k2.6, kimi-k2.7-code, kimi-k3. **No DeepSeek V4 Pro (0813) id was listed** | live probe 2026-10-15 | — | 2026-10-15 | accessed 2026-10-15 | high | version/compat
- Auth: Bearer token or `x-api-key`; chat requires scope `inference.chat`; keys prefixed `sk-mel-`, shown once | https://melious.ai/docs/reference/chat-completions ; https://melious.ai/docs/concepts/privacy | Melious | n.d. | accessed 2026-10-15 | high | version/compat
- Request body cap ~10 MB; exceeding context window yields `INFERENCE_3207` | https://melious.ai/docs/concepts/models | Melious | n.d. | accessed 2026-10-15 | high | version/compat

## 2. Tool calling, structured output, reasoning, caching, routing

- Chat completions supports OpenAI `tools`, `tool_choice` (`auto` default, `none`, `required`, named function); streamed tool-call arguments arrive as partial JSON keyed by index | https://melious.ai/docs/guides/tool-calling | Melious | n.d. | accessed 2026-10-15 | high | version/compat
- Tool support is per model via `_meta.capabilities.function_calling`; passing `tools` to a non-tool model returns `INFERENCE_3202`; Melious translates JSON tool shapes to provider-specific (e.g. XML) syntax and advises a max-steps counter | https://melious.ai/docs/guides/tool-calling | Melious | n.d. | accessed 2026-10-15 | high | version/compat
- glm-5.3, deepseek-v4.1-flash, kimi-k3 all report `function_calling: true`, `structured_output: true`, `streaming: true`, `reasoning_type: hybrid`, `context_length: 1000000`; `max_output_tokens` null | live probe 2026-10-15 | — | 2026-10-15 | accessed 2026-10-15 | high | version/compat
- glm-5.3 with one dummy tool via /v1/chat/completions (max_tokens 200, reasoning_effort low) returned `finish_reason: tool_calls` with a well-formed `get_weather({"city":"Berlin"})` call | live probe 2026-10-15 | — | 2026-10-15 | accessed 2026-10-15 | high | version/compat
- `parallel_tool_calls` is not mentioned anywhere in the Melious tool-calling guide or chat reference | https://melious.ai/docs/guides/tool-calling | Melious | n.d. | accessed 2026-10-15 | medium (absence) | version/compat
- `response_format` supports `json_object` and `json_schema` | https://melious.ai/docs/reference/chat-completions | Melious | n.d. | accessed 2026-10-15 | high | version/compat
- `reasoning_effort` (`low`/`medium`/`high`) accepted for reasoning models; thinking returned in `choices[].message.reasoning_content`; usage reports `reasoning_tokens` | https://melious.ai/docs/reference/chat-completions | Melious | n.d. | accessed 2026-10-15 | high | version/compat
- Melious hub: GLM 5.3 has thinking on by default with reasoning effort levels low/high/max, 1M context | https://melious.ai/hub/models/glm-5.3 | Melious | n.d. | accessed 2026-10-15 | medium | version/compat
- Thinking models can spend the whole max_tokens on reasoning_content and emit no answer | /home/notroot/research/ai-systems/melious-ai/AGENTS.md (user notes) | user | n.d. | accessed 2026-10-15 | medium | perf
- No explicit cache markers (Anthropic `cache_control` dropped); transparent provider-side prefix caching reported as `usage.cached_tokens` / `prompt_tokens_details.cached_tokens` (OpenAI) or `cache_read_input_tokens` (Anthropic), billed at cache-read rate | https://melious.ai/docs/concepts/models | Melious | n.d. | accessed 2026-10-15 | high | pricing
- Routing flavors via model suffix: `balanced` (default chat, 40/40/20 price/speed/env), `speed` (20/70/10), `price` (70/20/10), `eco` (20/20/60), `batch` (80/5/15); only these suffixes are stripped; `preset: "non_reasoning"` = `:speed`, `preset: "reasoning"` = quality-leaning route; suffix wins over preset | https://melious.ai/docs/concepts/routing | Melious | n.d. | accessed 2026-10-15 | high | version/compat
- Failover: if first provider errors/times out, next-best provider is tried; all fail -> `INFERENCE_3103` (treat as transient); serving provider in `environment_impact.provider_id` | https://melious.ai/docs/concepts/routing | Melious | n.d. | accessed 2026-10-15 | high | version/compat
- Every response carries extra `environment_impact` and `billing_cost` fields (Anthropic SDK strips them) | https://melious.ai/docs/get-started/openai-sdk | Melious | n.d. | accessed 2026-10-15 | high | version/compat
- Pricing: GLM 5.3 €1.00 in / €3.00 out / €0.20 cache hit per 1M; DeepSeek V4.1 Flash €0.20 / €1.00 / €0.01; DeepSeek V4 Flash 0731 €0.10 / €0.25 / €0.02 | https://melious.ai/hub/models/glm-5.3 ; https://melious.ai/hub/models/deepseek-v4.1-flash | Melious | n.d. | accessed 2026-10-15 | high | pricing

## 3. Limits, privacy, company

- Rate limits are per account (not per key); tiers Free/Pro/Unlimited (concurrency + daily cap)/Enterprise (per-hour budget); exact numbers on pricing page | https://melious.ai/docs/concepts/rate-limits | Melious | n.d. | accessed 2026-10-15 | high | policy
- Docs name headers `X-RateLimit-Limit-Requests` / `-Remaining-Requests` / `-Reset-Requests` and `Retry-After` on 429; live responses actually returned `x-ratelimit-limit: 240`, `x-ratelimit-remaining`, `x-ratelimit-reset` (epoch) — header names differ from docs | https://melious.ai/docs/concepts/rate-limits ; live probe 2026-10-15 | Melious | n.d. | accessed 2026-10-15 | high | policy
- `/v1/batches` bypasses the per-minute counter and is cheaper | https://melious.ai/docs/concepts/rate-limits | Melious | n.d. | accessed 2026-10-15 | high | policy
- Coding subscription: Unlimited 3x €499/mo = 3 concurrent generations (GLM 5.3 up to 1, GLM 5.3 Flash 2, DeepSeek V4.1 Flash 2); Unlimited 6x €999/mo = 6 (GLM 5.3 up to 2); Basic €49 / Pro €149 token-based; "Agents allowed"; business customers only (§14 BGB) | https://melious.ai/coding-subscription | Melious | n.d. | accessed 2026-10-15 | high | pricing
- Coding page lists catalog speeds: GLM 5.3 38 tok/s, GLM 5.3 Flash 94, DeepSeek V4.1 Flash 110, DeepSeek V4 Flash 0731 155 | https://melious.ai/coding-subscription | Melious | n.d. | accessed 2026-10-15 | medium | perf
- No documented request timeout found; user notes record DeepSeek V4.1 Flash TTFT of 91 s once | /home/notroot/research/ai-systems/melious-ai/AGENTS.md | user | n.d. | accessed 2026-10-15 | medium | perf
- Privacy: inference only on EU providers, no non-EU fallback; no training on prompts; prompt/response content not logged | https://melious.ai/docs/concepts/privacy | Melious | n.d. | accessed 2026-10-15 | high | policy
- Coding plans: same EU/EEA-only guarantee, "never logged or used for training" | https://melious.ai/coding-subscription | Melious | n.d. | accessed 2026-10-15 | high | policy
- Company: Melious AI GmbH, founded 2025, HQ Saarbrücken, Germany; co-founders Simon Jakobs (CEO), Dean Fünffrock, Tom Belser, Marc Hornbacher | https://melious.ai/about | Melious | n.d. | accessed 2026-10-15 | high | policy
- DPA and subprocessors pages exist (not read this round) | https://melious.ai/legal/dpa ; https://melious.ai/legal/subprocessors | Melious | n.d. | accessed 2026-10-15 | high | policy

## 4. Integrations

- Claude Code is documented first-class: `ANTHROPIC_BASE_URL=https://api.melious.ai` + `ANTHROPIC_AUTH_TOKEN`; or `melious launch claude-code` (CLI scopes env to the process); pin all of `ANTHROPIC_MODEL`, `ANTHROPIC_SMALL_FAST_MODEL`, `ANTHROPIC_DEFAULT_{OPUS,SONNET,HAIKU}_MODEL`, `CLAUDE_CODE_SUBAGENT_MODEL` to real ids; a set `ANTHROPIC_API_KEY` overrides the token and routes to Anthropic | https://melious.ai/docs/integrations/claude-code | Melious | n.d. | accessed 2026-10-15 | high | version/compat
- Melious states Claude Code burns more tokens than other agents and recommends OpenCode as cheaper for the same model | https://melious.ai/docs/integrations/claude-code | Melious | n.d. | accessed 2026-10-15 | medium | perf
- Documented integrations: Claude Code, OpenCode (recommended), Mistral Vibe, Pi, Codex CLI (via Responses), Hermes Agent (manual provider profile), Aider, Vercel AI SDK, LangChain, LlamaIndex, LiteLLM (one config covers both shapes), Cursor, Continue, OpenClaw; coding page also cites Cline | https://melious.ai/docs/integrations ; https://melious.ai/coding-subscription | Melious | n.d. | accessed 2026-10-15 | high | version/compat
- Melious lists a Requesty partnership (blog) | https://melious.ai/blog/melious-requesty-partnership | Melious | n.d. | accessed 2026-10-15 | low (title only) | version/compat

## 5. Vendor endpoints and claims

- Z.ai offers an Anthropic-compatible endpoint `https://api.z.ai/api/anthropic` for Claude Code (GLM Coding Plan), example maps opus/sonnet -> `glm-5.3[1m]`, haiku -> `glm-5.3-flash[1m]`, `API_TIMEOUT_MS=3000000` | https://docs.z.ai/devpack/tool/claude | Z.ai | n.d. | accessed 2026-10-15 | high | version/compat
- Z.ai: GLM-5.3 = same base as GLM-5.2, post-training only; supports thinking modes, streaming, function calling, context caching, structured output; Terminal-Bench 3.0 4.6->28.3, DeepSWE v1.1 46.2->66.9 (vs GLM-5.2); Z.ai Code Bench 31.4% at High vs Claude Opus 4.8 29.5% (vendor in-house benchmark) | https://docs.z.ai/guides/llm/glm-5.3 | Z.ai | n.d. | accessed 2026-10-15 | medium (vendor claims) | perf
- Melious hub quotes GLM 5.3: 744B MoE, Terminal Bench 2.1 88.2, DeepSWE 66.9, Toolathlon Verified 73.0 | https://melious.ai/hub/models/glm-5.3 | Melious | n.d. | accessed 2026-10-15 | medium | perf
- DeepSeek offers Anthropic format at `https://api.deepseek.com/anthropic`; claude-opus -> `deepseek-v4-pro`, sonnet/haiku -> `deepseek-flash`; `thinking` supported (budget_tokens ignored), `cache_control` ignored, `disable_parallel_tool_use` ignored | https://api-docs.deepseek.com/guides/anthropic_api ; https://api-docs.deepseek.com/quick_start/agent_integrations/claude_code | DeepSeek | n.d. | accessed 2026-10-15 | high | version/compat
- DeepSeek current API models: `deepseek-flash` = DeepSeek-V4.1-Flash, `deepseek-v4-pro` = DeepSeek-V4-Pro-0813; both 1M ctx, max output 384K, tool calls, JSON output, Responses API, Anthropic API; concurrency limits 2500 / 500 | https://api-docs.deepseek.com/quick_start/pricing | DeepSeek | n.d. | accessed 2026-10-15 | high | version/compat
- Melious hub: DeepSeek V4.1 Flash 552B MoE, MIT, reasoning effort 1–100, Terminal-Bench 2.1 90.6, DeepSWE 74.2 | https://melious.ai/hub/models/deepseek-v4.1-flash | Melious | n.d. | accessed 2026-10-15 | medium | perf

## Leads not chased

- https://melious.ai/docs/reference/messages and /reference/count-tokens (full field list, whether `tool_choice: any`/parallel tool use honored)
- https://melious.ai/pricing for exact per-tier RPM/concurrency numbers (probe showed limit 240 on this key)
- https://melious.ai/docs/integrations/litellm and /hermes-agent config blocks
- https://melious.ai/legal/dpa, /legal/subprocessors (retention period, subprocessor list incl. Gcore)
- https://gcore.com/blog/melious-ai-gcore-interview (company/infra background)
- https://melious.ai/docs/concepts/errors (timeout and retry semantics)
- Kimi K3 hub pricing (page scraped but price not extracted)
- Live: parallel tool calls, streaming tool calls on /v1/messages, `reasoning_effort` on deepseek-v4.1-flash

## Looked for but not found

- DeepSeek V4 Pro 0813 on Melious: absent from /v1/models and hub map (only via DeepSeek's own API)
- Any documented `parallel_tool_calls` support on Melious
- Documented server-side request timeout or max stream duration
- Third-party (non-Melious) reports of claude-code-router or OpenRouter using Melious; search returned nothing
- z.ai search for GLM-5.3 tool-calling-specific quality claims beyond the capability list
