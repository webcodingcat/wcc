# Idea: three skills, a client and a team lead

Status: discussed on 2026-12-08 and 2026-12-09, every point settled,
nothing built. The new skills are to be built later in a folder of their
own (`C:\dev\WebCodingCat\project`), not in this repository.

## Origin

A colleague plans spec-based work with Claude in one interactive loop
instead of skills run from top to bottom. wcc today separates
`/wcc:idea`, `/wcc:spec`, `/wcc:prepare`, `/wcc:phase`, `/wcc:report`,
`/wcc:change`, `/wcc:status`, `/wcc:release`, `/wcc:upgrade`,
`/wcc:options` and `/wcc:prototype`; going back to an earlier step means
switching skills, and users find the line between some of them (report
and change) hard to explain.

His set of skills (`improvement:plan`, `breakout`, `finalize-plan`,
`implement`, `proposal`, an orchestrator) plans one improvement of
existing code. It is cut by who is present and which context is needed,
not by step: planning is one interactive loop, implementation runs in a
fresh context with a cheaper model and reads only the plan file. The cut
follows what a skill fixes in its header and a session cannot switch:
the model (`model:`), the tools (`allowed-tools:`), hooks that hold only
while the skill runs (`hooks:`) and who starts it.

## Goal

The user is the project manager or client with an idea. Claude is the
team lead who builds it with a team of agents. Every choice below is
judged against this split:

- The client owns what and why: goals, scope, priorities, acceptance, and
  anything whose consequence lands on them.
- The team lead owns how: delegates to the agents, coordinates, decides
  technical matters, records them, reports in the client's terms and
  pushes back when something gets expensive. It writes no code itself.
- The team is the agents wcc has today: researcher, planner,
  test-writer, implementer, code-reviewer, doc-writer, verifier,
  feasibility-checker.

## Three skills, one loop

Decided on 2026-12-09, after first planning a single skill: three
skills, cut by who is present and which context is needed, as the
colleague's are. One skill would carry Build's instructions through the
whole conversation and the conversation's through Build, with the same
model, tools and hooks in both, although Build must not ask and may run
on a cheaper model, and the conversation needs the team lead's write
guard.

| Skill | Content | Started by |
|-------|---------|------------|
| Conversation | Problem, Design, Elaboration, Check, Delivery; handover; the agreements kept in OPTIONS.md | the client; the one command of everyday work |
| Build | the whole milestone without questions, in a worktree of its own, without `AskUserQuestion` | the client in a new session after the approval; the conversation names the command |
| Clarification | one topic from a brief, ends with the result file | the client in a clarification session; the brief names the command |

Check and Delivery stay in the conversation: the client is there, and a
finding goes straight back to Problem or Design. No skill of its own
closes the planning (the colleague's `finalize-plan`); the approval at
the end of Elaboration is that step.

The conversation skill reads the project state at its start and goes to
the mode where the work is.

```
Problem <-> Design <-> Elaboration -> Build -> Check -> Delivery
   ^                                              |
   +----------------------------------------------+
```

| Mode | Like a meeting with the client | Client present |
|------|--------------------------------|----------------|
| Problem | Requirements talk: what for, for whom, what not | yes |
| Design | Proposed solution: what the product does and how the client will know it is done (acceptance criteria per requirement; the team picks the test level) | yes |
| Elaboration | The offer: scope, milestones, what each delivers | yes |
| Build | The team works through the whole milestone | no |
| Check | Acceptance: guided manual checks, findings sorted into defects and wishes | yes |
| Delivery | Release of the accepted milestone | yes |

- Modes are hints, not gates. Claude moves between them freely and names
  each change in one line with its reason ("Back to Problem: rejecting
  option B shows the real issue is X").
- A turn ends on a decision for the client, never on work that is the
  team lead's (no "shall I write the plan?").
- Problem and Design write into the documents wcc has (IDEA.md, then
  REQUIREMENTS, SPEC, ARCHITECTURE); going back changes the earlier
  document first and then the ones after it, as `/wcc:change` does today.
- Before Elaboration a check runs (mandatory sections, gap check, each
  decision against the stated context). A finding sends the loop back to
  Problem, not to a question of its own.
- Elaboration ends with the client's approval, the one fixed stop before
  anything is built. The approval ends the turn with the command that
  starts Build in a new session.
- Build runs the whole milestone without questions, in a fresh context
  that reads only the files; phases are not started one by one. The
  "Discuss" step at the start of each phase disappears: what the client
  would notice is settled in Design, what only the code notices is
  decided by the phase and recorded.
- Check walks the client through the manual checks. A defect or a wish
  goes back to Problem or Design and is built like any other change.

## When the client is asked

Not by technical category (schema, format, API, authentication) but by
whether the consequence lands on the client. The team lead asks when a
decision touches:

1. behaviour the client or their users notice,
2. cost or operation,
3. data of people or the law,
4. lock-in that makes a later wish expensive.

Everything else the team decides, records with the cost of a later
change, builds as reversibly as is reasonable, and reports as one line
of consequence.

Worked out on a 3D falling-block game: the save format and its storage
are the team's (versioned, so a later change loses no saved games);
"saved games stay on one device", a server for an online high-score list,
player names on it and how much protection against cheating is worth
are the client's.

### While building

- If a reversible variant exists, the team builds it, goes on, and puts
  the question to the client at the next meeting with what the final
  solution would cost.
- If none exists, plans already running are finished cleanly (tests
  green, merged), nothing new starts, and the team lead says at once in
  the session that it stopped, ending the turn with the question itself:
  situation, options, recommendation, what waits on it. If the client is
  away, the team waits; half a night lost is acceptable, no notification
  is needed.
- Reversible means a later switch costs only the team's work; neither
  the client nor their users lose anything (data, saved state, money).

## The other skills

| Today | In the loop |
|-------|-------------|
| `/wcc:idea`, `/wcc:spec`, `/wcc:change` | Problem, Design, Elaboration in the conversation skill |
| `/wcc:prepare` | Part of the step from approval into Build |
| `/wcc:phase` | The Build skill |
| `/wcc:report` | Check |
| `/wcc:status` | The start of each skill, which reads the state |
| `/wcc:release` | Delivery after Check. Tidying is the team's job; the client reads and approves the version and the release notes, since a published tag cannot be taken back |
| `/wcc:options` | Two agreements made in conversation and kept in OPTIONS.md: how many agents run at once (costs the client's usage limit) and whether manual checks wait until the end of a milestone. `Accept assumptions`, `Hide technical choices` and `Chain phases` disappear |
| `/wcc:prototype` | A tool of the team lead in Problem or Design when the client cannot answer without seeing the thing |
| `/wcc:upgrade` | Detected and done by the team lead at start |

## Taken from the colleague's skills

- Facts and decisions are kept apart. An assumption is a claim about
  facts with a status (confirmed, refuted, unverified) and evidence; a
  decision is a choice with rejected alternatives and a rationale in the
  client's words, never invented.
- Questions stand alone: the client has not read the files, so each
  question names its subject and what each option changes.
- Persist every turn; after a compaction re-read the files rather than
  relying on repeated rules.
- Mechanical work goes into scripts and hooks: they cost no reasoning,
  return little, and hold where an instruction may be forgotten. wcc
  avoided hooks because each needs to run on every operating system; that
  cost is now weighed against the context they save.

## Handover

A long conversation loses attention with absolute size, costs more with
every turn, and Claude Code's own compaction decides alone what survives.
A handover is a compaction under control, so one loop can carry a whole
project.

- It matters in the talking modes (Problem, Design, Elaboration). Build
  starts fresh anyway; the step from approval into Build is always a
  handover, without a threshold.
- What it carries is mostly in the files already, since every turn
  persists what it settled. The rest (current mode, pending decision,
  threads in flight, what the client said that is not a decision yet)
  lives in the project state at all times, not in a `handover.md` of its
  own. A handover is then nothing special: the new session starts the
  conversation skill and reads the state as after any break.
- A hook measures the context. Start with the colleague's values (a
  warning at about 250k tokens, a handover at about 300k) and measure
  later. The handover happens at the end of a turn, on a decision for the
  client, never in the middle of a step.
- The team lead tells the client and the client starts the new session
  with the conversation skill's command; the skill does not start it
  itself. Starting
  a child session from Claude Desktop is untested in wcc, the old session
  is woken at every turn of the child, and the client would have to
  switch to it anyway.

## Questions and clarification sessions

The user often switches to a clarification session today, for two
reasons: to keep the main conversation clean while one topic is worked
out in depth, and because a question with options did not say what it
aims at or what an option means. The colleague's breakouts (one at a
time, the parent waits, a "done" message back) were considered and not
taken over; clarification sessions stay, as the user uses them.

- Every question stands alone: what is decided and where, why it is due
  now (what depends on it), and what each option means for the client
  (what they or their users notice, what it costs), not how it works
  inside. This should make a switch only to understand a question rare.
- Every question offers, next to its options, "I want to clarify this in
  depth". Choosing it makes the team lead write a brief (the question,
  its background, the options) and name the command of the clarification
  skill with it; the client starts the session, as with a handover.
- Several may run at the same time. Each has its own brief and result
  file; the question is marked `In clarification` in the project state.
  The main conversation goes on with everything that does not depend on
  it; what depends on it waits.
- The decision is made in the clarification session, where the client
  has the context. Its result file has a fixed form: outcome, decisions
  with the rationale in the client's words, facts with evidence, the
  effect on the documents, open points.
- Only the main session writes the project documents. At the start of
  every turn it looks for result files that have arrived and works them
  in; the file is the signal, not a message. Results of parallel
  sessions that contradict each other become a new question.

## Planning while the team builds

The colleague's orchestrator is a long-lived session that waits for
finished plans and builds them one after another, each in a session and
worktree of its own, while the colleague plans the next one. Taken over
(decided 2026-12-09): the client may go on talking to the team lead
(the next milestone, a wish, a finding) while the team builds.

- Build runs in a session of its own, which the client starts with the
  Build skill after the approval. The conversation with the client stays
  in the other.
- Two sessions now write the shared documents. Ownership is split: the
  conversation writes what is planned (requirements, spec, architecture,
  roadmap entries that are not being built); Build writes the state of
  its own phases and the decisions it takes. Each reads a file again
  right before writing it and changes only its own part.
- A change to the milestone being built takes effect at the next phase
  boundary; the running phase is not changed under it.
- When Build stops for a question, the question stands in the project
  state, so the conversation shows it at the start of its next turn
  besides the Build session itself.
- Also taken over from the orchestrator: agents return a bounded result
  (verdict, counts, at most a few one-line findings) and write their full
  report to a file that is read only on failure; the team lead narrates a
  routine step in one or two lines. The colleague measured this as the
  main lever on the orchestrator's context (about 4,500 down to 1,300
  tokens per cycle), not more delegation.

## Scripts and hooks

Decided on 2026-12-09: Python for scripts and hooks.

- Python, standard library only, with a low minimum version; checked at
  setup together with git. No dependency on a particular shell or git
  distribution. Go and Node were weighed: Go needs built programs per
  OS, Node and Python share the version problem, which a low minimum
  version and the standard library contain.
- Scripts are called by the skills themselves, which know the OS and call
  `python` or `python3`. Candidates in order of need: the state script
  (mode, pending decision, Build state, arrived clarification results,
  waiting checks), the document check before Elaboration, git mechanics,
  the test-map check.
- Hooks are in, written in Python: the context budget (warning and
  handover, measured from the session transcript: sum of `input_tokens`,
  `cache_creation_input_tokens`, `cache_read_input_tokens` of the last
  assistant entry; undocumented, checked on Windows in Claude Desktop),
  the re-read after compaction, and possibly the team lead's write lock
  (hooks receive `agent_id` inside a subagent).
- A hook command is one fixed string for every OS (`if` filters tool
  calls only, there are no per-OS keys), and the interpreter is called
  `python` on Windows and `python3` elsewhere. So the hooks cannot live
  in the plugin's `hooks/hooks.json`: setup finds the machine's Python
  and writes the hooks with its full path, in exec form, into the
  project's `.claude/settings.local.json`, which holds for this machine
  only and is not committed. The team lead checks them at the start of
  each skill and writes them again after a plugin update, as it does
  upgrades.
- Hooks in a skill's header (`hooks:`) would hold only for that skill,
  as the conversation's write guard should, but have the same fixed
  command string. To try when building: whether they can call the
  Python that setup found; otherwise the guard goes into
  `settings.local.json` with the others.
- To try when building: that hooks in `settings.local.json` fire (the
  folder must be trusted), that exec form starts the full Python path on
  every OS, and that the transcript measure holds in a session with
  parallel clarification sessions.

## Project state

Today the first line `STATUS: <value>` of STATUS.md says where to go on;
with free modes one value is not enough. Decided on 2026-12-09:

- Only what cannot be derived is stored. The state script derives the
  rest: clarification results that arrived and are not worked in yet,
  manual checks without `Result:`, a due upgrade from `wcc version:`, and
  whether Build is alive from its heartbeat.
- Two files, split by writer, so neither locks a part of the other's:

  | File | Written by | Content |
  |------|------------|---------|
  | `STATE.md` | conversation | `Mode:`, `Waiting for client: Q<n>` or `none`, the questions `Q<n>` with Context/Options/Recommendation/Affects and `open` or `In clarification` (with the brief's path), threads in flight and what the client said that is no decision yet, one short line each |
  | `BUILD.md` | Build | `Build: running`, `stopped` or `done`, milestone, current phase, `Heartbeat:` with a time, `Stopped for: Q<n>` with the question itself, open manual checks one line each |

  Both use `Key: value` lines in Markdown: the client can read them, the
  script parses them with the standard library. A stale heartbeat means
  interrupted, not running.
- The start of the conversation skill shows, in this order: Build stopped on a
  question; arrived clarification results, which it works in; a pending
  decision; Build done with checks waiting (Check); otherwise the stored
  `Mode:`. Mode plus approval replace the old values (`IDEA`,
  `SPEC_REVIEW`, ...).
- The state files are not in git. They lie in the main checkout, and
  Build writes them by absolute path, as phase folders are handled
  today. Open questions are almost always settled on one machine;
  answered ones go to DECISIONS.md, which is committed.

### Where Build works

Build switches to phase branches, so it cannot share the checkout with
the conversation.

- Build works in a worktree of its own on the milestone branch. The main
  checkout stays on a planning branch (`wcc/plan`), where the
  conversation commits every document change it makes. Git does not let
  two worktrees hold the same branch, which this split respects.
- At each phase boundary Build merges `wcc/plan` into the milestone
  branch; this is the point where a change to the milestone takes
  effect. Delivery merges the milestone into `main` and `wcc/plan`
  catches up with it.
- The ownership split keeps the two sides in different files or
  sections. DECISIONS.md, where both append at the end, gets git's
  built-in `merge=union` in `.gitattributes`. A conflict that is still
  left is the team's to resolve: Build takes its own parts from its side
  and the rest from `wcc/plan`; where the two cannot be separated, it
  stops at the boundary and records it in BUILD.md.
- Rejected: Build reading the planning documents from the main checkout
  by absolute path. It saves the merge but leaves the milestone branch
  without the documents it was built against.
