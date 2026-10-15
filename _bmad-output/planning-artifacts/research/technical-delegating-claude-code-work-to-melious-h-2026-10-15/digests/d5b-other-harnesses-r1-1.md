# d5b — Other worker harnesses (OpenCode, Codex CLI, Goose, Crush, Aider) — round 1

Accessed 2026-10-15. Retrieval: firecrawl (scrape/search) + `gh api` / `gh issue` / `gh search issues` against GitHub. Repo stats from `gh api repos/<r>` on 2026-10-15.

## Screen

| Candidate | G1 one-shot | G2 custom OpenAI-compat base URL | G3 Linux | G4 no Claude login | Verdict |
|---|---|---|---|---|---|
| OpenCode (`anomalyco/opencode`, formerly sst/opencode) | PASS — `opencode run [message]`, `--format json`, `--auto` | PASS — `@ai-sdk/openai-compatible` + `options.baseURL`; Melious is a built-in models.dev provider | PASS — linux release assets | PASS — API key via env/`auth login` | Survivor |
| Codex CLI (`openai/codex`) | PASS — `codex exec`, `--json`, `-o`, `--output-schema` | PASS w/ caveat — custom `model_providers` accept only `wire_api = "responses"` (chat removed); Melious Responses endpoint used | PASS (Rust binary; npm) | PASS — API-key provider, no ChatGPT login needed for custom provider | Survivor (Responses-only caveat) |
| Goose (`aaif-goose/goose`, formerly block/goose) | PASS — `goose run -t/--instructions/--recipe`, `--no-session`, `--output-format json|stream-json` | PASS — OpenAI provider with `OPENAI_HOST`+`OPENAI_BASE_PATH`, or custom/declarative providers | PASS | PASS | Survivor (no Melious doc page) |
| Crush (`charmbracelet/crush`) | PASS — `crush run [prompt]` ("Run a single non-interactive prompt and exit"), `-q`; no JSON output flag found | PASS — custom providers "for both OpenAI-compatible and Anthropic-compatible" APIs; `provider add --base-url` | PASS (Go) | PASS | Survivor (weak headless output; FSL licence) |
| Aider (`Aider-AI/aider`) | PASS — `--message`/`--message-file`, `--yes` | PASS — `OPENAI_API_BASE` + `openai/<model>` via LiteLLM | PASS (Python) | PASS | Pass gates, but stale (last release 2025-08-09) and not an agentic shell-running loop in the same sense |

## Claims

### OpenCode
- `opencode run [message..]` runs non-interactively; flags include `--format default|json` (raw JSON events), `--model provider/model`, `--agent`, `--file`, `--dir`, `--session/--continue/--fork`, `--attach <url>`, `--port`, `--variant`, `--auto` | https://opencode.ai/docs/cli/ | Anomaly/OpenCode | n.d. (live docs) | accessed 2026-10-15 | high | primary-doc
- `opencode serve` + `opencode run --attach http://localhost:4096` reuses a running server "to avoid MCP server cold boot times on every run"; server supports basic auth via `OPENCODE_SERVER_PASSWORD` | https://opencode.ai/docs/cli/ | Anomaly/OpenCode | n.d. | accessed 2026-10-15 | high | primary-doc
- `opencode run --auto` auto-approves permissions that would otherwise "ask"; explicit `deny` rules still enforced. Permission config is `allow`/`ask`/`deny` per tool with glob patterns (e.g. `bash: {"rm *":"deny"}`), plus `external_directory` rules | https://opencode.ai/docs/permissions/ | Anomaly/OpenCode | n.d. | accessed 2026-10-15 | high | primary-doc
- Custom OpenAI-compatible provider: `provider.<id>.npm = "@ai-sdk/openai-compatible"`, `options.baseURL`, `models` map; docs tip: "If tool calls aren't working well, pick a loaded model with strong tool-calling support" | https://opencode.ai/docs/providers/ | Anomaly/OpenCode | n.d. | accessed 2026-10-15 | high | primary-doc
- Melious documents OpenCode as "our recommended pick"; Melious is a built-in models.dev provider so only `MELIOUS_API_KEY` is needed; `melious launch opencode` generates `opencode.json` via `OPENCODE_CONFIG` from live `/v1/models` and pins base URL via `OPENCODE_CONFIG_CONTENT`; talks Chat Completions | https://melious.ai/docs/integrations/opencode | Melious | n.d. | accessed 2026-10-15 | high | vendor-doc
- Melious responses carry `billing_cost`/`environment_impact`, which OpenCode ignores (usage dashboard only) | https://melious.ai/docs/integrations/opencode | Melious | n.d. | accessed 2026-10-15 | high | vendor-doc
- Agents: primary agents + subagents (built-in General, Explore, Scout); per-agent prompt, model, permissions, task permissions | https://opencode.ai/docs/agents/ | Anomaly/OpenCode | n.d. | accessed 2026-10-15 | high | primary-doc
- Bug: `opencode run --format json` usually drops the final `step_finish` event, so scripts reading `tokens`/`cost` lose the last step's usage (9/9 runs on OpenCode Go) | https://github.com/anomalyco/opencode/issues/53207 | GitHub issue | 2026-10-04 | accessed 2026-10-15 | medium (single report, open) | issue
- Bug: ~half of tool calls rejected "expected object, received string at the root" on long sessions with complex string args (v2.0.27, Windows; model not stated) | https://github.com/anomalyco/opencode/issues/54792 | GitHub issue | 2026-10-12 | accessed 2026-10-15 | low (single report, model unspecified) | issue
- Bug: Kimi K3 on OpenCode Go "repeatedly stalls during reasoning and ends with incomplete streams" (OpenCode's own Go service, not Melious) | https://github.com/anomalyco/opencode/issues/55561 | GitHub issue | 2026-10-14 | accessed 2026-10-15 | low (single source; different gateway) | issue
- Bug: built-in subagents ignore configured model in v2.0.27 | https://github.com/anomalyco/opencode/issues/54876 | GitHub issue | 2026-10-12 | accessed 2026-10-15 | low | issue
- Ecosystem: 213,750 stars, MIT, TypeScript, org-owned; repo now `anomalyco/opencode` (sst/opencode redirects); releases v1.19.0 2026-10-11, v1.18.35 2026-10-06, v1.18.34 2026-09-30, v1.18.33 2026-09-28 (~weekly) | https://github.com/anomalyco/opencode/releases | GitHub | 2026-10-11 | accessed 2026-10-15 | high | primary-repo
- Footprint: shipped as standalone binary archives ~43–47 MB (darwin zips); runtime is TypeScript (compiled binary) — no memory/startup figures published | https://github.com/anomalyco/opencode/releases/tag/v1.19.0 | GitHub | 2026-10-11 | accessed 2026-10-15 | medium | primary-repo
- Version conflict: issues cite "v2.0.27" while GitHub latest release is v1.19.0 — v2 channel not visible in GitHub releases | https://github.com/anomalyco/opencode/issues/54792 | GitHub | 2026-10-12 | accessed 2026-10-15 | low | conflict-note

### Codex CLI
- `codex exec` defaults to a read-only sandbox; edits need `--sandbox workspace-write`; `danger-full-access` for containers; `--full-auto` "is no longer supported" (use `--sandbox workspace-write` or `--approve-for-me`); `--ignore-user-config`, `--ignore-rules` for controlled automation | https://developers.openai.com/codex/noninteractive | OpenAI | n.d. | accessed 2026-10-15 | high | primary-doc
- `--json` makes stdout JSONL with events `thread.started`, `turn.started`, `turn.completed` (carries `usage` input/cached/output/reasoning tokens), `turn.failed`, `item.*`, `error`; `-o/--output-last-message <path>` writes final message; `--output-schema` enforces JSON-Schema final output; `codex exec resume --last|<id>` | https://developers.openai.com/codex/noninteractive | OpenAI | n.d. | accessed 2026-10-15 | high | primary-doc
- Required MCP server (`required = true`) failing to init makes `codex exec` exit with error | https://developers.openai.com/codex/noninteractive | OpenAI | n.d. | accessed 2026-10-15 | high | primary-doc
- Custom providers accept only `wire_api = "responses"`; `wire_api = "chat"` is removed and even an unused chat provider entry fails config load ("`wire_api = \"chat\"` is no longer supported") as of 0.151.0 | https://github.com/openai/codex/issues/41816 | GitHub issue | 2026-08-31 | accessed 2026-10-15 | high (corroborated by Melious doc) | issue
- Melious: Codex config is a `[model_providers.melious]` block (`base_url = "https://api.melious.ai/v1"`, `env_key = "MELIOUS_API_KEY"`, `wire_api = "responses"`), must set `model_context_window`; `OPENAI_BASE_URL` is ignored; provider ID `openai` reserved; project `.codex/config.toml` cannot set providers; Melious Responses stream delivers the answer in a single event | https://melious.ai/docs/integrations/codex | Melious | n.d. | accessed 2026-10-15 | high | vendor-doc
- Third-party models often cannot use `apply_patch` as a first-class tool (absent from tool list, printed as text, or freeform/custom tool schema rejected); workaround is indirect via `exec_command` | https://github.com/openai/codex/issues/33405 | GitHub issue | 2026-07-15 | accessed 2026-10-15 | medium | issue
- Related: request for function-backed `exec` "for providers without custom/freeform tool support" | https://github.com/openai/codex/issues/37825 | GitHub issue | 2026-08-10 | accessed 2026-10-15 | medium (2nd source for freeform-tool gap) | issue
- Compaction with third-party Responses providers fails: `item type "compaction" is not supported` on resume/handoff; Kimi K3 on Bedrock "does not support compaction" halts session | https://github.com/openai/codex/issues/45393 ; https://github.com/openai/codex/issues/48085 | GitHub issues | 2026-09-14 ; 2026-09-25 | accessed 2026-10-15 | medium (two sources; Melious not tested) | issue
- MCP tools wrapped in `type:"namespace"` for custom providers — strict-schema backends cannot unwrap | https://github.com/openai/codex/issues/23186 | GitHub issue | 2026-05-17 | accessed 2026-10-15 | low | issue
- DeepSeek thinking mode: missing `reasoning_content` in assistant messages causes 400 | https://github.com/openai/codex/issues/24500 | GitHub issue | 2026-05-25 | accessed 2026-10-15 | low (single source) | issue
- Ecosystem: 129,361 stars, Apache-2.0, Rust, OpenAI-owned; 0.162.1 2026-10-09, 0.163.0-alpha.8–11 2026-10-13/14 (near-daily); 5k+ open issues; PRs collaborator-only | https://github.com/openai/codex/releases | GitHub | 2026-10-14 | accessed 2026-10-15 | high | primary-repo

### Goose
- `goose run` flags: `-t` text, `--instructions <file>`, `--recipe <file> --params`, `--sub-recipe`, `--system <TEXT>`, `--no-session`, `--max-turns` (default 1000), `--max-tool-repetitions`, `-q/--quiet`, `--output-format text|json|stream-json`, `--provider`, `--model`, `--with-builtin developer`, `--with-extension` | https://block.github.io/goose/docs/guides/goose-cli-commands | AAIF/goose | n.d. | accessed 2026-10-15 | high | primary-doc
- Headless mode "processes instructions and exits automatically"; tool permissions "use configured defaults or fail safely"; context limits auto-summarized | https://block.github.io/goose/docs/tutorials/headless-goose | AAIF/goose | n.d. | accessed 2026-10-15 | high | primary-doc
- Permission modes: Autonomous (default), Manual Approval, Smart Approval, Chat Only | https://block.github.io/goose/docs/guides/goose-permissions | AAIF/goose | n.d. | accessed 2026-10-15 | high | primary-doc
- OpenAI-compatible endpoints via `OPENAI_HOST` + `OPENAI_BASE_PATH` (e.g. `v1/chat/completions`), or "custom providers" for multiple OpenAI-compatible endpoints; API keys in `config.yaml` are ignored | https://block.github.io/goose/docs/getting-started/providers | AAIF/goose | n.d. | accessed 2026-10-15 | high | primary-doc
- Open gap: "No declarative provider for OpenAI-compatible gateways that publish their own catalogue"; custom-provider capability resolution requested | https://github.com/aaif-goose/goose/issues/12174 ; https://github.com/aaif-goose/goose/issues/12557 | GitHub issues | 2026-09-17 ; 2026-09-28 | accessed 2026-10-15 | medium | issue
- Kimi K3 / GLM-5.3 capped at 4096 output tokens on databricks_v2 provider (provider-specific) | https://github.com/aaif-goose/goose/issues/12503 | GitHub issue | 2026-09-25 | accessed 2026-10-15 | low | issue
- Goose moved to the Agentic AI Foundation (AAIF); repo now `aaif-goose/goose`; docs moved to goose-docs.ai | https://block.github.io/goose/docs/tutorials/headless-goose (banner) | AAIF/goose | 2026-04-07 (per banner link) | accessed 2026-10-15 | medium | primary-doc
- Ecosystem: 55,303 stars, Apache-2.0, Rust; v1.54.0 2026-10-08, v1.53.0 2026-10-02, v1.52.0 2026-09-23 (~weekly) | https://github.com/aaif-goose/goose/releases | GitHub | 2026-10-08 | accessed 2026-10-15 | high | primary-repo
- Melious integrations page does not list Goose | https://melious.ai/docs/integrations | Melious | n.d. | accessed 2026-10-15 | high | vendor-doc

### Crush
- `crush run [prompt...]` — "Run a single prompt in non-interactive mode and exit"; flags `-q/--quiet` (hide spinner), `-v`, `-m model|provider/model`, `--small-model`, `--reasoning-effort`, `-s/--session`, `-C/--continue`; no JSON output flag in source | https://github.com/charmbracelet/crush/blob/main/internal/cmd/run.go | Charm | main @2026-10-15 | accessed 2026-10-15 | high | source-code
- Permissions: asks by default; `permissions allow <tools>` / `permissions deny <tools>` in crushrc; `--yolo` skips all prompts; server/workspace mode with first-wins `--yolo` per `--cwd` and SSE event streams | https://github.com/charmbracelet/crush#readme | Charm | main @2026-10-15 | accessed 2026-10-15 | high | primary-doc
- Config is a Bash-like `crushrc` (`provider add ... --base-url`, `mcp add`), custom providers for OpenAI- and Anthropic-compatible APIs; MCP stdio/http/sse with OAuth; skills | https://github.com/charmbracelet/crush#readme | Charm | main | accessed 2026-10-15 | high | primary-doc
- Licence: FSL-1.1-MIT (Functional Source License, "Competing Use" excluded; converts to MIT later), Copyright 2025-2026 Charmbracelet, Inc.; CLA required | https://github.com/charmbracelet/crush/blob/main/LICENSE.md | Charm | 2026 | accessed 2026-10-15 | high | primary-repo
- Fork history: "Crush started out as OpenCode and has continued here at Charm with the original author. sst/opencode is a fork of that earlier work" | https://github.com/charmbracelet/crush/discussions/360 | Charm (maintainer) | 2025 | accessed 2026-10-15 | medium | primary-discussion
- 2025 name dispute: both projects claimed "OpenCode"; original creator Kujtim Hoxha went with Charm, which rebranded to Crush | https://biggo.com/news/202507070115_OpenCode_Name_Dispute ; https://biggo.com/news/202507310715_Charm_Crush_AI_Coding_Agent | BigGo News | 2025-07-07 ; 2025-07-31 | accessed 2026-10-15 | medium | secondary-news
- Ecosystem: 28,655 stars, Go, org-owned; v0.98.1 2026-10-09, v0.98.0 2026-10-08, v0.97.1 2026-09-29, nightly 2026-10-15 | https://github.com/charmbracelet/crush/releases | GitHub | 2026-10-09 | accessed 2026-10-15 | high | primary-repo
- Open reliability issues: "Openrouter models stop at random points" (since 2025-08); GLM/Kimi requests limited to provider-add asks | https://github.com/charmbracelet/crush/issues/770 | GitHub issue | 2025-08-14 | accessed 2026-10-15 | low | issue
- Melious integrations page does not list Crush | https://melious.ai/docs/integrations | Melious | n.d. | accessed 2026-10-15 | high | vendor-doc

### Aider
- `--message/-m` "process reply then exit (disables chat mode)", `--message-file`, `--yes`, `--auto-commits` (default on), `--dry-run`; Python scripting API | https://aider.chat/docs/scripting.html | Aider | n.d. | accessed 2026-10-15 | high | primary-doc
- Melious: `OPENAI_API_BASE=https://api.melious.ai/v1` + `--model openai/<id>`; unknown models default to `whole` edit format until `.aider.model.settings.yml` sets `edit_format: diff`; `.aider.model.metadata.json` enables per-message cost reporting | https://melious.ai/docs/integrations/aider | Melious | n.d. | accessed 2026-10-15 | high | vendor-doc
- Ecosystem: 49,565 stars, Apache-2.0, Python; last release v0.86.0 2025-08-09; last push 2026-05-22 — fails 6-month freshness for releases | https://github.com/Aider-AI/aider/releases | GitHub | 2025-08-09 | accessed 2026-10-15 | high | primary-repo

### Melious (cross-cutting)
- Melious lists 7 terminal agents: Claude Code, OpenCode (recommended), Mistral Vibe, Pi, Codex CLI, Hermes Agent, Aider; `melious launch <tool>` wires the key per session (not Hermes/Aider) | https://melious.ai/docs/integrations | Melious | n.d. | accessed 2026-10-15 | high | vendor-doc

## Leads not chased
- Exact `opencode run` exit-code semantics on tool/provider failure (read `packages/cli/src/run/noninteractive.ts`).
- Codex `--approve-for-me` behaviour and Linux sandbox mechanism (Landlock/bubblewrap) — security.md pointed to learn.chatgpt.com/docs/agent-approvals-security, not scraped.
- Goose custom provider JSON schema (`~/.config/goose/custom_providers/*.json`) and whether `goose run` returns non-zero on max-turns.
- Crush `docs/config/README.md` (openai-compat provider type details) and whether `crush run` honours `--yolo` as global flag.
- OpenCode v2.x channel vs GitHub v1.19.0 discrepancy.
- Mistral Vibe, Pi, Hermes Agent (Melious-documented, out of this digest's candidate list).
- Codex `apply_patch_tool_type = "function"` option for third-party models (mentioned in issue context only).

## Looked for but not found
- Published memory/startup benchmarks or system-prompt + tool-schema token overhead for any of the five.
- Documented exit codes for `opencode run`, `goose run`, `crush run`, `aider --message` (Codex only documents error-exit on required MCP failure).
- Any two-source evidence that a specific harness fails with GLM 5.3 / DeepSeek V4 Flash / Kimi K3 via an OpenAI-compatible gateway (only single reports, mostly on other gateways).
- Built-in git worktree isolation flag in any candidate (none surfaced; Crush workspaces are per `--cwd`, Codex sandboxes by filesystem policy).
- JSON/structured output mode for `crush run`.
- Melious docs pages for Goose or Crush.
