# Stack

Harness flag recipes, measured footprints, and Melious API details: see the adopted research companion (D4, D5).

## Harnesses

| Adapter | Use | Launch | Status source | Notes |
|---|---|---|---|---|
| pi ==1.3.0 | Read-heavy fan-out (M1) | `-p --mode json --no-session --no-skills --no-context-files --no-extensions --no-prompt-templates --no-mcp --provider melious --model <id>`; throwaway `PI_CODING_AGENT_DIR` with Melious `models.json` (`apiKey: "$MELIOUS_API_KEY"`), `supportsDeveloperRole: false`, per-model cost set | last `message_end` `stopReason` | No sandbox, YOLO; wrapper owns worktree, turn and time limits |
| Hermes ==0.22.2 | Implementation (M2) | `-z --usage-file -t file,terminal --ignore-rules --provider custom:<melious> -m <id>`; throwaway `HERMES_HOME` holding a Melious custom provider and `agent.max_turns` in `config.yaml` (`-z` rejects `--max-turns`). `HERMES_API_CALL_STALE_TIMEOUT=600`. Never `--safe-mode` (drops user config, provider and key are lost), `--worktree` or `--checkpoints`; never omit `--provider` (falls to OpenRouter) | exit code 0 done / 1 no answer / 2 failed, partial or out of budget | `-z` does not take `--base-url`; needs a profile |

## Model roles (TOML defaults)

| Role | First model | Notes |
|---|---|---|
| implement | GLM 5.3 | |
| bulk | DeepSeek V4 Flash | `reasoning_effort: low` (otherwise reasoning eats the output budget) |
| long-horizon | Kimi K3 | |

Each role holds an ordered list; fallback triggers on `model_not_found` or `INFERENCE_3103`.

## Transport

`delegate` CLI on PATH, invoked only through Claude Code background Bash (`run_in_background`); completion notifies Claude.

## Sandbox

`/usr/bin/bwrap` 0.13.1 by absolute path (host PATH has a shim). Binds and env: ARCHITECTURE-SPINE AD-3, AD-15.

## Measured (2026-10-16)

Hermes rows were measured on 0.22.1, which upstream says was built from the wrong commit; re-measure on 0.22.2 before writing M2 fixtures.

- Melious: `x-ratelimit-limit: 240` = requests per 60 s window per key; 8 concurrent calls all succeeded.
- pi 1.3.0 + GLM 5.3, 10-step task: 4/4 clean, 8–11 turns, 0 empty tool calls (#10299 not reproduced), 15–17 s, ≈€0.01 each.
- Hermes stale detector: 90 s default for glm-5.3 and kimi-k3; DeepSeek Flash floor 600 s. Override with `HERMES_API_CALL_STALE_TIMEOUT` or per-provider `stale_timeout_seconds`.
- Hermes + GLM 5.3, long task (one ~1,300–1,500-line file plus test loop): 2/2 exit 0, self-tests pass, 990–1,097 s, no stale kill at 90 s or 600 s (#89241 not reproduced). `--usage-file` reported cost 0.0, status `unknown`.
