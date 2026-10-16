# Rejected alternatives

Do not re-propose these without new evidence. "Not recorded" = rejected in the forge without a stated reason.

| Area | Rejected | Reason |
|---|---|---|
| Harness | Hermes-only | User chose two adapters split by write mode |
| Harness | pi-only | Not recorded |
| Harness | OpenCode | Never probed |
| Transport | MCP server | 25k-token output cap; Tasks support unverified; may be missing in the same sessions that lack the Agent tool |
| Transport | Foreground Bash | Hard 10-minute cap |
| Merge | Branch merge | Leaves orphan branches |
| Merge | In-place writes | Worker touches the user's tree |
| Merge | `git apply --3way` onto HEAD | Conflict markers land in the user's tree |
| Verify | Gate-only | Not recorded; Claude review of the patch is kept on top of the gate |
| Verify | Melious judge model | Not recorded |
| Verify | Claude reviewer subagent | Brings the throughput contention back |
| Economics | Melious coding plan | Business-only; GLM capped at 1–2 concurrent generations |
| Economics | Euro ceiling | pi cost reporting is unreliable |
| Economics | No caps | Not recorded |
| Boundary | Delegate everything / fixed whitelist / user decides per task | Claude decides per task by the cheap-to-verify rule |
| Drift | Fail loudly / auto-select model | Ordered fallback list plus `delegate probe` |
| Scope | All-at-once build / per-project install | M1 then M2; global install |
| Path | CCR (claude-code-router) | Not on the v1 path |
| Secrets | Env allowlist only | Worker bash can still read ~/.ssh, gh, gcloud credentials |
| Secrets | Podman container per worker | Needs a toolchain image per project; slower start |
| Secrets | Inherit full env | Exposes every exported API key |
| Egress | No repo restriction | Tracked private keys and employer code could leave |
| Egress | Per-repo opt-in marker | Friction risks delegate going unused |
