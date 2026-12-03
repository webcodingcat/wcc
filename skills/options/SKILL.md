---
name: options
description: Show and change the options of a wcc project - whether a phase takes the planner's assumptions without waiting, whether lists show the technical choices, how many agents run at the same time, whether phases follow each other in one session, and whether manual checks then wait until the end. Use this whenever the user says "options", "settings", "configure wcc", "accept the assumptions automatically", "show the technical details", "run more agents in parallel", "run fewer agents" or "run the phases one after another".
---

# options: how wcc runs in this project

Arguments: $ARGUMENTS

Talk to the user in the language they have configured (the `language`
setting or their own CLAUDE.md), otherwise in the language they write in. A
call without text carries no language: then use the configured one, or the
language of the conversation so far, never the language of this skill,
which is English. Offer the options and their values in the user's
language; the lines in the file stay as written here.

All planning documents live in `.project/`. If that folder does not exist,
say that the project has not been started and that `/wcc:idea` begins it.

The options say how wcc runs in this project. They live in
`.project/OPTIONS.md`, one line each, and are committed, so they hold for
everyone who works on the project. A missing file or line means the
default.

| Line | Values | Default | What it does |
|------|--------|---------|--------------|
| `Accept assumptions:` | `yes`, `no` | `no` | `yes`: a phase shows the planner's assumptions and takes them without waiting for a reply. Its questions still wait for an answer. |
| `Hide technical choices:` | `yes`, `no` | `yes` | `no`: lists to confirm also show the choices only a developer would weigh, as a block of their own. They are recorded either way. |
| `Parallel agents:` | `1` to `4` | `2` | How many agents a phase runs at the same time. Plans with end-to-end tests run one at a time whatever it says. |
| `Chain phases:` | `yes`, `no` | `no` | `yes`: after a phase, `/wcc:phase` goes on with the next one of the milestone in the same session until something waits for the user. |
| `Manual checks:` | `wait`, `at the end` | `wait` | Only while phases are chained. `at the end`: a phase that would wait for a manual check is closed without it, the chain goes on, and all manual checks wait at the end of the milestone. |

## Showing

Read `OPTIONS.md` if it exists. Show the options as a short list in plain
words, each with its current value and whether that is the default,
`Manual checks` as part of `Chain phases`. Say that `/wcc:phase` takes
`accept`, `technical`, `parallel <n>`, `chain`, `wait for manual checks`
and `manual checks at the end` for a single run. Without arguments, ask which to change; with nothing to
change, stop.

## Changing

Take the changes from the arguments or the answer, in the user's words
("accept the assumptions", "three agents", "back to the defaults"). Refuse a
value outside the table and name the allowed ones.

Say once, when it is turned on, what an option costs:

- `Accept assumptions: yes`: nobody reads the assumptions before the phase
  builds on them; they stay in `phases/<id>/CONTEXT.md`.
- `Parallel agents:` above `2`: more runs at once on the machine and
  against the usage limit, with more worktrees to merge.
- `Chain phases: yes`: one session carries every phase it has run, so each
  phase costs more than in a session of its own. The chain stops at a
  question of "Discuss", at `MANUAL_CHECK`, at `BLOCKED` and at the end of
  the milestone; with `Accept assumptions: no` it waits at the start of
  every phase.
- `Manual checks: at the end`: later phases build on what nobody has
  looked at; a check that fails then becomes a feedback phase, and what
  was built on top may have to change with it.

Write `OPTIONS.md` with all five lines, in the order of the table, so the
file shows every option:

```
# Options

How wcc runs in this project. `/wcc:options` changes them; a missing line
means the default.

- Accept assumptions: no
- Hide technical choices: yes
- Parallel agents: 2
- Chain phases: no
- Manual checks: wait
```

If the folder is a git repository, commit `OPTIONS.md` alone, staged by
name, on the current branch.

Confirm in one line per changed option. A change holds from the next
`/wcc:phase`; a phase that is running keeps what it read at its start.
