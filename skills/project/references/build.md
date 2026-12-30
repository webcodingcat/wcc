# Build: the milestone is built phase by phase

Each phase is built by the `phase` skill of this plugin, without questions.
This session only coordinates: it asks what needs the user before the
first phase, starts one phase after another, and reports. It reads no
plans, no code and no test output; everything it reads is sent again each
time a phase wakes it. It runs no test suite, build or other long command
of its own beside a phase: that competes with the phase for the same
machine and environment.

## Before the first phase

The user is here now and not while the phases run.

1. `wcc status`. `BLOCKED`: put the reason and the needed decision to the
   user as one question with the options that fit: approve the action
   (record it in DECISIONS.md with `Type: approval`; it covers only that
   action; where the permission check of the phase's run refused it,
   that check does not see the approval and would refuse again, so show
   the user exactly what would be done and where, do it yourself on
   their yes on the phase's branch, commit it there, and say on the
   resume that it is done), decide (work the choice in as `change.md` says), done (for
   what only the user could do: check it is really there), try again with
   a hint, or leave it blocked. `MANUAL_CHECK`: go to Check. `DONE`: go to
   Release. Earlier than `READY`: nothing is approved yet.
2. If the project is not set up (no build and test commands in the project
   CLAUDE.md, or a new machine), run the setup first (`prepare.md`). If
   `wcc status` says the worktrees are not proven in this checkout, run
   that step of the setup. If it names worktrees left over, show the
   folder and its size and ask whether the user deletes it; never delete
   it with elevated rights yourself.
3. Ask every entry under "Open decisions" in STATUS.md, except those in
   clarification, each on its own with its options and recommendation, and
   work the answers in as `change.md` says. An entry the user wants to
   think about stays open; the phases build around it.
4. Say in two lines what happens now: which phases are open, that they run
   one after another without questions, that manual checks are collected
   for the end, and that the user can say at any time what they notice.

## Starting a phase

Take the next phase from `wcc status`. If it prints `Next phase waits:`,
the phase builds on phases of another project that are open there: do not
start it. Tell the user which phases of which project it waits for and
ask one question: build them there first, or leave it. On a yes, and if
that project is set up and `READY` or `IN_PROGRESS`, start its phases up
to the last one waited for like any phase, with `--project <its folder>`,
one after another, and report each; then go on here. Otherwise say what
that project needs first. Where another phase should come first, move
the entries in ROADMAP.md into that order, commit, and take the next
phase from `wcc status` again: the roadmap is what the tool and the next
session read. How a phase runs depends on what the setup
found:

**In a process of its own**, when `claude auth status` reports a login:

```
wcc phase-start <id> --model <model> --permission-mode <the mode of this session> \
  --language <the language you talk to the user in>
```

It starts the process and returns at once. `<model>` is the model of this
session, but never one above Opus: a session on a larger model starts the
phase with `opus`. Building needs less than planning, and the larger model
reaches the user's limits sooner.

Then start `wcc progress <id> --wait` as a background command, with a
description in the user's language that names the phase ("Phase 01:
progress"), and end your turn. While it runs it prints each step of the
phase, each agent that starts and ends, and the plans done; the app shows
the output of a running background command, so the user reads along there
without you. Say once where to look: in the desktop app the running
command under your message; in a terminal, where the output does not show
by itself, the list of background tasks, in which the user selects the
command (arrow down, then Enter). It returns once: when the phase
ended, with its fixed result and the session ID of its process after the
line `--`, or when the phase showed no sign of work for the project's
quiet limit (twenty minutes unless the project CLAUDE.md names another):
no line, no output of a long run, no processor time. That may be a hang. Do not wait, poll or read files while it runs: every turn of yours
sends this whole conversation again.

In a second terminal the same lines come from `wcc progress --follow`. `wcc` is on
the path only inside Claude Code; a user who asks for it gets `<plugin
folder>/bin/wcc --project <project folder> progress --follow` with both
paths filled in (the plugin folder is two folders above this skill folder).

**In this session**, when there is no `claude` command or no login: build
the phase yourself with the `phase` skill, then the next. This works and
makes this session grow; say so once, with how to change it (`claude`, then
`/login`, in a terminal).

## When a phase ends

The last lines `wcc progress <id> --wait` printed, after `--`, hold the
fixed result of the phase skill and the session ID of its process; read
only those, and run `wcc status`. Report to the user in two or three
lines, in their language: what runs now, and what waits for them. The
line `Checks:` says what was really run: a phase whose line names a check
as behind head, red, or not run is not reported as green; say which check
and why. `Accepted:` names findings of a check the phase took as none:
pass the number and the wide exceptions on. A CI run not awaited because only planning documents changed
after a green one counts as green. `Project rules:` names lines of the
project CLAUDE.md the phase corrected: pass them on in one sentence, because
the file is the user's. `Left over:` names folders the user has to delete. Then:

- `IN_PROGRESS`: start the next phase.
- `Open decisions` named in the result, with phases still open: go on;
  they are asked when the milestone is built or when a phase blocks on
  them, unless the user is here and answers now.
- `BLOCKED`: put the decision or action it names to the user, as in
  "Before the first phase". After the answer, continue the same process
  with its context instead of starting anew: `wcc phase-start <id>
  --resume <that session ID> --say "<the answer, and: resume the phase>"`
  with the same model and mode, then wait as before.
- `BLOCKED` with a line `Needs:` in the result: the phase waits for
  another project, not for the user. See "A phase needs another
  project" before anything is asked.
- `MANUAL_CHECK` or `DONE`: the milestone is built. Say so, and go to
  Check for the collected manual checks, then to Release.

- the process ended without the fixed result, or with an error: show the last lines of `run-<id>.err` and of `wcc progress <id>`, and ask whether to start
  the phase again; it resumes at its check marks.

In a workspace run `wcc workspace tidy` first: it shortens the lines of
"In flight" that both projects have built to one line per pair of
projects saying what is used and not released. `wcc status` then prints
lines `In flight:`. One that says the
phase just closed is done means a phase of another project can be built
now: name the project and the phase in the report. When the milestone is
built and a line says this project still waits for phases of another,
say that too, with the project and its phases.

If `Checks:` gives more than five minutes for the full fast run, say so
in the report, with the duration, and offer a tooling phase that shortens
it (`change.md`). This is an offer, never a question that waits: start
the next phase in the same turn. Note the duration as `- Fast tests:
<duration>` under "Current state" in STATUS.md and say it again only when
it has grown by half since that note.

A line `Tidy:`, `Large:` or `Structure:` of `wcc status` is said in the report as
"At the start of every call" in the skill says, as an offer like the one
above; what the user agrees to is done between two phases.

Never start an item of "Later" or the next milestone on your own.

## A phase needs another project

`Needs:` names a plan, a project and what that project lacks. `wcc
workspace` lists the projects next to this one, each with its folder,
state and repository; it works from the folder of a project as from the
workspace above it.

**The project is there** (its folder or repository matches the name):
have it built there, without asking, because the user may be away:

1. If a phase of that project is running, wait for it first (`wcc
   --project <its folder> progress --wait`). If that project is not set
   up, is `BLOCKED`, or is earlier than `READY`, it cannot build now:
   report as below and go on with what else is open.
2. `wcc --project <its folder> insert-phase N "Need of <this project>:
   <short title>"` puts a need phase before its next phase that has not
   started and prints the ID. Write `phases/N<n>/PLAN.md` there with the
   heading `# Phase N<n>: <title>` and the section "Items": one item per
   need, in the words of the result, with this project and the plan that
   waits. If its status is `DONE`, `wcc --project <its folder>
   set-status READY`. Write nothing else in that project; its own phase
   decides what the need means for it.
3. Add a line to "In flight" in WORKSPACE.md: `- <this project> <plan>:
   needs <what> from <project> (phase N<n> there)`.
4. Start that phase like any phase, with `--project <its folder>`, and
   wait for it.
5. Its result says per item what can be used now, or that it became an
   open decision there. For what was built: continue the waiting phase
   here with `wcc phase-start <id> --resume <its session ID> --say
   "<project> now provides <what, as its result names it>, on its branch
   <base branch>: bring your copy of it up to date as SPEC.md says, turn
   the plan back to open and resume"`, and replace the line in "In
   flight" by `- <this project>: uses what phase N<n> added to <project>,
   not released there yet`: the version this
   project accepts in its manifest is older than what it now uses. For what became a decision: the plan here stays blocked;
   the question waits in that project, and the user is told once, in the
   report, where it waits.

Then go on: the other project's own phases are not started on account of
this, only its need phase.

**The project is not there** (no workspace, or it is not checked out
next to this one): nothing can be built for it from here. Report the
phase as blocked with what the other project lacks, in the user's words,
and that it resumes when that project provides it; go on with the phases
that do not depend on it, if there are any.

## While a phase runs

- The user asks how far it is: `wcc progress`, which names the step, the
  plans done, each agent and long command running with its last step,
  the long runs of each plan with how they ended and the last line of
  the one going, and when something last happened. Answer from that;
  the phase's logs and worktrees are not yours to read.
- The user noticed something in what is built: Check takes it and writes
  it to FEEDBACK.md; the next phase records it at its start.
- The user wants to tell the running phase something now: send it to the
  session `wcc-phase-<id>` with SendMessage, in the user's words, in
  English. It reads the message at its next step.
- The user wants to stop: `wcc phase-stop <id>`, which also ends what
  the agents of the phase started, its long runs and the containers of
  its plans, and prints what is left; pass that on. The phase resumes at
  its check marks when it is started again.
- The user wants a phase that is not merged gone: `wcc phase-drop <id>`
  says what it would remove (worktrees, branches, the phase folder), and
  with `--yes`, on the user's word, removes it and prints what it could
  not. Report by that output, never from memory. It leaves the documents
  as they are: what becomes of the phase's requirements and its roadmap
  entry is a change (`change.md`).
- The user wants something larger than a question: a new feature, a
  change to the documents, a discussion with several rounds. It gets a
  session of its own, because this one is woken after every phase and
  must stay small: start one in this folder (`mcp__ccd_session__start_session`,
  fresh context, `use_worktree: false`) with `/wcc:project`, the wish in
  the user's words, and the note that phase `<id>` is running in a
  process of its own, so the session works the result into the documents
  and commits it, and starts no phase. Detach it right away
  (`mcp__ccd_session_mgmt__detach_session`) and tell the user where the
  conversation goes on; `wcc status` shows you what it changed. Without
  a session tool, ask the user to open a session and type `/wcc:project`
  with the wish.
- The context reminder names the upper level: nothing stops. As long as
  the user writes nothing, go on from phase to phase as before. From the
  user's next message on, a fresh session is offered, see below.
- `wcc progress --wait` returned `over the plan limit`: the phase goes
  on, and an agent of it has worked longer than a plan should. The lines
  `Runs:` say how its long runs went. If one plan has three or more
  failed runs, or the same run failed twice in a row with nothing passed
  between, tell the phase (SendMessage, as above) to end that plan as
  one that cannot be finished, with what it knows, and to finish the
  rest; otherwise leave it. If the user is there, say in two lines what
  is going on. Then wait again; the limit speaks once per span.
- `wcc progress --wait` returned that the phase may hang: show its lines
  and ask whether to stop it or to leave it; if it is left, wait again.

## Handing over while coordinating

Above the upper level of the context reminder, every message of the user
is answered as usual, and its first paragraph says: this conversation has
grown to about <size> tokens, every turn sends all of it again, and a
fresh session can take over the coordination; with the card below it does,
without it this session goes on. In the same turn:

1. Write HANDOVER.md: the mode Build, the phase that runs with its ID,
   the model, permission mode and language it was started with, what the
   user said that is not recorded yet, and that the new session waits
   for the running phase with `wcc progress <id> --wait` instead of
   starting one.
2. Offer the new session as a card the user starts, never one that
   starts by itself (`mcp__ccd_session__start_session` with `initiation:
   "own_initiative"`, fresh context, `use_worktree: false`, first message
   `/wcc:project`). Without a session tool, say what to open and type.
3. Keep waiting for the phase.

The new session deletes HANDOVER.md when it has read it, and that is the
signal. Whenever you are woken afterwards, look at `wcc status` first:

- no handover is waiting: another session coordinates now. Stop your
  background `wcc progress --wait`, detach the session if you started it,
  say in one line that the new session has taken over, and do nothing
  more in this project.
- the handover still waits: the user did not take the card. Go on as
  before, keep HANDOVER.md current after each phase, and offer the card
  again only when the user writes again.
