# Flows

## Worker run (all tasks)

1. Refuse if the repo is on the TOML opt-out list.
2. Create a disposable worktree for the worker.
3. Run the adapter inside bwrap under wall-clock and turn limits:
   - worktree bound read-write; toolchain paths read-only; HOME is an empty tmpfs holding only the throwaway agent dir;
   - `env -i` plus allowlist: `MELIOUS_API_KEY`, `PATH`, `LANG`, and per-repo extras from the TOML;
   - network allowed (Melious).
4. Read-only task: collect declared artifacts. Implementation task: save `git diff` as a patch plus the base SHA.
5. Delete the worker worktree.

## Apply (implementation)

1. Create a scratch worktree at the base SHA.
2. Apply the patch and commit.
3. Rebase onto the user's HEAD. Conflict → stop; the scratch worktree stays for Claude to resolve or reject.
4. Apply the result to the user's tree. Conflict with uncommitted edits → refuse and report.

Verified in a throwaway repo on 2026-10-15.

## Gate (in order)

1. Harness status: Hermes exit code, or pi's last `stopReason`.
2. Every declared artifact exists.
3. Implementation only: the brief's acceptance command passes in the scratch worktree after rebase.

Then Claude reads the patch, or spot-checks citations in a read-only artifact — never the worker summary.

## Failure

Gate fails → one retry with the failure output appended to the brief → fails again → hand back; Claude does the task itself.
