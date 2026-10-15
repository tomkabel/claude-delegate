# D5a digest: worker harness, pi vs Hermes Agent vs Claude Code headless (on Melious)

Run date 2026-10-15. Local versions: pi 0.84.4 (`@earendil-works/pi-coding-agent`), Hermes Agent v0.22.1 (2026.9.24, git install), Claude Code 2.1.299. Node v24.21.0, Python 3.14.8.
Format: `- claim | source | publisher | pub_date | accessed | confidence | class`

## Probe results (local probe 2026-10-15, Melious glm-5.3, task "Create hello.txt containing the word hi, then reply DONE")

`/usr/bin/time` is not installed. Wall time and max RSS come from a Python wrapper (`resource.getrusage(RUSAGE_CHILDREN).ru_maxrss`, which is the peak RSS of the largest child), `/tmp/d5probe/run.py`.

| Run | Config | Exit | Wall | Max RSS | hello.txt | Tokens reported |
|---|---|---|---|---|---|---|
| pi `--version` | n/a | 0 | 0.4 s | 126 MB | n/a | n/a |
| hermes `--version` | n/a | 0 | 0.6–1.0 s | 42 MB | n/a | n/a |
| claude `--version` | n/a | 0 | <0.05 s | 38 MB | n/a | n/a |
| pi, default discovery | `PI_CODING_AGENT_DIR=/tmp/d5probe/pi-cfg pi -p --mode json --no-session --provider melious --model glm-5.3 --api-key $KEY` | 0 | 7.0 s | 178 MB | `hi` ✔ | turn1 input 41,057 + cacheRead 704; turn2 cacheRead 41,728; 2 requests ≈ 83.6k total |
| pi, lean | same plus `--no-skills --no-context-files --no-extensions --no-prompt-templates` | 0 | 2.1 s | 161 MB | `hi\n` ✔ | turn1 input **1,560**; turn2 input 55 + cacheRead 1,536; ≈ 3.2k total |
| hermes, default | `hermes chat -q … -Q --oneshot --format stream-json --provider custom --base-url https://api.melious.ai/v1 --api-key $KEY -m glm-5.3 --ignore-user-config --yolo --max-turns 5` | 0 | 59.6 s | 80 MB | `hi\n` ✔ | input 58,657 (cache_read 30,464), output 77 |
| hermes, lean | `--safe-mode -t file` instead of `--ignore-user-config` | 0 | 11.1 s | 63 MB | `hi` ✔ | input 7,042 (cache_read 3,456), output 48 |
| claude, as briefed | `ANTHROPIC_BASE_URL=https://api.melious.ai ANTHROPIC_AUTH_TOKEN=$KEY ANTHROPIC_API_KEY= ANTHROPIC_MODEL=glm-5.3 claude -p … --output-format json --max-turns 5 --permission-mode acceptEdits` | 1 | 6.8 s | 285 MB | missing ✘ | `"result":"Not logged in · Please run /login"`, `api_error_status 401`, no API call made |
| claude, `--bare` + `ANTHROPIC_API_KEY=$KEY` | | 1 | 0.6 s | 228 MB | missing ✘ | 401 "Invalid API key · Fix external API key" |
| claude, isolated config | as briefed plus `CLAUDE_CONFIG_DIR=/tmp/d5probe/cc-cfg`, all 4 `ANTHROPIC_*_MODEL` slots set to glm-5.3, `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` | 0 | 6.1 s | 220 MB | `hi` ✔ | num_turns 2, input 0, output 68, cache_read 10,496; `total_cost_usd 0.006948` (`costBasis: "unknown"`) |
| pi, bad key, text mode | `--api-key bogus` | 1 | 0.8 s | 179 MB | n/a | prints 401 to stderr |
| pi, bad key, **`--mode json`** | first run, where the literal string `MELIOUS_API_KEY` was sent as the key | **0** | 0.7 s | 179 MB | missing | 401 only inside `stopReason:"error"` events |
| hermes, bad key | `--api-key bogus`, stream-json | 1 | 6.1 s | 63 MB | n/a | result event carries `"error": "HTTP 401: …"` |

Install footprint (local probe): pi package dir plus deps = 24 MB (Node bundle). Hermes install dir = 3.5 GB including `.git` and the `venv` (819 MB) and `.venv` (213 MB). Claude Code `/opt/claude-code` = 254 MB, a native ELF binary behind a shell shim.

## pi (earendil-works/pi, formerly badlogic/pi-mono)

### a) Footprint
- pi runs on Node. The npm package is `@earendil-works/pi-coding-agent` (MIT) and the bin is `dist/bundle/cli.js`. Package plus deps measured 24 MB. | local probe 2026-10-15 | — | — | accessed 2026-10-15 | high | version/compat
- Cold `--version` takes 0.4 s at 126 MB RSS. The lean live task took 2.1 s at 161 MB. | local probe 2026-10-15 | — | — | accessed 2026-10-15 | high | perf
- With discovery stripped (`--no-skills --no-context-files --no-extensions --no-prompt-templates`), the first request to glm-5.3 was 1,560 input tokens. That covers the system prompt, 7 tool schemas and the user message. Default discovery loaded the user's global skills and context and pushed the first request to 41,057 tokens. **The "tiny prompt" only holds when the worker is launched with the `--no-*` flags.** | local probe 2026-10-15 | — | — | accessed 2026-10-15 | high | perf
- The author documents the minimal system prompt as "You are an expert coding assistant…" plus a short tool list, with the minimal toolset read/bash/edit/write. The current bundle's prompt begins "You are an expert coding assistant operating inside pi, a coding agent harness…". | https://mariozechner.at/posts/2025-11-30-pi-coding-agent/ ; local dist chunk | Mario Zechner | 2025-11-30 | accessed 2026-10-15 | high | pattern

### b) Headless mode
- `-p/--print` runs non-interactive. `--mode text|json|rpc` selects the output: json is JSONL events (session header, agent_start, turn_*, message_*, tool_execution_*, agent_end), and rpc is a separate mode (docs/rpc.md). Sessions are controlled with `--no-session`, `--session <path|id>`, `--session-id`, `--continue` and `--session-dir`. | local `pi --help`, docs/json.md | earendil-works | 0.84.4 | accessed 2026-10-15 | high | version/compat
- **Exit-code caveat:** with `--mode json`, a 401 provider error exited 0 and was visible only as `stopReason:"error"` plus `errorMessage` inside the events. In text mode the same failure exited 1. A wrapper must parse the `stopReason` of the last `message_end`. | local probe 2026-10-15 | — | — | accessed 2026-10-15 | high (single observation) | pattern

### c) Melious / custom provider
- Custom providers are declared in `models.json` (`baseUrl`, `api: "openai-completions"`, `apiKey`, `compat`, per-model `contextWindow`/`maxTokens`/`cost`). `PI_CODING_AGENT_DIR` points pi at a throwaway config dir, so `~/.pi` stays untouched. | local docs/models.md, environment-variables.md | earendil-works | 0.84.4 | accessed 2026-10-15 | high | version/compat
- Melious lists pi as an official integration (`melious launch pi`). It documents `compat.supportsDeveloperRole: false` because Melious rejects the `developer` role, and `"apiKey": "$MELIOUS_API_KEY"` because the `$` prefix is required and a bare name is sent literally. The probe reproduced that pitfall. The Melious CLI isolates config through `PI_CODING_AGENT_DIR`. | https://melious.ai/docs/integrations/pi | Melious | undated (live) | accessed 2026-10-15 | high | version/compat
- Pi's cost tracking reads the per-model `cost` from models.json, which defaults to zeros. Usage came back with `cost.total: 0` on Melious. | local probe 2026-10-15 + docs/models.md | — | — | accessed 2026-10-15 | high | pattern

### d) Tool-calling robustness
- pi-ai keeps per-provider quirk handling for the OpenAI Completions API (developer role, `max_tokens` naming, `reasoning_content` vs `reasoning`) and validates tool args with TypeBox/AJV. The author's stated motive was that harnesses built on the Vercel AI SDK handle self-hosted-model tool calling poorly. | https://mariozechner.at/posts/2025-11-30-pi-coding-agent/ | Mario Zechner | 2025-11-30 | accessed 2026-10-15 | medium | pattern
- Open issue #10299 (2026-10-01): "openai-completions: empty tool call from OpenRouter/GLM permanently wedges the session". Also open: #10741, `developer`-role HTTP 400 on Groq Qwen. Open: #6167 and #10262 on reasoning_content replay for hand-declared models. | https://github.com/earendil-works/pi/issues/10299 | GitHub | 2026-10-01 | accessed 2026-10-15 | medium | version/compat
- Edit tool format is find/replace, from `pi --help`: "edit - Edit files with find/replace". Tools are JSON function calls, not XML. | local `pi --help` | — | — | accessed 2026-10-15 | high | pattern

### e) Status/cost
- Per-message `usage` covers input, output, cacheRead, cacheWrite, reasoning, totalTokens and cost. The author calls token/cache tracking "best-effort". Open issue #9980 reports cost for open models on OpenRouter "off by 2-3x". | local probe; blog; https://github.com/earendil-works/pi/issues/9980 | — | 2026-09-23 | accessed 2026-10-15 | medium | pattern

### f) Isolation / permissions
- pi has "No Built-in Sandbox". Tools run with the process's permissions, and the docs say to use a container, VM or micro-VM (Gondolin) for unattended work. "YOLO by default" is a stated design choice. pi has no worktree flag. Project trust gates only the loading of `.pi/` resources, and non-interactive modes skip the trust prompt. | local docs/security.md; blog TOC "YOLO by default" | earendil-works / Mario Zechner | 0.84.4 / 2025-11-30 | accessed 2026-10-15 | high | pattern

### g) Ecosystem
- 115,362 stars, 14,695 forks, 348 open issues, MIT license, created 2025-08-09, last push 2026-10-15. About 300 contributors (anon included). Top committers are badlogic (3,909) and mitsuhiko (890). The org is earendil-works. | gh api repos/earendil-works/pi | GitHub | 2026-10-15 | accessed 2026-10-15 | high | ecosystem
- Releases: v1.2.0 (2026-10-12), v1.1.0 (10-07), v1.0.0 (10-01), v0.99.0 (09-29), v0.87.0 (09-21), so several per week. **The local 0.84.4 is behind 1.x**, and the results above may not reflect v1.2.0 behaviour. | https://github.com/earendil-works/pi/releases | GitHub | 2026-10-12 | accessed 2026-10-15 | high | ecosystem

### h) Extensibility
- `--system-prompt` and `--append-system-prompt` set the prompt. Tool scope comes from `--tools` (allowlist) and `--exclude-tools`, `--no-tools`, `--no-builtin-tools`. Extensions load with `-e` (TypeScript), skills with `--skill`, plus prompt templates and an SDK/`rpc-entry` export. The blog lists "No MCP", "No sub-agents" and "No plan mode" in core; extensions can add them. | local `pi --help`; blog TOC | — | — | accessed 2026-10-15 | high | pattern

## Hermes Agent (NousResearch/hermes-agent)

### a) Footprint
- Hermes runs on Python with a git install. The install dir is 3.5 GB including venvs (819 MB + 213 MB). Cold `--version` takes 0.6–1.0 s at 42 MB. Live runs peaked at 63–80 MB. | local probe 2026-10-15 | — | — | accessed 2026-10-15 | high | perf
- `hermes prompt-size` on this machine reports a system prompt of 94,061 B, of which the skills index is 75,969 B, plus 24 tools whose schemas total 42,962 B. The lean run (`--safe-mode -t file`) still used 7,042 input tokens across 2 calls, about 4.5x pi-lean. The default run used 58,657 tokens and took 59.6 s. | local probe 2026-10-15 | — | — | accessed 2026-10-15 | high | perf

### b) Headless mode
- Two entry points cover one-shot use: `hermes chat -q … --oneshot -Q --format stream-json`, and the top-level `-z/--oneshot PROMPT`. Session control is `--resume`, `--continue`, `--in DIR` and `--pass-session-id`. Run limits are `--max-turns` (default 500) and `--run-budget SECONDS`. The stream-json `result` event carries `exit_code`, `tokens` and `duration_ms`. A bad key gave exit 1 with an `error` field. | local `hermes --help`, probe | NousResearch | v0.22.1 | accessed 2026-10-15 | high | version/compat
- `--base-url` exists only on the `chat` subcommand. Combining `-z … --base-url` errored with "'https://api.melious.ai/v1' is not a hermes command" (exit 2). | local probe 2026-10-15 | — | — | accessed 2026-10-15 | high | pattern

### c) Melious
- The flag path `--provider custom --base-url https://api.melious.ai/v1 --api-key $KEY` works without touching config. `--api-key` is "not persisted". Melious documents Hermes as a "drop-in provider profile" (`--provider melious`, key in `~/.hermes/.env`), wired by hand rather than through `melious launch`. It suggests a cheap auxiliary model for compression and summaries. | local probe; https://melious.ai/docs/integrations/hermes-agent | Melious | undated (live) | accessed 2026-10-15 | high | version/compat

### d) Tool-calling robustness
- There is a long history of DeepSeek/Kimi `reasoning_content` replay HTTP 400s (#15717, #16135, #16137, #16388, #16748, all closed April 2026). #52740 "DeepSeek tool-call JSON serialization: 4 failure patterns (276 occurrences)" is closed. Open: #89241 "GLM-5 reasoning models killed by 90s non-stream stale detector" and #133595 (glm-5.3-flash rejects reasoning_effort=medium on the z.ai endpoint). | https://github.com/NousResearch/hermes-agent/issues/89241 et al. | GitHub | 2026-04 to 2026-10 | accessed 2026-10-15 | medium | version/compat
- The `write_file` tool returns structured JSON (`bytes_written`, `verified`, lint status). | local probe stream-json | — | — | accessed 2026-10-15 | high | pattern

### e) Status/cost
- `--usage-file PATH` (with `-z` only) writes a JSON report (estimated cost, tokens, model, api_calls) "even when the run fails". The stream-json result also includes tokens. | local `hermes --help` | — | v0.22.1 | accessed 2026-10-15 | high | pattern

### f) Isolation / permissions
- `--worktree/-w` runs "in an isolated git worktree (for parallel agents on the same repo)". `--checkpoints` gives rollback before destructive operations. Dangerous-command approvals are on by default and `--yolo` bypasses them. `--safe-mode`, `--ignore-user-config` and `--ignore-rules` isolate the run from user customisation, though `.env` credentials still load. | local `hermes chat --help`; hermes-agent.nousresearch.com/docs/reference/cli-commands | NousResearch | v0.22.1 | accessed 2026-10-15 | high | pattern

### g) Ecosystem
- 253,977 stars, 55,125 forks, `open_issues` 49,156 (issues plus PRs), MIT license, created 2025-07-22. About 4,509 contributors (anon included). Releases: v0.22.2 (2026-10-15), v0.22.1 (10-14), v0.22.0 (10-14), v0.21.7 (10-12), with versioning switched from calendar (v2026.9.24) to semver in October. Backed by Nous Research. | gh api repos/NousResearch/hermes-agent | GitHub | 2026-10-15 | accessed 2026-10-15 | high | ecosystem

### h) Extensibility
- Hermes has `-t/--toolsets` (per-toolset allowlist), `-s/--skills`, plugins, MCP (client and server), a delegation toolset (subagents), memory, cron, a messaging gateway and an ACP server. The breadth is the cause of the prompt weight. | local `hermes --help`, prompt-size | — | v0.22.1 | accessed 2026-10-15 | high | pattern

## Claude Code headless (`claude -p`) on Melious

### a) Footprint
- Claude Code is a native ELF binary of 254 MB. Cold `--version` takes under 0.05 s at 38 MB, and live runs peaked at 220–285 MB. The successful 2-turn run reported 10,496 cache-read input tokens with an isolated, empty config. Melious reported input_tokens 0, so the split is unreliable. | local probe 2026-10-15 | — | — | accessed 2026-10-15 | medium | perf
- Melious says "Claude Code burns a lot more tokens than most agents for the same task". | https://melious.ai/docs/integrations/claude-code | Melious | undated | accessed 2026-10-15 | medium | perf

### b) Headless mode
- `-p` with `--output-format text|json|stream-json`, `--json-schema` (structured output), `--max-turns`, `--max-budget-usd` (print only), `--permission-mode`, `--permission-prompts none`, `--bare`, `--agents` and `--bg`. The JSON result has `is_error`, `terminal_reason`, `api_error_status`, `num_turns`, `total_cost_usd`, `modelUsage` and `permission_denials`. Exit 1 on API error, 0 on success. | local `claude --help`, probe | Anthropic | 2.1.299 | accessed 2026-10-15 | high | version/compat

### c) Melious
- The env-only recipe in the brief **failed on this machine**: 401 "Not logged in", with no API call made. It only worked after adding `CLAUDE_CONFIG_DIR=<throwaway>`. The user's existing `~/.claude` login state overrode the env auth. Melious says to set `ANTHROPIC_API_KEY=""`, run `/logout` if previously logged in, and pin all of `ANTHROPIC_MODEL`, `ANTHROPIC_SMALL_FAST_MODEL` and `ANTHROPIC_DEFAULT_{OPUS,SONNET,HAIKU}_MODEL`. The base URL has no `/v1`. | local probe; https://melious.ai/docs/integrations/claude-code | Melious | undated | accessed 2026-10-15 | high | version/compat
- Every run printed `[claude-code:unrecognized_model] {"model":"glm-5.3"}` to stderr. It was harmless here. | local probe | — | — | accessed 2026-10-15 | high | version/compat

### d) Tool-calling robustness
- Open issues on third-party Anthropic-compatible endpoints: #93029 and #92969 (built-in Artifact tool schema uses `\p{…}` regex escapes, giving 400 on z.ai GLM and strict validators, since 2.1.265–2.1.266); #95871 (Agent tool missing on a third-party base URL); #94487 (custom model starts with a 200K window). Each CC release can change the tool schemas sent to the open model. | https://github.com/anthropics/claude-code/issues/93029 et al. | GitHub | 2026-09 to 2026-10 | accessed 2026-10-15 | medium | version/compat

### e) Status/cost
- `total_cost_usd` is computed client-side with `costBasis: "unknown"` for glm-5.3 ($0.006948 here), so it is not Melious's actual price. Melious logs `billing_cost` server-side, and per the Melious doc the Anthropic SDK strips the extra response fields. | local probe; Melious CC page | — | — | accessed 2026-10-15 | medium | pattern

### f) Isolation / permissions
- Permission modes are acceptEdits, auto, bypassPermissions, manual, dontAsk and plan. Tool rules come from `--allowedTools` and `--disallowedTools`. `--add-dir` scoping applies, and CC is not yolo by default. A worktree flag was not checked in help. | local `claude --help` | Anthropic | 2.1.299 | accessed 2026-10-15 | high | pattern

### g) Ecosystem
- anthropics/claude-code has 150,999 stars. Releases v2.1.300 (2026-10-14), v2.1.299 (10-14) and v2.1.296 (10-09) show near-daily cadence. The product is closed-source, from Anthropic. | gh api repos/anthropics/claude-code | GitHub | 2026-10-14 | accessed 2026-10-15 | high | ecosystem

### h) Extensibility
- Claude Code supports `--system-prompt[-file]`, `--append-system-prompt`, `--agents` (subagents), plugins, skills, MCP and hooks. `--bare` skips hooks and plugins. | local `claude --help` | — | 2.1.299 | accessed 2026-10-15 | high | pattern

## Leads not chased
- `docs/rpc.md` in the local pi package: the RPC protocol and its exit and abort semantics for long-lived worker control.
- Pi v1.x changelog (1.0.0 to 1.2.0): whether the json-mode exit 0 on provider error and #10299 (GLM empty tool call) are fixed.
- `hermes -z --usage-file` combined with a custom provider: whether `--provider custom` with a base URL can be expressed at top level, perhaps via a profile in a throwaway `HERMES_HOME`.
- A Claude Code worktree flag (`-w`/`--worktree`) and `--permission-prompts none` behaviour for unattended workers.
- Pi's Gondolin micro-VM integration (docs/containerization.md).
- The Melious `/v1/models?include_meta=true` capability flags for the 4 target models.

## Looked for but not found
- No `/usr/bin/time` on the host, so the probe wrapper used Python getrusage.
- Pi GitHub issues mentioning DeepSeek tool-call failures: none surfaced. The search returned only catalog and cost issues.
- No dedicated Claude Code issue on GLM via Melious specifically. Only z.ai/generic third-party endpoint issues were found.
- No official token count for Claude Code's system prompt plus tools on a third-party endpoint. The Melious-reported usage split (input 0) is not trustworthy.
