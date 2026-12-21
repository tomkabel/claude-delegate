---
name: agent-delegate
description: Hand a bounded coding, review or research task to another agent harness — Claude Code, Hermes, Kimi Code or Codex CLI — as a headless subagent, choosing its model and reasoning effort. Use when asked to "ask/delegate to Claude|Hermes|Kimi|Codex", for a second opinion from another model family, or for a parallel implementer on a separate quota.
---

# agent-delegate

One wrapper, one contract, four targets:

```sh
claude-delegate [-m MODEL] [-e EFFORT] [-C /abs/dir] [-R] [-s SESSION] [-t SECONDS] "PROMPT"
hermes-delegate [-m MODEL] [-P PROVIDER] [-e EFFORT] [-C /abs/dir] [-R] ... "PROMPT"
kimi-delegate   [-m MODEL] [-e EFFORT] [-C /abs/dir] [-R] ... "PROMPT"
codex-delegate  [-m MODEL] [-e EFFORT] [-C /abs/dir] [-R|-W] ... "PROMPT"
echo "$LONG_PROMPT" | kimi-delegate -m k3.1-pro -e max -C /abs/repo
```


| Target | Strength | Models (`-m`) | Typical run |
| --- | --- | --- | --- |
| claude | strongest coder/reviewer; your repo's CLAUDE.md + hooks | `opus`, `sonnet`, `haiku` | 20 s–10 min |
| kimi | 1M context, separate quota, different model family | `k3.1-pro` (default), `k3.1-pro-highspeed`, `k3`, `k3-256k`, `k2.8`, `k2.7-hs` | 15 s–10 min |
| codex | noninteractive coding and review with JSONL logs and explicit-session resume | Codex config default, or `-m <model-id>` | depends on model and configured MCP startup |
| hermes | persistent memory, messaging gateway, cron, its own MCP set | config default, or `-m <id> -P <provider>` | ~8 s to first output on a running gateway, ~50–60 s if it must start first; parallel calls OK |

- `-e` takes `low|medium|high|xhigh|max` and is mapped per CLI. Claude uses `--effort`, Hermes uses
  `--reasoning`, Kimi uses `KIMI_MODEL_THINKING_EFFORT` (medium→high, xhigh→max), and
  Codex uses `model_reasoning_effort` (max→xhigh). Model support for effort levels varies.
- `-R` is read-only. Claude and Kimi lose their write and shell tools. Hermes loses its terminal
  but can still write files. For all four targets the wrapper fingerprints the git tree before
  and after, and any change fails the run with `rc=65`.
- Codex-only `-W` selects Codex's `workspace-write` sandbox. It cannot be combined with `-R`.
  Use it when the delegate must edit inside `-C` without requesting full filesystem access.
- Without `-R` the delegate edits files and runs commands in `-C` with no approval prompts. Use a
  clean tree or a scratch worktree.
- `-s` resumes the session id from the meta line for a follow-up turn. `-j` prints the raw
  transcript.

## Contract

- stdout carries the final answer. The last stderr line is
  `[agent-delegate] target= rc= effort= ro= session= … log=`.
- Exit codes: 0 ok, 64 refused (loop guard), 65 read-only violation, 124 timeout, other = the CLI
  failed (stderr tail shown).
- The delegate has none of your context. Write a self-contained prompt with absolute paths, the
  goal, the constraints and the check it must run.
- The answer is a claim. Verify it with `git diff`, the tests and the files before you report it.
  Delegates must not commit or push.
- Long jobs: run in the background (Claude: Bash `run_in_background`; Hermes:
  `terminal(background=true, notify_on_complete=true)`; Kimi: Bash background task) and keep
  working.
- Loop guard: `AGENT_DELEGATE_DEPTH` must stay below `AGENT_DELEGATE_MAX_DEPTH` (default 1, so
  delegates cannot delegate further), and a harness already in `AGENT_DELEGATE_CHAIN` is never
  called again.

## Codex CLI

The canonical source is this repository's root `SKILL.md`, with implementation in
`bin/agent-delegate` and the `bin/codex-delegate` symlink. Put this repository's `bin`
on `PATH` to use the integration. Installed copies elsewhere need to receive these files.

Prerequisites are Bash, `jq`, GNU `timeout`, Git, `sha256sum`, an installed `codex`,
and working Codex authentication and model access. Check `codex --version` and
`codex login status`. Tested with `codex-cli 0.177.3` on Linux.

```sh
export PATH="/absolute/path/to/claude-delegate/bin:$PATH"
agent-delegate codex -R -C /absolute/repo "Review the parser and report defects."
printf '%s' 'Create result.txt containing exactly OK followed by one newline. Reply DONE.' |
  codex-delegate -C /absolute/scratch
codex-delegate -R -s SESSION_ID -C /absolute/repo "Explain your previous finding."
codex-delegate -m MODEL_ID -e high -t 120 -C /absolute/scratch "Reply exactly OK."
```

The wrapper sends the prompt on stdin to `codex exec ... -`. Its tested command shape is

```sh
printf '%s' "$PROMPT" |
  codex exec -c 'approval_policy="never"' --json --skip-git-repo-check \
    -C "$WORKSPACE" --sandbox danger-full-access -
# Read-only invocation, also suitable before `resume SESSION_ID -`
printf '%s' "$PROMPT" |
  codex exec -c 'approval_policy="never"' --json --skip-git-repo-check \
    -C "$WORKSPACE" --sandbox read-only -
# Workspace-confined writable invocation
printf '%s' "$PROMPT" |
  codex exec -c 'approval_policy="never"' --json --skip-git-repo-check \
    -C "$WORKSPACE" --sandbox workspace-write -
```

Writable delegation uses `danger-full-access`, consistent with the other writable targets.
It permits execution beyond the selected directory. `-C` selects the working root.
`--skip-git-repo-check` supports temporary non-Git workspaces. For resume, directory and
sandbox flags precede `resume SESSION_ID`, overriding saved session settings.

JSONL is retained in the wrapper's state log. The final `agent_message` supplies stdout,
`thread.started.thread_id` supplies the resumable session, and `turn.completed` is required
for success. The wrapper propagates CLI failure and timeout statuses. Failed turns,
fatal stream errors, malformed/incomplete streams and empty answers produce failure.
`-j` exposes the raw events. A child command's failure can be recovered by the agent,
so verify requested files and checks independently.

A direct `codex exec --json -o ANSWER_FILE -` probe also verified final-message file output.
The wrapper collects its answer from JSONL. The exact-token, exact-file, resume and
invalid-model checks run through its normal entry points using verifier V

```sh
V_LIVE=1 python3 -m unittest discover -s tests -v
bash -n bin/agent-delegate
```

On Linux, a `bwrap` PATH shim that strips `--argv0` can cause nested Codex commands to
fail with `unexpected argument '--sandbox-policy-cwd'`. For read-only and workspace-write Codex runs the
wrapper probes that behavior and, if `/usr/bin/bwrap` passes the same probe, prepends a
private temporary directory containing a symlink to it. The directory is removed after
the run; no credentials are copied and the sandbox policy is unchanged. Other launcher
failures remain visible in tool results: Codex can complete a turn while a child command
failed, and the wrapper cannot reliably infer that failure from model-generated text.
The real nested-command regression is `V_NESTED_LIVE=1 python3 -m unittest discover -s
tests -p test_codex_nested_exec_live.py -v`. The workaround requires a functioning system
bubblewrap and only handles the detected `--argv0` stripping behavior. The live nested
workspace-write boundary still needs verification on each supported Codex/provider setup;
do not treat this mode as qualified for unattended builders until an inside-write/outside-
sentinel probe passes there.

Observed limitations include nonfatal warnings from locally configured agent roles and
optional MCP servers. Required MCP startup failures can fail a run. Configuration and
authentication are inherited from the installed Codex environment. The wrapper's Git
fingerprint covers its existing diff/status representation, with no fingerprint outside
Git and limited detection for already-untracked file contents. Codex read-only protection
also depends on platform sandbox support. Only version 0.177.3 was exercised.

Current manuals have removed `--full-auto`. Installed help marks `-c` deprecated while
still exposing it for reasoning effort and approval configuration. The direct `-a never`
probe succeeded but emitted a saved-reviewer warning, so the wrapper sets
`approval_policy="never"` explicitly through `-c`.

Research, fixed assertions, baseline and implementation results are recorded in
`tests/codex-integration.md`. Official documentation consulted on 2026-12-13 follows.

- Noninteractive execution, permissions, stdin, JSONL and resume. https://developers.openai.com/codex/noninteractive
- CLI options and subcommands. https://developers.openai.com/codex/cli/reference
- Exec event schema and CLI implementation. https://github.com/openai/codex/tree/main/codex-rs/exec/src
