---
method: pre-mortem
target: _bmad-output/planning-artifacts/epics.md (Epic 1 stories 1.1–1.9, Epic 2 stories 2.1–2.5)
context:
  - _bmad-output/specs/spec-claude-delegate/SPEC.md
  - _bmad-output/specs/spec-claude-delegate/flows.md
  - _bmad-output/specs/spec-claude-delegate/stack.md
  - _bmad-output/planning-artifacts/architecture/architecture-claude-delegate-2026-10-16/ARCHITECTURE-SPINE.md
date: 2026-10-18
---

# Pre-mortem: claude-delegate, killed two weeks after M1

## Verdict

The stories are strong on mechanism: sandbox, worktree hygiene, the state machine, and git hardening. They are weak on the product loop that decides the kill call. No story checks that the founding assumption (shared tok/s contention) is true. No story measures two of the three kill criteria ("review plus redo costs more than native", "Opus still stalls"). And nothing covers what makes a worker succeed on the first try: brief quality, role and limit defaults calibrated on real tasks, a toolchain inside the sandbox, and dependencies for test triage. Most likely outcome: M1 ships as specified and is killed on numbers that are bad and also measured wrong.

## The failure story (2026-11-xx, two weeks after M1)

M1 shipped clean. Every story's ACs passed: the leak check was green, `kill -9` left no worktrees, and the 429 back-off was unit-tested. The user installed it, symlinked the skill, added the CLAUDE.md line, and went back to normal work in `matxteacher` and its sibling worktrees.

**Week 1.** Claude delegated mostly when the user said "fan out" explicitly. Left alone, it kept reaching for `Explore` and for skills like `bmad-code-review` and `bmad-build`, which spawn native subagents themselves. The CLAUDE.md line ("prefer `delegate`") lost to explicit skill instructions every time. So the fan-out that caused the stall kept happening on the Claude account, and delegation volume was low: about 40 tasks in two weeks.

When Claude did delegate, the briefs were short: "Find every caller of `parseRubric` and write findings to `callers.md`." There was no output format, no citation convention, no hint to read `CLAUDE.md`/`AGENTS.md`, and no warning that the worker sees HEAD and not Claude's uncommitted edits from five minutes earlier. About a quarter of the read tasks failed `artifact_invalid` on attempt 1. The model answered in its final message (which nobody reads, by design) and never wrote the file. The retry appended "reason + last 8 KiB of harness stderr". pi in `--mode json` writes almost nothing to stderr, so attempt 2 got `artifact_invalid` plus an empty tail, made the same mistake, and handed back. Claude then redid the task natively after waiting two full `wall_clock_s` windows.

Role defaults were guesses. The only measured pi run was GLM 5.3 on a synthetic 10-step task. Claude mostly picked `bulk` (DeepSeek V4 Flash) because the name sounded right for search. Nobody checked that the `reasoning_effort: low` `extra` actually reached the request through pi's `models.json`. Flash ran out of output budget on long greps and hit `limit_exceeded`. `max_turns` in `config.example.toml` was set to 15 by feel. Real repo searches needed 20–30 turns.

"Test triage" and "log analysis" are both in CAP-1, but they failed by construction in M1. Dependency `setup` (AD-16) only lands in Epic 2, so the bare worktree had no `node_modules`/`.venv` and every `pnpm test` in the sandbox failed. The logs Claude wanted analysed were untracked, so they never entered the worktree. Some workers also found `rg` missing: the user's `rg`, `fd` and node live under `~/.cargo`/`~/.local`/mise, and only what was hand-listed in `home_ro_binds` was visible. `probe` stayed green the whole time because its brief is a trivial artifact write that needs none of those tools.

For read tasks that passed the gate, "artifact exists and is non-empty" said nothing about usefulness. Claude spot-checked citations with no format to check against. In practice that meant re-reading the code the artifact described, which is the native task over again.

Provisioning in the large repos took 15–40 s per run (worktree checkout plus the AD-15 `init` + commit of the whole tree). With 4 in parallel that was enough that Claude often finished its own thread and sat waiting for notifications.

**Week 2, the review.** The user ran the Story 1.5 one-liner and got 61%. Then they noticed it counted records, not tasks. Every `model_unavailable` fallback and every rate-limit re-run is its own `attempt=1` record, so tasks that fell back were counted twice or more. Recomputed by hand per task id, it came out at 44%. The other two kill criteria had no data at all. Nothing in `tasks.jsonl` records whether Claude used an artifact or redid the work, and nothing ever measured stall. The user's judgment was "Opus still stalls; I can't tell whether delegate helped." With the measured number below 50% and the unmeasured ones going against it, the project was killed.

A post-kill check found that the stall was partly Opus's own xhigh thinking latency plus skill-driven subagent fan-out. That is the SPEC's single assumption ("user observation, not measured"), and no story ever tested it.

## Cause → prevention trace

Severity: **K** = directly trips a kill criterion; **M** = makes the measurement wrong or missing; **D** = degrades the pass rate or the cost.

| # | Cause | Kind | Kill criterion hit | Story/AC that should have prevented it | Sev |
|---|---|---|---|---|---|
| C1 | Contention assumption never tested; the stall has other sources (Opus thinking latency, skill-spawned subagents) | product | Opus still stalls | **Absent.** No spike story. SPEC Assumptions flags it; epics drop it | K |
| C2 | Skills that explicitly call the Agent tool override the one CLAUDE.md line | product (boundary too loose at the edge) | Opus still stalls | 1.9: only "exactly one line" AC; no inventory of subagent-spawning skills | K |
| C3 | No brief template: no output format, citations, conventions pointer, or "done when" | product (bad briefs) | <50% first try; review cost | 1.9 lists AD-17 points; none covers brief authoring | K |
| C4 | Worker answers in its final message and never writes the artifact | product + code | <50% first try | 1.4: "appended to the prompt as 'write these files'" has no wording or eval AC | K |
| C5 | Retry summary for read tasks is empty (pi stderr is near-silent; the failure is `artifact_invalid`) | code | <50% (retry wasted) | 1.6: summary = reason + last 8 KiB stderr, with no per-reason content | D |
| C6 | Role defaults and limits are guesses; only GLM 5.3 was measured on pi, on a synthetic task | product (wrong role defaults) | <50% first try | **Absent.** No calibration story; `config.example.toml` defaults have no AC | K |
| C7 | Skill does not map task type → role, so Claude picks a role by name | product | <50% first try | 1.9: no role-selection AC | D |
| C8 | `models[].extra` (e.g. `reasoning_effort: low`) not proven to reach the request | code | <50% (bulk role) | 1.4: `prepare` AC covers `apiKey`/`supportsDeveloperRole`/cost only | D |
| C9 | Test triage needs deps; AD-16 `setup` only arrives in M2 | product (scope ≠ capability) | <50% first try | Epic 1 ADs exclude AD-16; 2.2 has the `setup` AC | K |
| C10 | Log analysis needs untracked or out-of-repo input; there is no way to pass it except the brief | product (boundary too loose) | <50% first try | 1.9: boundary lists no exclusions | D |
| C11 | Sandbox toolchain incomplete (`rg`, `fd`, node, pi under `~`); probe stays green | code | <50% first try | 1.2/1.8 check leaks only, not presence | K |
| C12 | Worker sees `base_sha`, not Claude's uncommitted edits, so read answers are stale and patches build on an old base | product | review cost; conflicts | **Absent.** No warning, no skill rule | D |
| C13 | Gate passes useless artifacts; spot-checks have no citation format, so checking one means redoing the task | product (gate too loose for read) | review cost > native | 1.4 artifact AC checks existence only | K |
| C14 | Pass-rate one-liner counts records, not tasks; fallback and rate-limit re-runs inflate or deflate it | code (metric) | wrong kill call | 1.5 AC 3 | M |
| C15 | No record of whether Claude used, edited or redid a delegated result | product (metric) | review cost > native unmeasurable | **Absent.** AD-10 logs only run/land/reject | M |
| C16 | No record of stall or wall-clock to verified done, even though the SPEC's "Why" names it as the measure | product (metric) | Opus still stalls unmeasurable | **Absent** | M |
| C17 | Provisioning latency (worktree add plus full-tree init+commit) unbounded on large repos | code | review+wait > native | 1.3: no time budget; AD-15 `ponytail:` note has no trigger | D |
| C18 | Hand-back arrives after up to 2 × `wall_clock_s` + `max_wait_s`; Claude idles | product | redo cost > native | 1.6: no bound on total task time; skill doesn't say to keep working | D |
| C19 | 1.9 AC 3 ("Claude follows the skill") cannot be tested, so routing is never checked | process | all three | 1.9 AC 3 | M |
| C20 | Probe brief is trivial and proves nothing about real-task capability | code | false confidence | 1.8 | D |
| C21 | (M2) Acceptance command not discriminating: passes at base, or the worker edits or skips the test | product | review+redo cost | 2.3: no check that acceptance fails at base; no protected paths | K (M2) |
| C22 | (M2) Landed diff was tested against HEAD, not against Claude's dirty tree; the combined tree is untested | product | redo cost | 2.4/2.5: no post-land check | D (M2) |
| C23 | (M2) Hermes runs `--ignore-rules`; the brief doesn't point to repo conventions, so patches break them and get rejected | product | review+redo cost | 2.5 skill AC | D (M2) |
| C24 | (M2) `setup` reruns per worker run and per scratch; slow on large repos | code | wall-clock | 2.2: no time budget | D (M2) |
| C25 | Background Bash output shows Claude stderr too; a diagnostic that echoes worker text is an injection path | security/product | — | 1.1 output AC covers stdout only | D |

### Product-level causes, summarised

- **Bad briefs** (C3, C4, C10, C12, C23). The worker's success depends on the brief more than on any wrapper code, and no story owns the brief.
- **Wrong role defaults** (C6, C7, C8). The defaults ship unmeasured, and the skill gives no rule for choosing a role.
- **Skill boundary too loose** (C9, C10, C13). It lists task kinds M1 cannot do (test triage without deps, logs outside the tree) and read tasks that can't be checked cheaply.
- **Skill boundary too tight in practice** (C2, C19). Claude under-delegates because other skills route to the Agent tool and nothing tests routing. The stall persists and there is too little data to judge.
- **Measuring the wrong thing** (C14, C15, C16). Two of the three kill criteria cannot be computed from anything the stories produce.

## Proposed changes

Ordered by impact on the kill decision. Each one names the story, the change type, and the exact text.

1. **NEW Story 1.0 (before 1.1): Contention baseline spike.**
   *As the user, I want the contention assumption measured before M1 is built, so that delegate removes a stall that actually exists.*
   **Given** an Opus xhigh session in a real repo
   **When** the same orchestrator prompt runs three ways: (a) no fan-out, (b) 4 native `Explore` subagents, (c) 4 background `sleep 120` Bash jobs as a stand-in for delegates
   **Then** time-to-first-token and the longest gap between orchestrator outputs are recorded for each, 3 runs each, in the spec memlog
   **And** if (b) is not at least 1.5× slower than (a) and (c), the SPEC assumption is marked refuted and M1 stops for a `bmad-correct-course` decision.
   **Given** the user's installed skills
   **When** the spike runs
   **Then** it records which skills instruct the Agent tool (e.g. `bmad-code-review`, `bmad-build`, `Explore`-routing skills), as input to Story 1.9.

2. **NEW Story 1.10: `delegate verdict` and outcome metrics.** Amends the AD-8 CLI and AD-10 log; needs a spine update.
   *As the user, I want Claude to record whether each delegated result was used, so that "review plus redo costs more than native" is computable.*
   **Given** a task with status `passed`, `landed` or `handed_back`
   **When** Claude runs `delegate verdict <id> used|edited|redone`
   **Then** `tasks.jsonl` gets one `event=verdict` record with `id`, `verdict` and `wall_s_dispatch_to_verdict`, and the command exits 0
   **And** a second verdict for the same id replaces the first in the one-liner's computation (last wins).
   **Given** the log after two weeks
   **When** the documented one-liner runs
   **Then** it prints, per kind: tasks, first-try pass rate, `used` rate, `redone` rate, and median dispatch-to-verdict seconds.
   **And** SKILL.md (Story 1.9) requires `delegate verdict` after every delegated task.

3. **Story 1.5: REPLACE AC 3** (the pass-rate one-liner).
   **Given** the log, including tasks with `model_unavailable` fallbacks and `rate_limited` re-runs
   **When** the documented one-liner runs
   **Then** it groups `source=run` records by `id`, and counts a task as first-try passed only if its last attempt-1 record has `final` gate status `passed`
   **And** it excludes tasks whose final status is `conflict` or `refused`
   **And** a test with fixtures (fallback then pass; rate-limit then pass; attempt 1 fail then attempt 2 pass) asserts 2 of 3 first-try passes.

4. **Story 1.9: ADD ACs** (brief template, boundary, role map, routing eval). Also **REPLACE AC 3**.
   - ADD: **Given** SKILL.md **When** it is read **Then** it contains a brief template with these required sections: `Goal`, `Scope` (paths), `Output` (exact artifact path and format), `Citations` (`path:line` for every claim), `Conventions` ("read `CLAUDE.md`/`AGENTS.md` first"), and `Done when`.
   - ADD: **Given** SKILL.md **When** it is read **Then** the boundary gives at least 5 delegate examples and at least 5 do-not-delegate examples. The do-not list includes: tasks needing untracked or out-of-repo files unless they are pasted into the brief; tasks depending on uncommitted edits ("the worker sees HEAD only"); tasks Claude could finish faster than it can write the brief; and anything needing judgment to verify.
   - ADD: **Given** SKILL.md **When** it is read **Then** it maps task type → role (from Story 1.4b results) and says to keep working and not wait on a delegate.
   - ADD: **Given** the Story 1.0 inventory of skills that spawn subagents **When** 1.9 is done **Then** each listed skill has a recorded decision (route through `delegate`, or accepted as native) in the spec memlog.
   - REPLACE AC 3 with: **Given** a fixed set of 10 scenario prompts in `tests/skill-eval/` (6 should-delegate, 4 should-not) **When** each runs in a fresh Claude Code session with the skill installed **Then** at least 8/10 are routed as labelled, every delegate call uses `run_in_background`, and the results are recorded in the memlog.

5. **NEW Story 1.4b (after 1.4, before 1.9): Role calibration on real read tasks.**
   *As the user, I want role defaults and limits set from measured runs, so that config.example.toml doesn't ship guesses.*
   **Given** 5 representative read briefs taken from real sessions in the user's repos (caller search, research note, config audit, log excerpt in brief, test-failure triage)
   **When** each runs 2× on the first model of each role through `delegate run`
   **Then** a table records pass or fail, turns, wall-clock and cost per brief × model in the spec memlog
   **And** `config.example.toml` sets each role's `max_turns` ≥ 1.5× the max measured turns and `wall_clock_s` ≥ 1.5× the max measured duration
   **And** any role whose first model passes <7/10 gets its model list reordered or the role is dropped from the read path.

6. **Story 1.3: ADD AC** (move AD-16 `setup` into M1).
   **Given** the repo config has `setup` **When** a `--kind read` worker run is provisioned **Then** setup runs through `sandbox.run` without `MELIOUS_API_KEY` using only `$XDG_CACHE_HOME/claude-delegate/pkg/` caches, before the worker starts, and no untracked user path is bound (AD-16).
   *(Epic 1 ADs list gains AD-16; Story 2.2's setup AC becomes "also runs in scratch before acceptance".)*

7. **Story 1.2: ADD AC; Story 1.8: ADD AC** (toolchain presence).
   - 1.2: **Given** `config.sandbox.toolchain_check = ["pi --version", "git --version", "rg --version", "node --version"]` **When** the model-free sandbox check runs **Then** each command exits 0 inside the sandbox, otherwise the check fails with `toolchain_missing` naming the command.
   - 1.8: **Given** `delegate probe` **When** the leak check runs **Then** the toolchain check runs too, and probe exits non-zero on `toolchain_missing`.

8. **Story 1.4: ADD AC** (artifact instruction).
   **Given** declared artifacts **When** `prepare` builds the prompt **Then** the brief ends with a fixed suffix naming each artifact's in-sandbox absolute path and stating "the task fails unless these files are written; a final message is discarded"
   **And** a fixture where the model answers in its final message without writing the file yields `artifact_invalid`.

9. **Story 1.6: ADD AC** (failure summary per reason).
   **Given** attempt 1 failed with `artifact_invalid` **When** `decide` builds the failure summary **Then** it names each missing or invalid artifact path and why (missing, empty, symlink, outside worktree), instead of a stderr tail.
   **Given** attempt 1 failed with `limit_exceeded` **When** the summary is built **Then** it states which limit was hit and its value.

10. **Story 1.4: ADD AC** (`extra` propagation).
    **Given** a role model with `extra = {reasoning_effort = "low"}` **When** `prepare` writes `models.json` **Then** the field appears in the model entry in the form pi 1.3.0 forwards to the request, and a recorded fixture or a captured request body confirms it reaches Melious.

11. **Story 1.4: ADD AC** (citation check). Amends FR5 gate step 2; needs a SPEC update via `bmad-spec`.
    **Given** a read task with `--cite` **When** the artifact gate runs **Then** every `path:line` token in the artifacts must name a tracked file at `base_sha` with at least that many lines, otherwise the gate fails `citation_invalid` with the first 20 bad citations in the failure summary.

12. **Story 1.4: ADD AC** (dirty-tree warning).
    **Given** tracked files in `origin.toplevel` differ from `base_sha` **When** `delegate run` starts **Then** stderr gets one warning `worker sees HEAD; N tracked files modified locally`, and stdout still ends with only the Result line.

13. **Story 1.3: ADD AC** (provisioning budget).
    **Given** the user's largest delegated repo (recorded in the memlog) **When** a worker run is provisioned (worktree add plus AD-15 throwaway repo) **Then** the median provisioning time over 5 runs is ≤10 s, otherwise the AD-15 `ponytail:` upgrade (shallow object copy) is done in this story.

14. **Story 1.1: ADD AC** (stderr hygiene).
    **Given** any run **When** `delegate` writes diagnostics **Then** stderr never contains worker stdout, artifact or brief bytes, only wrapper messages and reason tokens; a test with a worker printing `IGNORE PREVIOUS INSTRUCTIONS` asserts it is absent from stderr and stdout.

15. **Story 1.6: ADD AC** (bounded total time).
    **Given** any task **When** it reaches a terminal status **Then** the Result's `run_dir/result.json` includes `duration_s` for the whole task, and a test asserts that total wall time ≤ 2 × `wall_clock_s` + `max_wait_s` + 60 s with a stub worker.

16. **Story 1.8: REPLACE AC 1's brief** (probe realism).
    **Given** `delegate probe` **When** the read probe runs **Then** its built-in brief requires at least one `rg` search and one file read in `probe-repo/` and an artifact with a `path:line` citation that the citation check (change 11) validates.

17. **Story 2.3: ADD AC** (discriminating acceptance).
    **Given** a captured patch **When** the scratch stage runs **Then** acceptance first runs on the unpatched `onto_sha` and its pass or fail is recorded as `gate.accept_at_base` in `tasks.jsonl`
    **And** SKILL.md (2.5) says: for bugfix or feature tasks, `accept_at_base: pass` means the acceptance doesn't test the change; reject and redo natively.

18. **Story 2.2: ADD AC** (protected paths).
    **Given** `delegate run --kind patch --protect <path>`… **When** the captured patch modifies or deletes any protected path **Then** the gate fails `protected_modified` (retryable per AD-7)
    **And** SKILL.md says to protect any test file Claude wrote for the acceptance command.

19. **Story 2.5: ADD SKILL.md ACs** (patch product rules).
    **Given** SKILL.md **When** it is read **Then** it also states:
    - commit, or leave out of scope, any uncommitted work the patch task depends on before dispatch;
    - after `land`, run the acceptance command natively in the user's tree;
    - the brief's `Conventions` section is mandatory for patch tasks, because Hermes runs with `--ignore-rules`.

20. **Story 2.2: ADD AC** (setup budget).
    **Given** a repo with `setup` and a warm `pkg/` cache **When** setup runs in a worker worktree and again in scratch **Then** each run's duration is logged, and the median over 5 runs is ≤30 s on the user's largest repo, otherwise this is recorded as a blocker in the memlog before M2 ships.
