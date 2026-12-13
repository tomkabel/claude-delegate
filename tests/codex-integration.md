# Codex integration record

## Plan fixed before implementation

1. Extend `bin/agent-delegate` target dispatch, command construction, stdin transport and JSONL result collection. Add the matching `codex-delegate` symlink.
2. Preserve wrapper model, effort, directory, permissions, session, timeout, raw log and guard conventions. Map `max` effort to Codex `xhigh`. Use explicit noninteractive approval and sandbox settings before `resume` so resumed sessions receive them too.
3. Run fixed verifier V against baseline and integration, with at most three repair iterations. Update root canonical `SKILL.md` with tested commands and limitations. Refresh graph using `graphify update .`.

## Verifier V

Fixed before implementation in `tests/test_agent_delegate.py`.

```sh
V_LIVE=1 python3 -m unittest discover -s tests -v
```

Exact live assertions require stdout `CODEX_DELEGATE_OK\n`, exit 0, a real session id and successful explicit-session resume. The stdin file task must produce `result.txt` with bytes `CODEX_FILE_OK\n` in a temporary non-Git workspace. An invalid model must expose a nonzero status and diagnostics. Deterministic CLI fixtures cover existing Claude/Hermes/Kimi result contracts, input validation, loop guards, Codex argv/effort/depth, read-only resume, JSONL raw output, CLI exit 2, stream failures, empty/malformed/incomplete streams and timeout 124. Assertions remain fixed during repairs.

## Discovery

Graphify located `bin/agent-delegate` and target aliases. CRG does not index the shell entry point. Exact file search found no existing delegation tests. Existing checks live in the wrapper and are exercised with CLI fixtures. Root `SKILL.md` and `bin/agent-delegate` are byte-identical to installed copies under `~/.agents/skills/agent-delegate` and `~/.local/bin`. Repository files are the source for this change.

## Research

Installed `codex-cli 0.177.3`. Consulted `codex --version`, `codex -h`, `codex exec --help`, `codex exec resume --help`, `codex login --help`, and `codex login status`. Help captures and direct probe output were inspected in a temporary research workspace.

Direct probe succeeded with exit 0 and exact final answer using `codex -a never exec --sandbox read-only --skip-git-repo-check -C DIR --json -o ANSWER -`, with stdin prompt. JSONL has `thread.started.thread_id`, `item.completed.item` of type `agent_message` with phase `final_answer`, and `turn.completed.usage`. Nonfatal configured-agent and optional MCP warnings also occur.

Current manuals say `--full-auto` was removed. Installed help agrees by omitting it. `-c` is deprecated locally but remains the exposed mechanism for `model_reasoning_effort`. Resume help omits `-C` and `--sandbox` within resume options. The manual requires putting them before `resume` to override saved settings. No older CLI version is available for runtime compatibility checks.

Sources consulted on 2026-12-13

- Official noninteractive guide, including stdin, permissions, JSON events, resume and Git checks. https://developers.openai.com/codex/noninteractive
- Official CLI flag reference. https://developers.openai.com/codex/cli/reference
- Official exec CLI source via Context7. https://github.com/openai/codex/blob/main/codex-rs/exec/src/cli.rs
- Official event schema via Context7. https://github.com/openai/codex/blob/main/codex-rs/exec/src/exec_events.rs
- Official failure exit handling via Context7. https://github.com/openai/codex/blob/main/codex-rs/exec/src/lib.rs

Firecrawl refused the public documentation read because this environment's IP requires an API key. Official pages were retrieved directly over HTTPS after that failure. Context7 supplied official repository excerpts.

## Results

Baseline command `V_LIVE=1 python3 -m unittest discover -s tests -v` exited 1 in 0.627 seconds, with 21 cases, 12 failures, 2 errors and 7 skips. Codex dispatch was absent, the alias was missing, and existing target/validation checks passed. Baseline output was inspected locally.

The same command after implementation exited 0 in 56.718 seconds. All 14 executed checks passed, with 7 duplicate fixture tests explicitly skipped in the live subclass. The three live tests include four real Codex requests, covering exact-token output plus resume, exact-file creation from stdin through the alias, and invalid-model failure. Existing Claude/Hermes/Kimi compatibility uses deterministic fixtures. Implementation output was inspected locally.

No repair iterations were required. The verifier file SHA-256 before and after implementation is `380d7bb5831e6e21e1c3a016bd64ee2f4cecd38f6c1cde9ba79242eea7fbab25`.

`bash -n bin/agent-delegate` exited 0. A separate `codex exec --definitely-invalid-option` probe exited 2 and reported the unexpected argument. The successful direct probe wrote exactly `CODEX_DELEGATE_OK` to its `-o` file and its final JSONL message, with exit 0.

The wrapper uses `-c 'approval_policy="never"'` after the direct `-a never` probe emitted a saved-reviewer warning. Live wrapper checks passed with explicit sandbox settings, including resume in the temporary non-Git workspace. Writable runs use `danger-full-access` to match the existing writable-target permission convention.

Remaining compatibility limits are older Codex versions, platform-specific sandbox enforcement, and configured model/effort availability. The installed optional MCP and malformed agent-role warnings did not fail the direct probe. The existing Git fingerprint does not cover non-Git workspaces or changes to contents of already-untracked files.

Local installed skill and wrapper copies are separate regular files. The deliverable updates repository sources. Use this repository's `bin` on PATH or install its wrapper, alias and skill to activate the new target in other locations.


Retained post-verifier probes used the normal `bin/agent-delegate codex` entry point. `-R -e low -t 120 -C /tmp/codex-delegate-research/workspace` with the exact-token prompt returned exit 0 and stdout `CODEX_DELEGATE_OK\n`. An invalid-model invocation returned exit 1, `turn.failed`, and the model-unavailable diagnostic. Command arrays, output and metadata were inspected locally.

`python3 -m unittest discover -s tests -v` also passed offline with exit 0. `graphify update .` exited 0 and refreshed `graph.json`, `graph.html`, and `GRAPH_REPORT.md`, producing 7140 nodes, 12210 edges and 563 communities. Graphify reported unsupported files skipped and a changed community set. AST-only refresh completed.
