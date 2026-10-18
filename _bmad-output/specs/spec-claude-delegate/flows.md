# Flows

## Worker run (all tasks)

1. Refuse if the repo is on the TOML opt-out list.
2. Create a disposable worktree for the worker.
3. Run the adapter inside bwrap under wall-clock and turn limits:
   - worktree bound read-write; toolchain paths read-only; HOME is an empty tmpfs holding only the throwaway agent dir;
   - `env -i` plus allowlist: `MELIOUS_API_KEY`, `PATH`, `LANG`, and per-repo extras from the TOML;
   - network allowed (Melious).
   - the repo's `setup` command, if any, runs sandboxed first (no Melious key, time-bounded); failure hands back with no retry.
   - `<wt>/.git` masked by a read-only gitfile pointing at a throwaway repo holding only the base tree; the user's git dir is never bound.
4. Read-only task: collect declared artifacts (regular files inside the worktree, symlinks refused). Implementation task: `git add -A` then `git diff --cached --binary --full-index <base_sha>` as the patch, plus the base SHA.
5. Delete the worker worktree.

## Apply (implementation)

`delegate run` (all wrapper git with hooks disabled):

1. Create a scratch worktree at the base SHA.
2. Apply the patch and commit.
3. Rebase only the patch commit onto the user's HEAD (`rebase --onto <HEAD> <base SHA>`). Conflict → stop with status `conflict`; the scratch worktree stays.
4. Run setup and the gate; also record whether acceptance passes at the unpatched HEAD; save the landing diff (rebased HEAD vs the HEAD it was rebased onto). The user's tree is untouched.

`delegate land <id>`, after Claude reviews the landing diff:

5. Conflict case: Claude edits files in the scratch worktree (never runs git there); `land` continues the rebase and re-runs acceptance first.
6. Apply the landing diff to the user's tree. Conflict with uncommitted edits → refuse and report. Never `--3way`, never commit.

`delegate reject <id>` removes the scratch worktree. Steps 1–3 and 6 verified in a throwaway repo on 2026-10-15.

## Gate (in order)

1. Harness status: Hermes exit code, or pi's last `stopReason`.
2. Every declared artifact exists.
3. Implementation only: the brief's acceptance command passes in the scratch worktree after rebase. No `--protect` path changed; no nested repo in the patch.

Then Claude reads the patch, or spot-checks citations in a read-only artifact — never the worker summary.

## Failure

Gate fails → one retry with the failure output appended to the brief → fails again → hand back; Claude does the task itself.
