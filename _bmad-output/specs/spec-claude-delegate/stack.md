# Stack

Harness flag recipes, measured footprints, and Melious API details: see the adopted research companion (D4, D5).

## Harnesses

| Adapter | Use | Launch | Status source | Notes |
|---|---|---|---|---|
| pi (upgrade to ≥1.2.0) | Read-heavy fan-out (M1) | `-p --mode json --no-session --no-skills --no-context-files --no-extensions --no-prompt-templates`; throwaway `PI_CODING_AGENT_DIR` with Melious `models.json`, `supportsDeveloperRole: false`, per-model cost set | last `message_end` `stopReason` | No sandbox, YOLO; wrapper owns worktree, turn and time limits |
| Hermes 0.22.1 | Implementation (M2) | `-w` worktree, `--usage-file` | exit code 0 done / 1 no answer / 2 failed, partial or out of budget | `-z` does not take `--base-url`; needs a profile |

## Model roles (TOML defaults)

| Role | First model | Notes |
|---|---|---|
| implement | GLM 5.3 | |
| bulk | DeepSeek V4 Flash | `reasoning_effort: low` (otherwise reasoning eats the output budget) |
| long-horizon | Kimi K3 | |

Each role holds an ordered list; fallback triggers on `model_not_found` or `INFERENCE_3103`.

## Transport

`delegate` CLI on PATH, invoked only through Claude Code background Bash (`run_in_background`); completion notifies Claude.
