---
name: phase
description: Internal to wcc - builds exactly one phase of the roadmap test-first and without questions, then returns a short result. /wcc:project starts it in Build, in a process of its own or in its own session; users do not call it. Use it only when asked to build a wcc phase with the wcc phase skill.
user-invocable: false
---

# phase: build one phase

The call: $ARGUMENTS

Build the phase the call names, or the next open one, and nothing after
it. Nobody watches and nobody can be asked: the rules of the project
CLAUDE.md apply strictly, decide and record, block late. What only the
user can decide is written down for them (see "Open decisions") and the
rest is built.

All planning documents live in `.project/`; file names below are relative to
it. `wcc` is a command of this plugin that reads and rewrites these files;
where a step names a `wcc` command, run it instead of reading, counting or
editing by hand. Words used here:

- **milestone**: a version of the project (`## Milestone <n>` in
  ROADMAP.md). It ends with all end-to-end tests and a tag.
- **phase**: one slice of a milestone that runs and can be checked; this
  skill builds one. IDs: `01`, `02`, … for planned phases, `F<n>` for
  feedback phases, `B<n>` for backlog phases, `T<n>` for tooling phases
  (work on the development environment), `N<n>` for need phases (what
  another project needs from this one). Its folder is `phases/<id>/`.
- **plan**: one run of the `implementer`, for one component, inside a phase
  (`03-02`). Plans of the same **wave** do not depend on each other and may
  run at the same time.
- **task**: one step inside a plan, one to three per plan.
- **requirement**: one checkable capability in REQUIREMENTS.md (`AUTH-01`),
  with its test level. **Success criteria**: two to five observable results
  of a phase, in ROADMAP.md.

Everything written to the repository is English, and so is the result this
skill returns at its end: only the session that started the run reads it,
and it reports to the user in their language. The lines you say while you
work are different: the user reads them as they appear, so they are in the language the call names, and English if it names
none.

Read a reference file of this skill only when it applies:
`references/e2e.md` if the project CLAUDE.md has a separate end-to-end
command, `references/backlog.md` for the backlog and `B` phases,
`references/feedback.md` for FEEDBACK.md, `F` phases and findings about the
tests, `references/tooling.md` for `T` phases, `references/needs.md`
for `N` phases.

## The principle

A phase delivers its success criteria and the requirements it covers, and
proves them with the smallest set of tests that does. Plan the tests before
writing them (`TESTS.md`), write exactly those, and check against that plan.
More tests, more hardening and more backlog than the requirements ask for
make every later phase slower and are not a better result.

## Reading

- STATUS.md: the first line, "Current state" and "Open decisions"; the
  rest only when the status needs it.
- ROADMAP.md: the entry of the phase, with `wcc phase-show <id>`, which
  adds its requirements; the section of the current milestone only when
  you need the phases around it.
- `phases/<id>/PLAN.md`: the plan entries and their check marks, when you
  need them; one plan with its rows of `TESTS.md` by `wcc plan show <plan
  ID>`.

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
sentences, details go into the phase folder. "Current state" there says
where the project stands, in its fields and at most a few lines more
(`wcc check` warns above ten); what happened is in the git history.

## Keeping the main session small

Everything that reaches this session is sent again with every later call,
for the hours the phase runs. Build, test and lint output goes to a file
in `phases/<id>/logs/`, written while the command runs and not at its end:
whoever follows the phase tells a long run from a hang by that folder
growing. A command of more than a few minutes is started with `wcc run
<id> <name> -- <command>` (`<name>` one word: `unit`, `lint`, `delivery`,
`e2e`, `ci`), which writes there, waits up to nine minutes and says how the run
ended or that it still runs; `wcc run <id> <name>` waits again. Read the
summary and the failures only. Give agents references, not
copies: the plan ID and the phase folder, not the plan text, the rows or
the sections. Agents return a short result in a fixed form; ask for nothing
more. An agent whose result is empty or only a filler word is asked once
for it, by continuing that agent, before you look at its work yourself:
it still knows what it did. When an agent is "waiting on its own background work", end
the turn without a tool call. Start your own long runs in the background and
wait for their notice. Schedule no wake-up or timer for yourself: every
agent and background run reports when it ends, and a wake-up still pending
keeps this process alive after the phase is done.

## At the start

Run `wcc status`. If FEEDBACK.md exists, record it first
(`references/feedback.md`). Then act on the status:

- `READY` or `IN_PROGRESS`: continue with "Prepare".
- `BLOCKED`: the session that started this run has put the needed decision
  to the user. Turn the plans marked `[!]` whose reason is settled (their
  `Q<n>` is gone from "Open decisions", the approval is in DECISIONS.md,
  the missing tool is there, the action the permission check refused is
  done on the branch) back to `[ ]`, `wcc set-status IN_PROGRESS`,
  and resume. If nothing is settled, return `blocked` with the same reason.
- anything else: there is nothing to build; return `nothing to build`.

### Prepare

Check the working tree with `git status`. Changes to the planning
documents in `.project/` left by another session (FEEDBACK.md aside)
belong to the base branch: commit them there now, before the phase
branches off. Leave any other uncommitted change untouched, never stash or
discard it, and name it in the result.

If "Repository" in SPEC.md names a CI, read the last CI run of the base
branch through its tool, in case the phase before could not wait for it.
The fix of a red run becomes the first plan of this phase.

Run `wcc worktree list`. Remove the worktrees of earlier runs whose
branches are merged with `wcc worktree remove <name>`; what it reports as
left stays and is named in the result.

Pick the phase (step 1 below). If `phases/<id>/PLAN.md` already holds
plans, it was interrupted: skip this and resume. If its branch has commits
but the folder is missing, it was begun in another checkout, and the
folder is not in git: plan it anew on that branch.

Otherwise start the `planner` with the phase ID and the open decisions in
STATUS.md that concern the phase (step 1 of the agent). If it lists
research, start one `researcher` per group in the background, at most
four at a time, each with its group and the file to write: with one group
`phases/<id>/RESEARCH.md`, with several `phases/<id>/research-<n>.md`.
When all are done, join the parts into `RESEARCH.md` with one shell
command, without reading them, and delete them. A group marked
`(experiment)` goes to the `feasibility-checker` instead, with the phase
ID and its group, counted with the researchers; write its result into
`research/EXPERIMENTS.md`, numbered on from `wcc next-id E`, one entry per checked assumption with what is
needed to repeat the check and its marks `tried` and `proposed, not
tried` as they are, and delete `research/experiments/`. Then
continue the planner with `RESEARCH.md` and the new `EXPERIMENTS.md`
entries. Without research, use its first result.

Run the check command of each tool the planner lists. A missing tool is
nothing to install yourself: the plans that need it are marked `[!]` with
the install command, like every plan that cannot be finished.

Take the planner's assumptions and technical choices as they are, without
showing them: write them to `phases/<id>/CONTEXT.md`, one line each that
begins with the component it concerns. An assumption whose later change
costs more than a low price goes to DECISIONS.md as well, one entry with
`Type: assumption` and its cost of change: nobody confirmed it, and the
phase folder does not outlast the milestone. One with a low cost stays
in `CONTEXT.md` alone, where the reviewers of this milestone look; after
the release the code and its tests say it. In step 5, do not record a
decision of the planner that only repeats one of them.

A question the planner returns is one it may not decide. Write it under
"Open decisions" (see there), note it in CONTEXT.md, and the planner marks
the plans that depend on it `[!]` with ` - waits for Q<n>`; everything
else is built.

## Per phase

Whoever started this run follows it through the lines you say. When a
step below is done, and after every wave, say one line that starts with `STEP:` and names in plain words, in that language, what is finished and what comes next, with the numbers
that show progress (`STEP: planned - 6 plans in 3 waves; writing the tests
now`). Between the steps, one short line when something happens that the
user would want to know is enough.


1. **Pick** the first unchecked phase of the current milestone in
   ROADMAP.md (never "Later"), which `wcc status` names as the next
   phase. `wcc set-status IN_PROGRESS`.
2. **Branch** `wcc/phase-<id in lower case>` from `Base branch` in
   STATUS.md, the milestone branch `wcc/milestone-<n>`; if it names none,
   from the current branch, and note that one there. The base branch holds
   only finished phases.
3. **Resume.** If `phases/<id>/PLAN.md` holds plans, an earlier run was
   interrupted: switch to the branch and continue with the first plan not
   marked `[x]`, without planning or writing tests again.
4. **Research** ran during "Prepare".
5. **Plan.** Continue the same `planner` (step 2 of the agent) with
   `CONTEXT.md` and `RESEARCH.md`; if it cannot be continued, start it anew
   with both and the phase ID. It writes `phases/<id>/PLAN.md` (plans with
   waves, tasks, sizes and `Reads:`, and the shared "Interfaces") and the
   test map `phases/<id>/TESTS.md`, and returns the waves. Its result is
   what you coordinate with. Record its decisions as the assumptions
   above: all in `CONTEXT.md`, in DECISIONS.md those that cost more than
   a low price to change. Plans it
   marked `[!]` are plans that cannot be finished; a question it marked
   them with, also one about a success criterion, goes under "Open
   decisions". For a feedback,
   backlog, tooling or need phase, also give it the path of
   `references/feedback.md`, `references/backlog.md`,
   `references/tooling.md` or `references/needs.md` of this skill; it
   plans by that file.
6. **The phase folder stays out of git**: `.gitignore` holds
   `.project/phases/` (add the line and commit it if it is missing), so a
   worktree does not contain the folder. Give agents its absolute path in
   this checkout.
7. **Tests first.** Start a `test-writer` per writer the planner named,
   with the phase folder, its test files and the existing test group to
   follow where one exists (from the file names, with Glob); it reads its
   rows in `TESTS.md`, "Interfaces" in `PLAN.md` and the `Reads:` sections
   of their plans. At most four run at the
   same time, each owning its
   test files. The writer or part the planner named as owning a shared
   helper or harness runs alone first; the others, parts of one component
   included, start together once it has returned, and report what they
   still need there. Writers write exactly the rows: a row they think is missing
   or wrong they report, and you decide. They run only their fast tests and
   compile the end-to-end tests.

   Then check coverage with `wcc tests <id>`, which looks for the test of
   every row in the code. A row without its test goes back to the writer;
   no rows at all is a failure, never a pass. Run the new end-to-end tests once with
   the filter of their IDs, and hand a test that fails for the wrong reason
   back. Add the tests the writers listed as only using something removed
   or renamed under `Adjusts:`. Commit all tests together: a worktree
   contains only what is committed.
8. **Implement** wave by wave. Give each plan except `Documentation` to the
   `implementer` with its plan ID, the phase folder and its worktree; it
   reads its entry in `PLAN.md`, its rows of `TESTS.md`, the
   `Reads:` sections, `CONTEXT.md` and `RESEARCH.md` itself, and takes the
   check commands from the project CLAUDE.md.
   Every plan is built in a worktree of its own, also one that runs alone,
   so the main checkout only ever holds merged work: `wcc worktree add
   <plan ID>` creates it on the plan's branch from what is checked out,
   copies `.env` and the other protected files into it and runs the "Checkout setup" commands of the
   project CLAUDE.md, and prints its path and branch. Nobody makes a
   worktree run by other means, and nobody reads or copies `.env`. If the
   command fails, the plan cannot be finished, with its output as reason.
   At most four agents run at the same time,
   counting implementers and reviewers. Two plans with end-to-end tests never run at the same time:
   their runs collide in the real environment. Fixes of blockers and of
   failures at the close go to the `implementer` too. A plan stopped
   `outside the plan` goes to a new `implementer` with the plan ID, the
   same worktree and the reported failure as what to fix; the plan is done
   once its tests pass after that fix. It gets that one failure: another
   cause that shows up afterwards goes to the next new one, because its
   small context is what it is started for. The `implementer` runs on a smaller
   model than this session. Start that new one, and the one for a plan
   whose repair attempts are used up, with `model: opus`; the plan counts
   as one that cannot be finished only when that run fails too.
9. **Done means green, then reviewed.** A plan is done when its own tests,
   the other tests of the packages it changed, the linter on those and the
   build pass (the narrower commands of the project CLAUDE.md). Its
   end-to-end tests run once the fast checks are green, by the
   `implementer`, with the filter of its IDs; check in its result that the
   run is green on the commit it names. `wcc tests <id> --open` names the
   tests that may still fail because their plan is not ticked; hold the
   reported failures against it instead of keeping a list in the prompts.
   An existing test this plan breaks and a later one repairs is not on
   it: enter it under `Adjusts:` of that later plan, which puts it there,
   or have it repaired now.

   Commit, and look at `wcc folders <plan ID>`: a folder this plan brought
   over the limit is divided, or its new file folded into one that is
   there, by the `implementer` before the review, unless "Folders" in
   ARCHITECTURE.md or the plan says why not. Then run the `code-reviewer` once with the plan ID (or the
   group), the phase folder and the commits, fixes of failures outside the
   plan included, and with what the implementer returned under `Not run:`
   and `Accepted:`. Fix blockers, write
   decisions to "Open decisions", record each wide exception the review
   let pass in DECISIONS.md with what it leaves out, and take backlog items in as
   `references/backlog.md` says: most reviews add none. Then `wcc plan
   tick <plan ID>` marks the plan and its tasks `[x]`. No second review
   round.
10. **Close.** Every plan is merged and its worktree removed (see "Shared
    files and merges"). Run `wcc checkout-setup`, so the main checkout
    has what the merged plans installed or migrated. Where a plan changed
    what creates stored data instead of adding a migration, an
    installation the user set up before has to be set up anew: say so in
    `Built:` with the command, and leave that installation alone. Run the documentation plan: give
    the `doc-writer` the phase ID, the phase folder and the changed files; it
    does not commit, and it
    runs first because the verifier and the `DOC` tests check what it
    writes. Run once yourself each example it reports as refused by a
    permission check, with the access SPEC.md names, correct the document by
    the real output, and name in the report what is refused again. This is
    no way around the refusal: the check decides anew for your call, in
    the user's view. Commit
    the documents. Then
    start the unit suite and the linter over the whole project, each with
    `wcc run <id> <name> --wait-seconds 5 -- <command>` so they run while
    the `verifier` reads. The other checks start once its blockers and the
    failures of the suite are fixed and committed, because each of those
    fixes makes them run again: where
    the project CLAUDE.md names a `Delivery build:`, that command, and the
    end-to-end selection of `references/e2e.md`. Where the project CLAUDE.md names a `CI run:`,
    start that command too, in a checkout as fresh as the hosted one:
    `wcc worktree add <id>-ci`, in that folder `wcc run <id>-ci local
    --wait-seconds 5 -- <command>`, and `wcc worktree remove <id>-ci`
    once it has ended. It runs what the CI will run, in its order. `wcc run` names the commit each run began on and
    says when files were not committed then; such a run does not count, so
    start these runs only when nobody changes the main checkout any more.
    Note for each how long it took: the result names them under `Checks:`. The phase
    is closed only when the full unit suite, the linter, the delivery
    build and the CI run were green on
    the last commit that changed anything outside `.project/`; a run
    before that commit, or of a part, does not stand in for it. While the suite runs, write `wcc phase-show <id>` into `phases/<id>/PHASE.md`
    (the verifier has no shell and reads the roadmap entry and the
    requirements there), and run the `verifier` with the phase
    ID, the phase folder and the changed files (at the last phase of a
    milestone, say so: it checks all requirements of the milestone too); it
    only reads code.

    Once the suite has ended, fix its failures and the verifier's blockers
    like plans, commit, rerun as `references/e2e.md` says ("After a fix"),
    and start the checks that waited.
    Write the verifier's decisions to "Open decisions" and take its backlog
    items in like a review's. For each architecture difference: where a
    decision, a plan or an allowed addition explains the code, update
    ARCHITECTURE.md now; where nothing does and the code breaks a documented
    interface or rule, fix it like a blocker; where it is unclear, write an
    open decision. Handle the `manual` requirements (see below). `wcc
    phase-merge <id>` puts the phase onto the base branch as one commit
    with its title, requirements and plans, and deletes its branch: the
    commits of the plans were for building and reviewing, and the history
    of the project gets one entry per phase. Never merge the branch
    yourself. Where the command says that the base branch has changed in
    the same places, merge the base branch into the phase's branch,
    resolve it there, run the checks again and repeat the command; where
    it says that the content differs from the commit the checks ran on,
    run the unit suite and the linter again on the base branch. Read ROADMAP.md and
    STATUS.md again before you change them: another session may have changed
    them while the phase ran. `wcc phase-done <id> --did "<what the user
    can see or do now, one or two sentences>"`
    replaces the phase's full entry in ROADMAP.md, as it reads now, with
    one line, marks its requirements done in "Coverage" of
    REQUIREMENTS.md and sets "Last done" and "Next" in STATUS.md; the
    rest of STATUS.md you update yourself. If
    "Repository" in SPEC.md names a host, push the base branch to it, and
    nothing else: `main` gets only what Release merges. Only a rule in
    the project CLAUDE.md keeps this push back; a note in STATUS.md or
    from a handover does not, because it is about publishing. Nothing is
    pushed that a check of this close showed red, and no fix of a red
    hosted run before the command of `CI run:` passed on it here: the
    hosted run is the proof, not the place to try. If it names a CI,
    wait for the run of that push with the waiting command of its tool,
    started with `wcc run <id> ci`, for at most thirty
    minutes. A red run is a failure of this phase: fix it like a failure
    of the suite, on the phase's branch created anew from the base branch,
    taken over with `wcc phase-merge <id>` and pushed again,
    and wait for the new run. Where the cause lies outside the project (a
    runner, a download, a service), restart the run once. After that one
    restart, or after the thirty minutes, close all the same and say so
    under `Checks:`; the next phase reads the run.
11. **Return** the result in the form "After the phase" gives.

## Plans that cannot be finished

A plan gets three repair attempts after its first implementation; a
failed run of more than about ten minutes is one of them. It stops
at once when a stop condition of the project CLAUDE.md is met. Do not end
the phase then: mark it `[!]` with the reason and what was tried, leave its
branch unmerged, skip the plans that depend on it and finish all others.
Then set `BLOCKED` with the plan, the reason and the exact decision or
action needed, report and stop. An action the permission check of this
run refused is such a reason: no other way to the same action is tried,
and the reason names the command and the folder.

A plan can need something another project has to provide: a project
SPEC.md names under "References" as one this project builds on lacks an
interface, a hook, a field. That is such a plan: mark it `[!]` with ` -
needs <project>: <what is missing>`, and name it under `Needs:` in the
result, so whoever started the run can have it built there. This phase
writes nothing outside its own repository, does not change the copy of
the other project it has installed, and builds no stand-in for what is
missing.

## Shared files and merges

Only this session writes DECISIONS.md, BACKLOG.md, STATUS.md, ROADMAP.md,
REQUIREMENTS.md and the phase folder. The `planner` writes `PLAN.md` and
`TESTS.md` first, the `researcher` writes `RESEARCH.md`; after that you
keep them (check marks, `Adjusts:`, plans for findings). The phase folder
is never committed, and Release deletes it: what has to outlast the
milestone goes into DECISIONS.md, ARCHITECTURE.md or the documentation,
and no committed file names a path inside it. Implementation agents do not edit the
documents under "Documentation" in SPEC.md either. Agents return decisions
and findings and you write them down: a decision with a low cost of
change as a line in `CONTEXT.md`, any other in DECISIONS.md. When an agent reports an interface
change, update ARCHITECTURE.md before the next plan starts, searching the
whole file for the name. When an agent reports behaviour that contradicts
a `valid` entry of `research/EXPERIMENTS.md`, set that entry to
`superseded` with what was observed instead, so no later phase plans with
it. The git rules for agents are in the project
CLAUDE.md.

The project CLAUDE.md is the user's. One thing in it you correct: a
statement of fact that this phase's own change made wrong, such as the
name of a class or file that moved, a command whose path changed, or the
duration or time limit of a test as the code now has it. Before the
checks of the close, search it for the names the phase removed or
renamed, change those places with the edit tool and nothing beside them,
and name each under `Project rules:` in the result. A rule, a permission
and a limit agreed with the user stay as they are, also when the phase
found them in its way: that is an open decision. No agent edits the file,
and where the permission check refuses the edit, name the line there as
not corrected.

Before a plan is merged, `wcc plan overlap <id>` names the files more
than one plan has changed: git joins such changes without a word where
the lines differ, and each review saw one side. For a file it names with
the plan you merge, read the joined file after the merge and run the
tests of the plans named before the next merge.

Resolve a merge conflict yourself when it is mechanical; otherwise drop the
later plan's branch and redo it on the merged state. A conflict is never a
reason for `BLOCKED`. After a plan's merge, `wcc worktree remove <plan
ID>` removes its worktree and its branch, never by force. If the worktree
is refused as modified although `git diff` there shows nothing (a stale
index entry after a line-ending change), stage the files it names with
`git add` there and try again. What the command reports as left (files
git refuses, files only an administrator can delete) stays: name it under
`Left over:` in the result, and never delete it by other means or with
elevated rights. Keep the worktree of a plan marked `[!]`. Before you
return, run `wcc worktree list`: `Left over:` is what it prints, the
containers and images of the plans' worktrees included, and never what
you remember.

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

What the user has to do on their own installation before a check works (a
migration, a new service, a setting) is part of its `Setup:` line, not a
line of STATUS.md.

A phase never waits for its manual checks: close it and merge it. The
checks wait in the list, and the user is walked through all of them at the
end of the milestone.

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

The number comes from `wcc next-id Q`. A line `  - In clarification:
decisions/<topic>.md` stays as it is. The entry waits for the user's
answer in `/wcc:project`; until then the planning blocks every plan that
depends on it. An answer that reaches you as a message of that
conversation while you build is the user's: record it in DECISIONS.md
with its `Q<n>`, remove the entry, work it into the documents it
affects, and build the plans that waited.

## After the phase

Set the status before returning:

- phases of the milestone still open: stays `IN_PROGRESS`; write the next
  phase under "Next" in STATUS.md.
- the milestone is complete: run all end-to-end tests if they did not run
  at this close (`references/e2e.md`), tag the head of the base branch
  `wcc-milestone-<n>` (`git tag -f`: a phase added after an earlier close
  of the milestone moves the tag along; it is never pushed), and `wcc set-status DONE`, or
  `MANUAL_CHECK` if manual checks are open.
- a plan could not be finished: `wcc set-status BLOCKED`.

Never start the next phase or an item of "Later". Your last
message is this result and nothing else, no summary before it and nothing
after it: the session that reads it writes the summary for the user.

```
PHASE <id>: done | blocked | nothing to build
Status: <the first line of STATUS.md>
Built: <what runs now, one or two lines>
Decisions: <titles of the entries added to DECISIONS.md, or none>
Open decisions: <Q<n> and its question, one per line, or none>
Blocked: <plan, reason and the exact decision or action needed, or none>
Needs: <per plan that waits for another project: the plan, that project as "References" in SPEC.md names it, and what it lacks in one sentence that stands on its own; or none>
Manual checks: <how many this phase added>
Checks: <unit, linter, delivery build, e2e and CI, each with its result and the commit it ran on>
Project rules: <each line of the project CLAUDE.md this phase corrected, old and new in a few words, or could not; or none>
Accepted: <findings of a check taken as none: how many, the file that lists them, and each wide exception; or none>
Not committed: <files left untouched in the working tree, or none>
Left over: <what `wcc worktree list` prints at the end (worktree folders, containers, images) and why each is still there, or none>
```

`Checks:` is one line and says what was really run, so the reader need
not trust a "green": for the unit suite its number of tests, how many of
them were skipped, the result,
the duration of the full run and the short commit, with `(head)` when
nothing but planning documents changed after that commit (`git diff
--quiet <commit> HEAD -- . ':!.project'` says so: the close itself still
commits STATUS.md and ROADMAP.md) and `(behind head)` when anything else
did. The commits of the phase's branch are not in the history after
`wcc phase-merge`; where it says that a check on the branch's last commit
stands for the new one, name the new commit;
the same for the linter, where the project names a `CI run:` for that
run (`ci-local`, with what the hosted run does beyond it, read from the
workflow file each time: the other values of a matrix, such as a second
version of the language, and further jobs) and, where the project has one, the delivery
build (`delivery`; a project that names none has no such entry, and
another build command of the project does not stand in for it); for the end-to-end tests how many of how many
were selected and their result; for the CI `green`, `red` with the job,
`not awaited` with the reason, or `none`. For example: `Checks: unit 1105
green in 11:49 at 9dc1773 (head); linter green at 9dc1773 (head); delivery
green at 9dc1773 (head); e2e 7 of
24 selected, green; CI green`. A check that did not run is named as not
run, and one that skipped, cut off or refused a part nobody decided to
leave out is not green.
