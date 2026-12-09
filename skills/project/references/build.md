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

**In a process of its own**, when `claude auth status` reports a login.
Start it as a background command of this session, so its end wakes you
once:

```
claude -p "Build phase <id> of this project with the wcc phase skill." \
  --name wcc-phase-<id> --permission-mode <the mode of this session> \
  --model <model> \
  --output-format stream-json --verbose < /dev/null \
  > .project/phases/run-<id>.jsonl 2> .project/phases/run-<id>.err
```

`<model>` is the model of this session, but never one above Opus: a
session on a larger model starts the phase with `opus`. Building needs
less than planning, and the larger model reaches the user's limits
sooner. Without `--model` the process would take the default of the
command line. Add `--plugin-dir <path>` when this plugin was loaded that way; the path is
two folders above this skill folder. Create `.project/phases/` first if it
is missing. A phase takes from half an hour to a few hours.

The file `run-<id>.jsonl` is the running record of the phase; `wcc progress`
reads it, you never do. Right after the phase, start `wcc progress <id>
--wait` as a second background command and end your turn. It returns when
the phase reached its next step, when it ended, or when nothing happened
for twenty minutes. Each time it returns, tell the user its lines in one
or two sentences in their language, and start it again unless the phase
ended; a phase that "may hang" is the user's to stop or leave. Tell
the user once how to watch it live in a terminal of their own, with the
full command to paste: `wcc` is on the path only inside Claude Code, so
give `<plugin folder>/bin/wcc --project <project folder> progress
--follow` with both paths filled in. If the user finds the messages too many, stop starting it;
the end of the phase still wakes you.

**In this session**, when there is no `claude` command or no login: build
the phase yourself with the `phase` skill, then the next. This works and
makes this session grow; say so once, with how to change it (`claude`, then
`/login`, in a terminal).

## When a phase ends

`wcc progress <id> --result` prints the fixed result of the phase skill
and the session ID of its process; then run `wcc status`. Report to the user in two or three
lines, in their language: what runs now, and what waits for them. Then:

- `IN_PROGRESS`: start the next phase.
- `Open decisions` named in the result, with phases still open: go on;
  they are asked when the milestone is built or when a phase blocks on
  them, unless the user is here and answers now.
- `BLOCKED`: put the decision or action it names to the user, as in
  "Before the first phase". After the answer, continue the same process
  with its context instead of starting anew: `claude -p --resume
  <that session ID> "<the answer, and: resume the phase>"` with the same
  options, appending to the same files with `>>`.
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
- The user wants to stop: end the background command. The phase resumes at
  its check marks when it is started again.
- The context reminder names the upper level: go on. If it comes between
  two phases, hand over as the project skill says and let the new session
  start the next phase.
