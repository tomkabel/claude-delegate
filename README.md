# claude-delegate

**One delegation interface for Claude Code, Codex, Hermes, and Kimi Code.**

[![CI](https://github.com/tomkabel/claude-delegate/actions/workflows/ci.yml/badge.svg)](https://github.com/tomkabel/claude-delegate/actions/workflows/ci.yml)
[![License MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Platform Linux](https://img.shields.io/badge/platform-Linux-informational)
![Shell Bash](https://img.shields.io/badge/shell-Bash-4EAA25?logo=gnubash&logoColor=white)

Delegate a bounded coding, review, or research task to another locally installed agent CLI.
Choose its model and reasoning effort, capture its final answer, and retain the full transcript
for inspection. The same interface works from your terminal, scripts, or an agent skill.

## Features

- Four target aliases backed by one Bash implementation.
- Prompts through arguments or stdin, with an explicit working directory.
- Model selection, reasoning effort, session follow-ups, and wall-clock timeouts.
- Read-only mode, recursion guards, and a shared exit-status contract.
- Final answers on stdout, run metadata on stderr, and transcript logs on disk.
- Deterministic offline tests plus opt-in live Codex verification.

## Requirements

Use Linux with Bash, Git, `jq`, GNU `timeout`, and `sha256sum`. Tests require Python 3.
Install and authenticate each agent CLI you intend to call. Model access and billing come
from those CLIs and their configured providers.

| Target | Required command | Notes |
| --- | --- | --- |
| Claude Code | `claude` | Uses your Claude configuration and permissions |
| OpenAI Codex | `codex` | Live integration tested with `codex-cli 0.177.3` |
| Hermes | `hermes` | Requires a compatible chat CLI and gateway configuration |
| Kimi Code | `kimi` | Uses Kimi configuration and model access |

Kimi's `-R` mode requires an existing read-only agent definition at
`$KIMI_CODE_HOME/delegate-agents/readonly.md`, defaulting to
`~/.kimi-code/delegate-agents/readonly.md`. Its contents must match the tools available
in your installed Kimi version. Hermes gateway ancestry detection uses Linux `/proc`.

## Quick start

```sh
git clone https://github.com/tomkabel/claude-delegate.git
cd claude-delegate
export PATH="$PWD/bin:$PATH"

codex-delegate -R -C /absolute/path/to/repo \
  "Review the parser for correctness. Report findings with file locations."
```

### As a Claude Code plugin

In a Claude Code session, run these one at a time:

```text
/plugin marketplace add tomkabel/agent-tools
/plugin install agent-delegate@agent-tools
```

The plugin loads `SKILL.md` as the `agent-delegate` skill and puts `bin/` on the Bash tool's `PATH`, so `claude-delegate`, `codex-delegate`, `hermes-delegate` and `kimi-delegate` run as bare commands inside Claude Code. It does not put them on your interactive shell's `PATH`. The plugin is named `agent-delegate` because Claude Code reserves the `claude-` prefix for Anthropic's own plugins.

Add the clone's absolute `bin` path to your shell profile for persistent access. Keep the
clone available because the aliases resolve to its wrapper. Read [SKILL.md](SKILL.md)
for agent-facing instructions and the tested Codex command mapping.

## Usage

```sh
agent-delegate TARGET [options] [PROMPT]
```

The aliases `claude-delegate`, `codex-delegate`, `hermes-delegate`, and `kimi-delegate`
select their respective target.

| Option | Purpose |
| --- | --- |
| `-m MODEL` | Select a model supported by the target |
| `-P PROVIDER` | Select a Hermes provider |
| `-e EFFORT` | `low`, `medium`, `high`, `xhigh`, or `max`, mapped per target |
| `-C DIR` | Set the working directory, defaulting to the current directory |
| `-R` | Request read-only operation and check the Git fingerprint |
| `-s SESSION` | Continue a session reported in earlier run metadata |
| `-t SECONDS` | Set the timeout, defaulting to 1800 seconds |
| `-j` | Print the raw transcript |
| `-h` | Show help |

```sh
# Give a writable delegate a narrow task in a scratch workspace.
printf '%s' 'Create hello.txt containing exactly hello followed by one newline. Reply DONE.' |
  codex-delegate -C /absolute/path/to/scratch

# Choose a model and effort level.
claude-delegate -m sonnet -e high -R -C /absolute/path/to/repo \
  "Find the callers of parse_config and explain their error handling."

# Resume using the session value from stderr.
codex-delegate -R -s SESSION_ID -C /absolute/path/to/repo \
  "Explain the first finding in more detail."
```

Supply a self-contained prompt with the goal, constraints, relevant paths, and verification
command. Inspect the resulting files and run the relevant checks before accepting changes.

## Output and exit codes

Stdout carries the final answer. Stderr includes a metadata record with the target,
exit status, effort, read-only setting, session ID, and transcript path. Diagnostic lines
can follow that record on failures.

Logs live under `${XDG_STATE_HOME:-$HOME/.local/state}/agent-delegate`. Logs can contain
prompts, code, tool results, and provider diagnostics. Manage them as private local data.

| Status | Meaning |
| --- | --- |
| `0` | Completed with a nonempty answer |
| `1` | Codex stream failure, malformed/incomplete output, or empty answer |
| `2` | Invalid wrapper arguments or a propagated CLI usage error |
| `64` | Delegation loop or depth limit refused |
| `65` | Read-only Git fingerprint changed |
| `124` | Timeout |
| Other | Propagated target CLI or process failure |

The default depth limit is one. `AGENT_DELEGATE_DEPTH`, `AGENT_DELEGATE_CHAIN`, and
`AGENT_DELEGATE_MAX_DEPTH` control recursion. Their defaults prevent a delegate from
starting another delegation through this wrapper.

## Permissions and limitations

Writable delegation enables unattended file edits and shell execution. Codex uses
`danger-full-access`, Claude uses bypass permissions, and Hermes uses `--yolo`.
Run writable tasks in an environment whose access you intend to grant.

Read-only enforcement varies by target. Claude removes edit and shell tools. Kimi uses
a local read-only agent definition. Hermes removes terminal access but can still write
through file tools. Codex selects its read-only sandbox. The wrapper also compares a
Git diff/status fingerprint. That fingerprint has limited coverage of already-untracked
file contents and has no coverage outside Git. Platform sandbox support and inherited
CLI/MCP configuration affect the permissions available during a run.

A successful agent response requires independent verification of the requested outcome.
Only Codex has live integration tests in this repository. The remaining targets have
deterministic compatibility checks. CLI versions and provider model names evolve.

## Development

```sh
bash -n bin/agent-delegate
python3 -m unittest discover -s tests -v

# Requires authenticated Codex and makes model requests.
V_LIVE=1 python3 -m unittest discover -s tests -v
```

The offline suite uses temporary fake CLIs and requires no provider credentials. Live
checks verify an exact token, exact file bytes, session resume, and an invalid-model
failure. The [integration record](tests/codex-integration.md) documents the original
baseline, fixed verifier, research sources, and observed limitations.

```text
.
├── bin/
│   ├── agent-delegate
│   └── {claude,codex,hermes,kimi}-delegate → agent-delegate
├── tests/
│   ├── test_agent_delegate.py
│   └── codex-integration.md
├── .github/workflows/ci.yml
├── AGENTS.md
├── LICENSE
├── README.md
└── SKILL.md
```

Open an issue with the target CLI version, a minimal reproduction, and sanitized diagnostics.
Pull requests should include focused checks and documentation for changed behavior.

## License

MIT. See [LICENSE](LICENSE).
