# Contributor guidance

`bin/agent-delegate` is the shared entry point. Target aliases are relative symlinks.
`SKILL.md` is the canonical agent-facing documentation. Preserve existing CLI contracts
when changing dispatch, permissions, prompts, output parsing, or exit handling.

Run these checks before committing changes.

```sh
bash -n bin/agent-delegate
python3 -m unittest discover -s tests -v
```

Live tests require explicit provider access and authenticated Codex. Use
`V_LIVE=1 python3 -m unittest discover -s tests -v` when changing Codex behavior.
Inspect actual generated artifacts and statuses alongside model responses.

Keep credentials, prompts, transcripts, machine-specific configuration and personal paths
out of commits. Use temporary workspaces in tests. Preserve executable modes and aliases.

When a local `graphify-out/graph.json` exists, query the graph before source searches and
run `graphify update .` after code changes. Verify graph results against exact source.
