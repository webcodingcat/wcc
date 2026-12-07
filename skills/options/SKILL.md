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
| `Accept assumptions:` | `yes`, `no` | `yes` | `yes`: a phase shows the planner's assumptions and takes them without waiting for a reply. Its questions still wait for an answer. `no`: it waits for the user to confirm or correct the list. |
| `Hide technical choices:` | `yes`, `no` | `yes` | `no`: lists to confirm also show the choices only a developer would weigh, as a block of their own. They are recorded either way. |
| `Parallel agents:` | `1` to `4` | `4` | How many agents a phase runs at the same time. Plans with end-to-end tests run one at a time whatever it says. |
| `Chain phases:` | `yes`, `no` | `yes` | `yes`: after a phase, `/wcc:phase` goes on with the next one of the milestone in the same session until something waits for the user. `no`: every `/wcc:phase` builds one phase and stops. |
| `Manual checks:` | `wait`, `at the end` | `at the end` | Only while phases are chained. `at the end`: a phase that would wait for a manual check is closed without it, the chain goes on, and all manual checks wait at the end of the milestone. `wait`: the chain stops at that phase until the check is done. |

## Showing

Read `OPTIONS.md` if it exists. Without arguments, put the options to the
user as question cards with AskUserQuestion, one question per option: the
question says in plain words what the option decides, its values are the
choices, each with one line on what it means, the current value first and
marked as current, the default marked as default. Ask
`Accept assumptions`, `Hide technical choices`, `Parallel agents` and
`Chain phases` in one call, and `Manual checks` after it only if
`Chain phases` is `yes` then. Keeping the current value changes nothing.
Without menus, show the same as a numbered list and take the answer in
text.

With arguments, change what they say and ask nothing.

Afterwards say in one line that `/wcc:phase` takes `accept`, `confirm`,
`technical`, `parallel <n>`, `chain`, `single`, `wait for manual checks`
and `manual checks at the end` for a single run.

## Changing

Take the changes from the arguments or the answers, in the user's words
("accept the assumptions", "three agents", "back to the defaults"). Refuse a
value outside the table and name the allowed ones. If nothing changed,
say so and write nothing.

Say once, when the user sets one of these values, what it costs:

- `Accept assumptions: yes`: nobody reads the assumptions before the phase
  builds on them; they are recorded in DECISIONS.md.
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

- Accept assumptions: yes
- Hide technical choices: yes
- Parallel agents: 4
- Chain phases: yes
- Manual checks: at the end
```

If the folder is a git repository, commit `OPTIONS.md` alone, staged by
name, on the current branch.

Confirm in one line per changed option. A change holds from the next
`/wcc:phase`; a phase that is running keeps what it read at its start.
