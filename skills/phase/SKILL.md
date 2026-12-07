---
name: phase
description: Discuss, plan and implement the next open phase from the wcc roadmap test-first and without questions after its start, then go on with the next phase of the milestone until something waits for the user, or stop after the one phase if the options say so. Use this whenever the user wants to start, continue or resume the implementation of a wcc project, or says "continue with the implementation", "next phase", "next milestone" or "implement the roadmap".
---

# phase: implement one phase

Arguments: $ARGUMENTS

All planning documents live in `.project/`; file names below are relative to
it. Words used here:

- **milestone**: a version of the project (`## Milestone <n>` in
  ROADMAP.md). It ends with all end-to-end tests and a tag.
- **phase**: one slice of a milestone that runs and can be checked; this
  skill builds one. IDs: `01`, `02`, … for planned phases, `F<n>` for
  feedback phases, `B<n>` for backlog phases. Its folder is
  `phases/<id>/`.
- **plan**: one run of the `implementer`, for one component, inside a phase
  (`03-02`). Plans of the same **wave** do not depend on each other and may
  run at the same time.
- **task**: one step inside a plan, one to three per plan.
- **requirement**: one checkable capability in REQUIREMENTS.md (`AUTH-01`),
  with its test level. **Success criteria**: two to five observable results
  of a phase, in ROADMAP.md.

The user starts the phase and may be asked at its start. After that nobody
watches it: the rules of the project CLAUDE.md apply strictly, no
questions, decide and record, block late.

Talk to the user in the language they have configured (the `language`
setting or their own CLAUDE.md), otherwise in the language they write in,
also in the reports; this skill does not set one. A call without text
carries no language: then use the configured one, or the language of the
conversation so far, never the language of the documents or of this skill,
which are English. Results of agents and messages from other sessions
arrive in English, like messages; they do not change the user's language.
Everything written to the repository is English.

Read a reference file of this skill only when it applies:
`references/e2e.md` if the project CLAUDE.md has a separate end-to-end
command, `references/backlog.md` for the backlog and `B` phases,
`references/feedback.md` for FEEDBACK.md, `F` phases and findings about the
tests.

## The principle

A phase delivers its success criteria and the requirements it covers, and
proves them with the smallest set of tests that does. Plan the tests before
writing them (`TESTS.md`), write exactly those, and check against that plan.
More tests, more hardening and more backlog than the requirements ask for
make every later phase slower and are not a better result.

## Reading

- STATUS.md: the first line, "Current state" and "Open decisions"; the
  rest only when the status needs it.
- ROADMAP.md: the section of the current milestone. Finished phases there
  are one line each.
- `phases/<id>/PLAN.md`: the plan entries and their check marks, when you
  need them; `TESTS.md` only with Grep for one plan's rows.

Do not read REQUIREMENTS.md, SPEC.md, ARCHITECTURE.md, DECISIONS.md,
EXPERIMENTS.md or the code to plan: the `planner` does, and every plan
names the sections its agents read (`Reads:`). Read a section yourself only
to write it (an answer worked in, an interface change, the close).

Keep what you write short, because every later phase reads it: a
DECISIONS.md entry has one sentence for `What` and one for `Why`, and an
entry that revokes or changes an earlier one names it under `Replaces:`,
and the earlier one is deleted, as the header of DECISIONS.md says;
ARCHITECTURE.md holds what other components build on, not how a component
works inside (that goes into a code comment); STATUS.md lines are one or two
sentences, details go into the phase folder.

## Keeping the main session small

Everything that reaches this session is sent again with every later call,
for the hours the phase runs. Build, test and lint output goes to a file;
read the summary and the failures only. Give agents references, not
copies: the plan ID and the phase folder, not the plan text, the rows or
the sections. Agents return a short result in a fixed form; ask for nothing
more. When an agent is "waiting on its own background work", end
the turn without a tool call. Start your own long runs in the background and
wait for their notice.

## At the start

The user has just typed the command, so asking is cheap now and only now.
Compare the line `wcc version:` in the project CLAUDE.md with `version` in
`.claude-plugin/plugin.json` two folders above this skill folder; if it is
missing or older, recommend `/wcc:upgrade` and ask whether to stop for it or
continue. If FEEDBACK.md exists, record it first (`references/feedback.md`).

Read the options in `OPTIONS.md` if it exists; a missing file or line
means the default: `Accept assumptions: yes`, `Hide technical choices: yes`,
`Parallel agents: 4`, `Chain phases: yes`, `Manual checks: at the end`.
`/wcc:options` changes them. The arguments set an option for this run
only, the phases it chains included: `accept` (`Accept assumptions: yes`),
`confirm` (`Accept assumptions: no`),
`technical` (`Hide technical choices: no`), `parallel <n>`
(`Parallel agents: <n>`, 1 to 4), `chain` (`Chain phases: yes`),
`single` (`Chain phases: no`),
`wait for manual checks` (`Manual checks: wait`),
`manual checks at the end` (`Manual checks: at the end`), or the same in
words ("only this phase", "one agent at a time").

Then act on the status:

- `READY` or `IN_PROGRESS`: show the backlog hint (`references/backlog.md`)
  and continue with "Discuss".
- `BLOCKED`: show the reason and the needed decision as one question with
  the options that fit: approve the action (record it in DECISIONS.md with
  `Type: approval`; it covers only that action), decide (record the choice,
  and in ARCHITECTURE.md, SPEC.md or REQUIREMENTS.md if it concerns them),
  done (for what only the user could do: check it is really there), try
  again with a hint (three new attempts), change the requirements or the
  architecture (point to `/wcc:change` and stop), or leave it blocked
  (stop). After the first four, set `IN_PROGRESS`, turn the `[!]` plans
  back to `[ ]` and continue.
- `MANUAL_CHECK`: first build the findings under "Findings from manual
  testing" in the waiting phase's `PLAN.md`, as plans of that phase on its
  branch. Then run its checks with `Result: open` or `does not fit, see
  plan` as the guided mode of `/wcc:report` does (`../report/SKILL.md`).
  A check that does not fit and deviates from the requirements is fixed the
  same way and asked again; a wish beyond them is worked in and recorded as
  step 5 of `/wcc:report` does, then built the same way.
  When none is open, close the waiting phase (step 10) and stop as "After
  the phase" describes. If no phase waits (a milestone ended with open
  checks), only run the checks, then set `DONE`.
- `DONE`: say so; `/wcc:release` brings the milestone into `main`, and the next
  milestone is planned with `/wcc:change`, which also takes the open
  decisions (name how many). Stop.
- anything earlier: point to `/wcc:spec` and stop.

### Discuss

First check the working tree with `git status`. Changes to the planning
documents in `.project/` left by another skill (FEEDBACK.md aside) belong
to the base branch: commit them there now, before the phase branches
off. Name any other uncommitted change to the user and ask whether to
commit it or leave it; never stash or discard it.

If "Repository" in SPEC.md names a CI, read the last CI run of the base
branch through its tool. A red run is named to the user, and its fix
becomes the first plan of this phase.

Pick the phase (step 1 below). If `phases/<id>/PLAN.md` already holds
plans, it was interrupted: skip this and resume. If its branch has commits
but the folder is missing, it was begun in another checkout, and the
folder is not in git: say so and ask whether to plan it anew on that
branch or to stop.

Otherwise start the `planner` with the phase ID and the open decisions in
STATUS.md that concern the phase (step 1 of the agent). If it lists
research, start one `researcher` per group in the background right away,
as many at a time as `Parallel agents` allows, each with its group and the file to write: with one group
`phases/<id>/RESEARCH.md`, with several `phases/<id>/research-<n>.md`.
When all are done, join the parts into `RESEARCH.md` with one shell
command, without reading them, and delete them. A group marked
`(experiment)` goes to the `feasibility-checker` instead, with the phase
ID and its group, counted with the researchers; write its result into
`research/EXPERIMENTS.md` as `/wcc:spec` does (`../spec/SKILL.md`, step 5)
and delete `research/experiments/`. Run the check command of
each tool it lists, and name each tool missing with its install command,
for the user to run now; install nothing yourself. While the research
runs, tell the user only that it runs and what it looks up, one line per
group. When it is done, continue the planner with `RESEARCH.md` and the
new `EXPERIMENTS.md` entries; it returns its assumptions and questions
with the research worked in. Without research, use its first result.

Present the planner's
assumptions as one short list, "this is how I would do it", one line each,
after its Settled line as one sentence. With `Hide technical choices: no`,
its technical choices follow below them as a block the user may skip;
otherwise say only how many there are and that they are recorded in
`CONTEXT.md`. Let
the user confirm or correct the list. End the turn
with the list and ask nothing in it: an open question menu would catch the
user's reply to the list. With `Accept assumptions: yes`, show the list
all the same but do not
wait for a reply: take it as confirmed and go on to the questions, or with
none to the phase. When the user has replied, ask its questions,
after the list and apart from it: each on its own with AskUserQuestion,
its options, the recommendation and "I don't know" (take the
recommendation); without menus, numbered, saying that each needs an
answer. A reply to the list answers none of them; ask again for those still
open.

With `Chain phases: yes`, the first phase of the run then asks every other
entry under "Open decisions" in STATUS.md the same way, from its entry,
except those `In clarification`: they belong to later phases, and the user
is here now and not when the chain reaches them. Say so before the first
of them.

Write the confirmed assumptions, the technical choices and the answers to
`phases/<id>/CONTEXT.md`,
one line each, and a line saying so when the assumptions were accepted
without a reply. Assumptions accepted without a reply also go to
DECISIONS.md, one entry each with `Type: assumption` and its cost of
change: nobody confirmed them, and the phase folder does not outlast the
milestone. In step 5, do not record a decision of the planner that only
repeats one of them. An answer that settles an open decision is worked in as
`/wcc:change` does (`../change/SKILL.md`, steps 2 to 5): the documents it
changes, DECISIONS.md with its `Q<n>`, the entry removed. An open decision
the user wants to think about stays open; note it in CONTEXT.md, and the
planner marks the plans that depend on it `[!]` with ` - waits for Q<n>`. If there is nothing to assume or ask,
say so in one line.

From here on the phase asks nothing.

## Per phase

1. **Pick** the first unchecked phase of the current milestone in
   ROADMAP.md (never "Later"). Set `IN_PROGRESS`.
2. **Branch** `wcc/phase-<id in lower case>` from `Base branch` in
   STATUS.md, the milestone branch `wcc/milestone-<n>`; if it names none,
   from the current branch, and note that one there. The base branch holds
   only finished phases.
3. **Resume.** If `phases/<id>/PLAN.md` holds plans, an earlier run was
   interrupted: switch to the branch and continue with the first plan not
   marked `[x]`, without planning or writing tests again.
4. **Research** ran during "Discuss". If an answer there raised something
   new to look up, give it to the `researcher` to add to `RESEARCH.md`.
5. **Plan.** Continue the same `planner` (step 2 of the agent) with
   `CONTEXT.md` and `RESEARCH.md`; if it cannot be continued, start it anew
   with both and the phase ID. It writes `phases/<id>/PLAN.md` (plans with
   waves, tasks, sizes and `Reads:`, and the shared "Interfaces") and the
   test map `phases/<id>/TESTS.md`, and returns the waves. Its result is
   what you coordinate with. Record its decisions in DECISIONS.md. Plans it
   marked `[!]` are plans that cannot be finished. For a feedback or
   backlog phase, also give it the path of `references/feedback.md` or
   `references/backlog.md` of this skill; it plans by that file.
6. **The phase folder stays out of git**: `.gitignore` holds
   `.project/phases/` (add the line and commit it if it is missing), so a
   worktree does not contain the folder. Give agents its absolute path in
   this checkout.
7. **Tests first.** Start a `test-writer` per writer the planner named,
   with the phase folder, its test files and the existing test group to
   follow where one exists (from the file names, with Glob); it reads its
   rows in `TESTS.md`, "Interfaces" in `PLAN.md` and the `Reads:` sections
   of their plans. At most as many as `Parallel agents` says run at the
   same time, each owning its
   test files (a shared helper or harness belongs to one of them; the
   others report what they need there); parts of one component run one
   after another in the planner's order. Writers write exactly the rows: a row they think is missing
   or wrong they report, and you decide. They run only their fast tests and
   compile the end-to-end tests.

   Then check coverage: for every row, find its test name in the test files
   (Grep). A row without its test goes back to the writer; finding no test
   at all is a failure, never a pass. Run the new end-to-end tests once with
   the filter of their IDs, and hand a test that fails for the wrong reason
   back. Add the tests the writers listed as only using something removed
   or renamed under `Adjusts:`. Commit all tests together: a worktree
   contains only what is committed.
8. **Implement** wave by wave. Give each plan except `Documentation` to the
   `implementer` with its plan ID, the phase folder and its worktree or
   branch; it reads its entry in `PLAN.md`, its rows of `TESTS.md`, the
   `Reads:` sections, `CONTEXT.md` and `RESEARCH.md` itself, and takes the
   check commands from the project CLAUDE.md.
   At most as many agents as `Parallel agents` says run at the same time,
   counting implementers and reviewers; plans of one wave running together each get their own
   worktree. Two plans with end-to-end tests never run at the same time:
   their runs collide in the real environment. Fixes of blockers and of
   failures at the close go to the `implementer` too. A plan stopped
   `outside the plan` goes to a new `implementer` with the plan ID, the
   same worktree and the reported failure as what to fix; the plan is done
   once its tests pass after that fix.
9. **Done means green, then reviewed.** A plan is done when its own tests,
   the other tests of the packages it changed, the linter on those and the
   build pass (the narrower commands of the project CLAUDE.md). Its
   end-to-end tests run once the fast checks are green, by the
   `implementer`, with the filter of its IDs; check in its result that the
   run is green on the commit it names. Tests of open plans may fail.

   Commit, then run the `code-reviewer` once with the plan ID (or the
   group), the phase folder and the commits, fixes of failures outside the
   plan included. Fix blockers, write
   decisions to "Open decisions", and take backlog items in as
   `references/backlog.md` says: most reviews add none. Then mark the plan
   and its tasks `[x]`. No second review round.
10. **Close.** Merge the plan worktrees. Run the documentation plan: give
    the `doc-writer` the phase ID, the phase folder and the changed files; it
    runs first because the verifier and the `DOC` tests check what it
    writes. Run once yourself each example it reports as refused by a
    permission check, with the access SPEC.md names, correct the document by
    the real output, and name in the report what is refused again. This is
    no way around the refusal: the check decides anew for your call, in
    the user's view. Commit
    the documents. Then
    start the unit suite and the linter over the whole project in the
    background, output to files, with the end-to-end selection of
    `references/e2e.md`. While it runs, run the `verifier` with the phase
    ID, the phase folder and the changed files (at the last phase of a
    milestone, say so: it checks all requirements of the milestone too); it
    only reads code.

    Once the suite has ended, fix its failures and the verifier's blockers
    like plans, then rerun as `references/e2e.md` says ("After a fix").
    Write the verifier's decisions to "Open decisions" and take its backlog
    items in like a review's. For each architecture difference: where a
    decision, a plan or an allowed addition explains the code, update
    ARCHITECTURE.md now; where nothing does and the code breaks a documented
    interface or rule, fix it like a blocker; where it is unclear, write an
    open decision. Handle the `manual` requirements (see below). Merge the
    branch into the base branch and delete it. Read ROADMAP.md and
    STATUS.md again before you change them: `/wcc:change` may have changed
    them while the phase ran. In ROADMAP.md, replace the phase's full entry,
    up to the next line starting with `- [`, with one line: `- [x]
    03 <title> (<requirement IDs>)`. Mark its requirements
    done in "Coverage" of REQUIREMENTS.md. Update STATUS.md; the next
    phase is the first open one in ROADMAP.md as it reads now. If
    "Repository" in SPEC.md names a host, push the base branch to it, and
    nothing else: `main` gets only what `/wcc:release` merges. Do not wait
    for the CI; the next phase reads its result.
11. **Report**, at most ten lines: what runs now, decisions taken (titles),
    the manual checks waiting, with the hint that `/wcc:report` walks the
    user through them, the new open decisions (ID and question) and how many
    are open with `/wcc:change` taking the answers, the backlog hint, and
    the next command.

## Plans that cannot be finished

A plan gets three repair attempts after its first implementation. It stops
at once when a stop condition of the project CLAUDE.md is met. Do not end
the phase then: mark it `[!]` with the reason and what was tried, leave its
branch unmerged, skip the plans that depend on it and finish all others.
Then set `BLOCKED` with the plan, the reason and the exact decision or
action needed, report and stop.

## Shared files and merges

Only this session writes DECISIONS.md, BACKLOG.md, STATUS.md, ROADMAP.md,
REQUIREMENTS.md and the phase folder. The `planner` writes `PLAN.md` and
`TESTS.md` first, the `researcher` writes `RESEARCH.md`; after that you
keep them (check marks, `Adjusts:`, plans for findings). The phase folder
is never committed, and `/wcc:release` deletes it: what has to outlast the
milestone goes into DECISIONS.md, ARCHITECTURE.md or the documentation,
and no committed file names a path inside it. Implementation agents do not edit the
documents under "Documentation" in SPEC.md either. Agents return decisions
and findings and you write them down. When an agent reports an interface
change, update ARCHITECTURE.md before the next plan starts, searching the
whole file for the name. When an agent reports behaviour that contradicts
a `valid` entry of `research/EXPERIMENTS.md`, set that entry to
`superseded` with what was observed instead, so no later phase plans with
it. The git rules for agents are in the project
CLAUDE.md.

Resolve a merge conflict yourself when it is mechanical; otherwise drop the
later plan's branch and redo it on the merged state. A conflict is never a
reason for `BLOCKED`. After a plan's merge, remove its worktree and branch
with `git worktree remove <path>` and `git branch -d <branch>`, never with
`--force` or `-D`. If the worktree is refused as modified although `git
diff` there shows nothing (a stale index entry after a line-ending
change), stage the files it names with `git add` there and try again;
when they still refuse, leave them and name them in the report. Keep the worktree of a plan marked `[!]`. At the start, remove the
same way the worktrees of earlier runs whose branches are merged.

## Manual requirements

The run cannot check `manual` requirements. At the close, write each to
`phases/<id>/CHECKS.md` with a guide the user can follow without knowing the
code, while the code is fresh:

```
## UI-04 <the requirement in one sentence>

- Start: <command from the project CLAUDE.md, URL or window>
- Setup: <data, account, state needed first; what Claude can prepare>
- Steps: 1. <what to click or type> 2. ...
- Expected: <what the user sees when it fits>
- Result: open
```

Check the start command and the steps against what was built. Add one line
per check to "Open manual checks" in STATUS.md: `- UI-04 (03): <requirement>`.

Whether a phase marked `Stops for: manual check` in ROADMAP.md waits
depends on the options of this run:

- `Chain phases: yes` and `Manual checks: at the end` (the defaults): close
  it like any other phase, merge it, record in DECISIONS.md that it was
  closed before its manual check, and go on with the next phase. Its
  checks wait in the list; the milestone ends in `MANUAL_CHECK` with all
  of them open.
- `Manual checks: wait`, or `Chain phases: no`: it stays unchecked and
  unmerged: set `MANUAL_CHECK`, report and stop.

A phase without the mark is closed; its checks wait in the list.

## Open decisions

A finding that would need a change to REQUIREMENTS.md, SPEC.md or
ARCHITECTURE.md, or a wish not taken up yet, is the user's: it goes to "Open
decisions" in STATUS.md, never to the backlog, one question per entry:

```
- Q<n> (<phase and plan, or feedback>): <the question in one sentence>
  - Context: <what was found and where, two or three lines>
  - Options: 1. <option> 2. <option> (two to four)
  - Recommendation: <option>, because <reason>
  - Affects: <requirement IDs, ARCHITECTURE.md sections>
```

Numbers continue from the highest `Q` used, in STATUS.md and DECISIONS.md.
A line `  - In clarification: decisions/<topic>.md` from `/wcc:change` stays
as it is. The entry waits for the next "Discuss" or for `/wcc:change`; until
then the planning blocks every plan that depends on it.

## After the phase

With `Chain phases: no`, a run implements one phase and stops after its
report, also when the next is a feedback phase it just inserted. The next
starts with the user's next `/wcc:phase`, best in a new session. Set
STATUS.md before the report:

- phases of the milestone still open: `IN_PROGRESS`, the next phase under
  "Next".
- the milestone is complete: run all end-to-end tests if they did not run
  at this close (`references/e2e.md`), tag the base branch
  `wcc-milestone-<n>` unless the tag exists, and set `DONE`, or
  `MANUAL_CHECK` if manual checks are open; with open decisions, name
  `/wcc:change` under "Next".
- a plan could not be finished: `BLOCKED`.
- the phase waits for a manual check (only where "Manual requirements"
  says it waits): `MANUAL_CHECK`.

End the report with the next command: `/wcc:phase` in a new session for
`IN_PROGRESS` and `BLOCKED`, `/wcc:report` and then `/wcc:phase` for
`MANUAL_CHECK`, `/wcc:release` and then `/wcc:change` for `DONE`. Never
start an item of "Later" on your own.

With `Chain phases: yes` a run does not stop at `IN_PROGRESS`: keep the
report to a few lines and ask nothing in it; manual checks collected for
the end are named, not offered. Then build the next phase of the milestone
in this session, from "At the start" on, as a new session would. Read the project
files again; what this session remembers of them is from before the
close. Its "Discuss" asks as usual and waits for the answers. The chain
ends where a run ends otherwise: at `BLOCKED`, `MANUAL_CHECK` and `DONE`
(for a phase that stops for a manual check, see "Manual requirements").
The next milestone is the user's to start.
