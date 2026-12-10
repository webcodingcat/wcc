# Build: the milestone is built phase by phase

Each phase is built by the `phase` skill of this plugin, without questions.
This session only coordinates: it asks what needs the user before the
first phase, starts one phase after another, and reports. It reads no
plans, no code and no test output; everything it reads is sent again each
time a phase wakes it.

## Before the first phase

The user is here now and not while the phases run.

1. `wcc status`. `BLOCKED`: put the reason and the needed decision to the
   user as one question with the options that fit: approve the action
   (record it in DECISIONS.md with `Type: approval`; it covers only that
   action), decide (work the choice in as `change.md` says), done (for
   what only the user could do: check it is really there), try again with
   a hint, or leave it blocked. `MANUAL_CHECK`: go to Check. `DONE`: go to
   Release. Earlier than `READY`: nothing is approved yet.
2. If the project is not set up (no build and test commands in the project
   CLAUDE.md, or a new machine), run the setup first (`prepare.md`).
3. Ask every entry under "Open decisions" in STATUS.md, except those in
   clarification, each on its own with its options and recommendation, and
   work the answers in as `change.md` says. An entry the user wants to
   think about stays open; the phases build around it.
4. Say in two lines what happens now: which phases are open, that they run
   one after another without questions, that manual checks are collected
   for the end, and that the user can say at any time what they notice.

## Starting a phase

Take the next phase from `wcc status`. How it runs depends on what the
setup found:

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
line `--`, or when nothing happened for twenty minutes, which may be a
hang. Do not wait, poll or read files while it runs: every turn of yours
sends this whole conversation again. A phase takes from half an hour to a
few hours.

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
lines, in their language: what runs now, and what waits for them. Then:

- `IN_PROGRESS`: start the next phase.
- `Open decisions` named in the result, with phases still open: go on;
  they are asked when the milestone is built or when a phase blocks on
  them, unless the user is here and answers now.
- `BLOCKED`: put the decision or action it names to the user, as in
  "Before the first phase". After the answer, continue the same process
  with its context instead of starting anew: `wcc phase-start <id>
  --resume <that session ID> --say "<the answer, and: resume the phase>"`
  with the same model and mode, then wait as before.
- `MANUAL_CHECK` or `DONE`: the milestone is built. Say so, and go to
  Check for the collected manual checks, then to Release.
- the process ended without the fixed result, or with an error: show the last lines of `run-<id>.err` and of `wcc progress <id>`, and ask whether to start
  the phase again; it resumes at its check marks.

Never start an item of "Later" or the next milestone on your own.

## While a phase runs

- The user asks how far it is: `wcc progress`, which names the step, the
  plans done, the agents running and when something last happened.
- The user noticed something in what is built: Check takes it and writes
  it to FEEDBACK.md; the next phase records it at its start.
- The user wants to tell the running phase something now: send it to the
  session `wcc-phase-<id>` with SendMessage, in the user's words, in
  English. It reads the message at its next step.
- The user wants to stop: `wcc phase-stop <id>`. The phase resumes at
  its check marks when it is started again.
- The context reminder names the upper level: go on. If it comes between
  two phases, hand over as the project skill says and let the new session
  start the next phase.
- `wcc progress --wait` returned that the phase may hang: show its lines
  and ask whether to stop it or to leave it; if it is left, wait again.
