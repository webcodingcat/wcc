<div align="center">

# wcc

**From a raw idea to tested code, in one conversation.**

A [Claude Code](https://claude.com/claude-code) plugin that works your idea
out with you, agrees on what is built and how it is tested, and builds the
project test-first, without asking you anything while it builds.

[![Version](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fwebcodingcat%2Fwcc%2Fmain%2F.claude-plugin%2Fplugin.json&query=%24.version&label=version&color=blue)](.claude-plugin/plugin.json)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-D97757)](https://claude.com/claude-code)

[How it works](#how-it-works) ·
[Install](#install) ·
[Quick start](#quick-start) ·
[The modes](#the-modes) ·
[While it builds](#while-it-builds)

</div>

---

You describe what you want. Claude works the idea out with you, proposes
the technology and checks it, shows you what it would build and how each
part is tested, and takes your objections until the plan is yours. Then it
builds the project phase by phase: tests first, reviewed, without asking
you anything. There is one command, `/wcc:project`, for all of it.

## How it works

```
/wcc:project <your idea>
```

The conversation moves between six modes. Claude names the mode whenever it
changes, and it changes whenever the work needs it: an objection to the
design that is really about the idea leads back to the idea.

| Mode | What happens | Result |
|------|--------------|--------|
| Problem | You and Claude work out what the project is for: goals, non-goals, where it should grow, how you will know it is done. Claude brings in ideas and gaps you did not name. | `IDEA.md`, your document |
| Design | Claude researches the stack and presents a draft: components, the requirements with how each is checked and what that costs, the phases. You object, it changes. | drafts of the planning documents |
| Elaboration | Claude finishes the documents, tries the riskiest assumptions out, has them reviewed, and presents once more what will be built. You approve. | `REQUIREMENTS`, `SPEC`, `ARCHITECTURE`, `ROADMAP` |
| Build | The milestone is built phase by phase, each phase in a Claude process of its own, without questions. | tested code on the milestone's branch |
| Check | Claude walks you through what only a person can judge, and takes what you noticed: a bug becomes a fix with a failing test first, a wish goes into the documents. | fixes, or parked findings |
| Release | The finished milestone is merged into `main` and, if you said so, published. | a version |

Three rules hold in every mode:

- **Claude looks things up before it asks.** What the folder, the
  documents, the code or current documentation can answer is not a
  question for you.
- **A turn ends on a decision that is yours**, never on "shall I go on?".
  Every question comes with options and a recommendation.
- **Everything settled is written down at once**, in `.project/`, so a new
  session, or a compaction of this one, loses nothing.

Type `/wcc:project` without anything to see where the project stands and
what waits for you.

## Words

| Word | Meaning |
|------|---------|
| Milestone | A version of the project, built on its own branch and merged into `main` by the release. |
| Phase | A slice of a milestone that runs and can be checked. |
| Requirement | One checkable capability, with an ID such as `AUTH-03` and the way it is checked. |
| Success criteria | Two to five results of a phase you can observe. |

## Requirements

- [Claude Code](https://claude.com/claude-code), in the desktop app or in
  the terminal. For Build to run every phase in a process of its own, the
  `claude` command must be installed and logged in (`claude`, then
  `/login`); without it the phases are built in your session one after
  another, which works and makes that session long.
- Python 3.9 or newer on the PATH. wcc's own tool, which reads and checks
  the planning documents, is written in it.
- git, and whatever tools your project's stack needs. The setup tells you
  what is missing; it does not install system software itself.

## Install

In Claude Code:

```
/plugin marketplace add webcodingcat/wcc
/plugin install wcc@webcodingcat
```

Update later with `/plugin marketplace update webcodingcat`; the next
`/wcc:project` in a project brings its files up to date by itself.

Or try it from a local copy:

```
claude --plugin-dir /path/to/wcc
```

## Quick start

1. Open an empty folder in Claude Code and type `/wcc:project` followed by
   your idea in a sentence or two.
2. Answer, object, decide, until Claude presents what will be built and
   you approve it.
3. Claude checks your machine and sets the project up; install what it
   names.
4. Say "build". Leave it alone until the milestone is finished.
5. Go through the manual checks with Claude, then release.

### A project that already exists

Type `/wcc:project` in its folder. Claude reads the repository and writes
the planning documents for what is there, without rebuilding anything:
what the project is for, its parts, and one line per thing it promises,
each with the test that proves it or "no test". You say whether that
fits, whether the missing tests should be added, and whether you want to
answer what the code could not tell. Your next wish is then planned and
built like in any wcc project.

### Several projects that belong together

If a product lives in several repositories (a core and its modules), put
them into one folder and type `/wcc:project` there. That folder becomes a
workspace: Claude shows where each project stands and takes every wish to
the project it concerns; the planning stays in each repository. When a
phase of one project finds that another lacks something, it is built
there first, by itself, and the phase goes on. What only adds to the
other project is built without asking and recorded; what would change
something that exists there waits for your decision.

## The modes

### Problem

Claude asks only what you can answer, with two to four options, a
recommendation, "I don't know" (it takes the recommendation and records an
assumption) and "I need more details" (the question moves to a session of
its own in the desktop app, and the conversation goes on with the rest).
If you cannot answer because you have never seen the thing, most often a
game or an interface, it offers a throwaway prototype first. Before it
leaves the mode, an agent tries to sketch an architecture from `IDEA.md`
alone and lists what it had to guess.

### Design

The draft is short enough to read in two minutes and holds everything you
might object to: a requirement that is missing or not what you meant, a
check that is too costly or too weak, a phase order that delivers the wrong
thing first, a way of building that is more complicated than it has to be.
Each requirement is checked in the cheapest way that proves it: in code
(seconds), against the real environment or a browser (minutes), by the
tests around it, or by you.

### Elaboration

After your approval nobody is asked until the milestone is built, so this
is where the decisions with high consequences are settled: data schema,
file formats, public interfaces, authentication.

### Build

Each phase plans its tests before writing them, has them written by an
agent that does not see the implementation, implements in small plans with
up to four agents at the same time, reviews every plan and checks the phase
as a whole against its success criteria. Every plan is built in a
working copy of its own under `.claude/worktrees/`, which the setup has
tried out with you once; your checkout only ever holds finished work. A
phase closes when its checks are green on its last commit, the CI
included where there is one, and its report says what was run on which
commit. What a phase has to assume it
records in `DECISIONS.md` with the cost of changing it later; what only you
can decide it writes down as an open decision and builds around it.

### Check and Release

Manual checks are collected for the end of the milestone. Claude prepares
what it can for each, says what should happen, and saves each answer at
once. The release deletes the working folders of the phases, merges the
milestone into `main` and publishes the version if the spec says how; it
asks once before it does.

## While it builds

Your session starts each phase and reports in two or three lines when one
is done; in between it costs nothing. Meanwhile you can:

- watch the phase work, line by line: the running background command
  under the session's message prints each step, each agent and the plans
  done, and every ten minutes what each running agent or long command is
  doing; `wcc progress --follow` shows the same in a terminal. A phase
  counts as hanging only when it says nothing, its long runs write
  nothing and its programs use no processor. Long runs are named with
  their number and how the earlier ones ended, and when one plan works
  longer than ninety minutes your session looks at it and ends a plan
  that turns in circles
- stop it, which also ends its long runs and the containers of its
  plans, or have a phase that is not merged removed again
- ask how far it is
- say what you noticed in what is already built; the next phase picks it
  up
- tell the running phase something, or stop it; it resumes where its plan
  is checked off
- ask for something larger, a new feature or a change of plan: it gets a
  session of its own, and the building goes on
- have the way the project is built and tested improved (tests that take
  too long, a flaky check): that becomes a tooling phase, built like any
  other

In every wcc project the plugin reminds a session whose context has grown
large to write everything down, and a long conversation hands over to a
fresh session by itself. While a milestone is being built nothing stops
for that: the session goes on from phase to phase, and when you next
write, it offers a fresh session you can start with one click. After a compaction the session is told to read the
project files again.

## What wcc puts in your project

- `CLAUDE.md` in the project root: the rules every Claude session in the
  project follows, the commands that make a fresh checkout run, and the
  build and test commands.
- `.claude/settings.json` with a rule that keeps every agent from reading
  `.env`, and `.claude/worktrees/`, not committed, where plans are built.
- `.project/`, a hidden folder with the planning documents. `IDEA.md` is
  yours; `REQUIREMENTS.md`, `SPEC.md`, `ARCHITECTURE.md`, `ROADMAP.md` and
  `UI-SPEC.md` describe the plan; `STATUS.md`, `DECISIONS.md` and
  `BACKLOG.md` track the state, the open decisions, every decision taken
  without you, and the parked findings. Finished phases shrink to a line, and worked-off backlog items and
  revoked decisions are deleted; the git history keeps them. `research/` holds what
  the feasibility check found, `decisions/` the results of clarification
  sessions, and `phases/<id>/` everything of one phase: its assumptions, its plans, its test map, its research and its manual checks. The
  phase folders are not committed, and the release deletes them. You
  only need `IDEA.md`, `STATUS.md` and, now and then, `DECISIONS.md`.

The planning documents are not your project's documentation. If you asked
for user or developer documentation, the spec lists those documents with
their paths outside `.project/`, and every phase brings them up to date.

## Language

The plugin does not set the language of the conversation: Claude talks to
you in the language you write in or have configured. Everything it writes to
the repository is English, the planning documents included, so other people
can work on the project.

## Status of the plugin

Work in progress. `CLAUDE.md` in this repository is for developing the
plugin: it explains the design behind the workflow, where to change what,
and the open points.

## License

[MIT](LICENSE)
