# wcc: development notes for Claude Code

This repository is a plugin for Claude Code. It takes a project from a raw
idea to tested code, phase by phase. This file is for whoever develops the
plugin: what it is for, how it is built, and why the rules are as they are,
so changes do not break the workflow by accident. The README is for the
people who use it.

## Words

The words wcc uses:

| Word | Meaning |
|------|---------|
| Milestone | A version of the project (`## Milestone <n>` in ROADMAP.md), built on the branch `wcc/milestone-<n>`. Ends with all end-to-end tests and the tag `wcc-milestone-<n>`; Release merges it into `main`. |
| Phase | A slice of a milestone that runs and can be checked; the internal skill `phase` builds one. IDs `01`, `02`, …, `F<n>` for feedback, `B<n>` for backlog, `T<n>` for tooling phases (work on the development environment), `N<n>` for need phases (what another project needs). Folder `phases/<id>/`, not in git; branch `wcc/phase-<id>`. |
| Plan | One run of the `implementer` for one component inside a phase (`03-02`), one to three tasks, a wave, a size. |
| Task | A step inside a plan. |
| Wave | Plans without dependencies on each other; at most four agents run at the same time. |
| Mode | The part of the conversation `/wcc:project` is in: Problem, Design, Elaboration, Build, Check, Release. A hint, not a gate. |
| Requirement | One checkable capability in REQUIREMENTS.md (`AUTH-03`) with its test level. |
| Success criteria | Two to five observable results of a phase in ROADMAP.md. |
| Test map | `TESTS.md` of a phase: one row per promise of a requirement. |
| Workspace | A plain folder whose subfolders are projects, marked by `WORKSPACE.md`. Nothing is planned there. |

## Language

- Everything in this repository is English: this file, skills, agents,
  README and the templates in `skills/*/assets/`.
- The plugin does not set a conversation language. Claude talks to everyone
  in the language they write in or have configured; a rule in a project
  would force one on everyone who clones it. Because a skill called without
  text carries no language and the English skill text would pull the answer
  into English, every skill says to use the configured language first, and
  quoted answer options are offered in the user's language. Results of
  agents and messages from other sessions arrive as messages in English;
  in the reference project's seventh phase the main session took them for
  the user's language and reported in English from the first test-writer
  on, despite a configured language. The skills that start agents or
  sessions say that these do not change the user's language.
- A term of a framework, a language or a tool is not translated. On
  2026-12-28 the user of the fourth project, a developer, could not
  follow an explanation in German because every term was paraphrased
  ("Komponenten in Vorlagen" for Twig components): they know the terms
  by the names the documentation uses. Since 0.58.0 the skill and the
  project CLAUDE.md say that a term keeps that name and is explained in
  the user's language around it.
- Everything that ends up in a project's repository is English, the
  planning documents included, so others can work on the project.
- Terms in the templates are keys the skills and agents search for:
  `STATUS:` and its values, `## Milestone <n>`, "Later", "Out of scope",
  "Coverage", the requirement IDs `<CAT>-<NN>`, the test levels
  `unit`/`e2e`/`none`/`manual`, `DOC`, "Success criteria", "Requirements:",
  `Wave:`, `Depends on:`, `Review:`, `Size:`,
  `Adjusts:`, `Tests:`, `TESTS.md`, `CHECKS.md`, `CONTEXT.md`, `Result:`,
  `does not fit, see plan`, "Findings", "Findings from manual testing",
  "Items", "Close", "In clarification", `F<n>`, `B<n>`, `T<n>`, `N<n>`, `Needs:`, `needs <project>:`,
  `WORKSPACE.md`, "In flight", `Next phase waits:`, `Tidy:`, `Large:`, `Numbers up to E<n> are used.`, `wcc workspace`,
  "Checkout setup", "Checkout cleanup", `Quiet limit:`, `Plan limit:`, `Folder limit:`, "Folders", "Structure", `Installations:`, `Delivery build:`, `CI run:`, `ci-local`, `(not in the plan)`, `Checks:`, `Left over:`, `Accepted:`,
  `Not run:`, `tried`, `proposed, not tried`,
  `Q<n>`, `waits for Q<n>`, `In clarification`,
  `Context`/`Options`/`Recommendation`/`Affects`, "Open manual checks",
  "Open decisions", `Start`/`Setup`/`Steps`/`Expected`, `Cost of change`,
  `Type`, `(working title)`, "Documentation", `D<n>`, "References", "Repository", "Repository and publication", "Release", the backlog
  severities `security`/`data`/`bug`/`later`/`minor`, `wcc version:`,
  `Replaces:`, `HANDOVER.md`, `(adopted)`, `; test:`, `; no test`,
  `Done: adopted from the existing code`.
  Whoever renames one changes it everywhere, also in `lib/wcc/terms.py`,
  where the `wcc` tool keeps the ones it parses.
- Talk to the person working on this repository in their language.

## The workflow

```
/wcc:project    the one conversation, in modes:
  Problem       work out the idea                  -> IDEA.md (the user's document)
  Design        draft, discuss, change             -> drafts of REQUIREMENTS, SPEC, ARCHITECTURE, ROADMAP
  Elaboration   finish, check, approve             -> the approved documents
  (adopt)       take over a repository that exists -> the documents for what is there, as milestone 0
  (setup)       check the machine, set up project  -> git, scaffold, working build and test commands
  Build         one process per phase              -> the milestone, phase by phase
  Check         guided manual checks, bugs, wishes -> F phase or BACKLOG.md
  Release       after a milestone                  -> phase folders deleted, milestone in main, version published
  (change)      new ideas, next milestone,         -> all documents updated consistently
                open decisions, backlog items
  (upgrade)     by itself after a plugin update    -> project files on the new version
  (workspace)   in the folder above several        -> each wish in the project it concerns; what one
                projects                              project needs from another is built there
phase           internal skill: builds one phase   -> started by Build, never by the user
```

The user's attention goes into Problem, Design and the approval. Build
asks what is open before its first phase and then runs without questions:
a phase takes its assumptions without showing them, and the next phase
follows in a process of its own.

## Structure

```
.claude-plugin/plugin.json        manifest
.claude-plugin/marketplace.json   makes the repository its own marketplace (source "./")
skills/project/SKILL.md           the loop, the modes, asking, clarification, handover
skills/project/references/        one file per mode or step, read when it is entered:
                                  problem, design, elaboration, adopt, prepare, build,
                                  check, release, change, upgrade, migrations, workspace
skills/project/assets/            scaffold and templates for new projects
skills/phase/                     internal: one phase; references/ = e2e, backlog, feedback, tooling, needs
agents/                           idea-gap-checker, researcher, feasibility-checker,
                                  spec-reviewer, planner, test-writer, implementer,
                                  code-reviewer, doc-writer, verifier
bin/wcc                           sh starter of the tool; a plugin's bin/ is on the PATH
lib/wcc/                          the tool, Python 3.9+, no packages
hooks/hooks.json                  context reminder (PostToolUse), re-read after compaction
                                  (SessionStart, matcher compact)
tests/                            python3 -m unittest discover tests
```

A plugin cannot ship a CLAUDE.md that is always loaded, so Problem copies
`skills/project/assets/project-CLAUDE.md` into the project. A change to
that template reaches existing projects through the upgrade, which
`/wcc:project` runs by itself when the project's `wcc version:` is older.

## The tool

`wcc` reads and rewrites the planning documents where that is mechanical;
skills and agents call it instead of reading, counting or editing.

| Command | Does |
|---------|------|
| `wcc status` | in a workspace the projects, what is in flight and a waiting handover; in a project status, next phase, open checks and decisions, backlog per severity, how many entries `wcc tidy` could remove (from a hundred on), planning documents of 150 KB and more, waiting handover or feedback, older project version, worktrees not proven or left over, in a workspace what is in flight for this project and whether the next phase waits for another project |
| `wcc init` | creates the project CLAUDE.md and the first files in `.project/`; keeps what exists |
| `wcc set-status <VALUE>` | sets the first line of STATUS.md, only along the transitions in `terms.py`, and `DONE` only with no manual check open (`--force` otherwise) |
| `wcc next-id phase\|F\|B\|T\|N\|Q\|E` | next free number, counting the `Done:` lines; for experiments also the numbers `wcc tidy` removed |
| `wcc list decisions\|experiments\|architecture\|spec\|ui [word …]`, `wcc show <key> …` | the titles of the entries or sections, one line each, with words only those that hold them all; one entry in full: an experiment by its number, a requirement by its ID, a decision or a section of ARCHITECTURE.md, SPEC.md or UI-SPEC.md by words of its title |
| `wcc plan show <plan> [--reads]`, `wcc phase-show <id>` | the entry of a plan with the shared "Interfaces" and its rows of the test map, from a worktree too, with `--reads` also everything its `Reads:` line names, in full, and what was not found; the roadmap entry of a phase with its requirements and those of category `DOC` |
| `wcc tidy [--yes] [--names] [--days <n>]` | counts, and with `--yes` removes, the decisions of built phases with a low cost of change that do not name the user, the notes earlier upgrades left, and the experiments that are superseded, or confirmed, older than three days and named in no other document and no folder of an open phase |
| `wcc check` | every requirement of the milestone in one phase and one Coverage row, unique IDs, test levels, two to five success criteria, placeholders, replaced decisions still present; warns when "Current state" in STATUS.md has more than ten lines |
| `wcc tests <phase>` | looks for every test of TESTS.md in the code |
| `wcc phase-done <id>` | shrinks that roadmap entry to one line, marks Coverage; with `--did` sets "Last done" and "Next" in STATUS.md |
| `wcc insert-phase F\|B\|T\|N "<title>"` | inserts before the first phase not started |
| `wcc plan tick <plan>`, `wcc backlog drop "<text>"` | check marks, deleting an item |
| `wcc plan overlap <phase>` | the files more than one plan of the phase changes: those of two plan branches not merged yet, and those a plan changes that the phase's branch has changed since the plan began |
| `wcc folders [phase]` | the folders that hold more files than `Folder limit:` of the project CLAUDE.md allows; with a phase only those it put a file into, and the files of more than 400 lines it made longer |
| `wcc phase-start <id>`, `wcc phase-stop <id>` | starts the `claude -p` process of a phase detached, its event stream going to `phases/run-<id>.jsonl`; stops it with what its agents started, its long runs and the containers of its plans' worktrees, and names what is left |
| `wcc phase-merge <id>` | puts a finished phase onto its base branch as one commit with its title, requirements and plans, says whether the content outside `.project/` is what the phase's branch held, and deletes the branch; on a conflict it leaves everything as it was |
| `wcc phase-drop <id> [--yes]` | says what a phase that is not merged has left in the checkout (worktrees, branches, phase folder, run files) and with `--yes` removes it; refuses a done phase; leaves the documents |
| `wcc run <plan> <name> -- <command>` | starts a long run detached with its output in `phases/<id>/logs/`, waits up to nine minutes and says how it ended or that it still runs; without a command waits again, `--stop` ends it; numbers the runs, names the commit a run began on, says for a run of the phase itself when files were not committed then, and counts the failed ones of more than ten minutes as repair attempts |
| `wcc worktree add\|remove <plan>`, `list`, `proven` | creates the worktree of a plan in `.claude/worktrees/` on its branch, copies `.env` into it and runs "Checkout setup" of the project CLAUDE.md; runs "Checkout cleanup" in it, removes it and its merged branch without force and says what is left; lists worktrees, leftover folders, and the Compose containers and images the worktrees left, also of a worktree that is gone; notes that the setup's trial run passed |
| `wcc workspace`, `wcc workspace init`, `wcc workspace tidy [--released <project>]` | the projects next to this one, each with state, next phase and repository, and what is in flight between them, each line with whether the phases it waits for are done in the other roadmap; marks the folder above projects as workspace; shortens the lines both projects have built to one per pair of projects saying what is used and not released, and with `--released` drops those that waited for that project |
| `wcc checkout-setup` | runs the "Checkout setup" commands in the main checkout |
| `wcc progress [id]` | what that process is doing: step, plans done, agents and background commands running with their last step, the long runs of each plan with how they ended, last activity; `--follow` stays and prints, `--wait` prints the same, names every ten minutes what still runs, and returns at the end with the result, stopping a process that lingers after it, when the phase shows no sign of work (stream, `logs/`, processor time) for the quiet limit, or, with the phase going on, when an agent works longer than the plan limit |
| `wcc hook <name>` | the hooks |

Every command reads the files when it runs, so it sees what another
session changed meanwhile.

## Fixed behaviour (former options)

Until 0.39 `OPTIONS.md` held five options. With 0.40.0 the user dropped
them: assumptions of a phase are taken without being shown and recorded in
DECISIONS.md, technical choices appear only when the user asks, four
agents run at the same time, the next phase follows by itself, and manual
checks wait for the end of the milestone. The reason for most of them, the
size of one long session, went away when every phase got a process of its
own. The upgrade deletes `OPTIONS.md` and the lines `Stops for: manual
check`.

## Files in a project

The project `CLAUDE.md` lives in the root, where Claude Code loads it;
the setup writes "Checkout setup" and "Build and test commands" into it.
Plans are built in `.claude/worktrees/<plan ID>`, which is not committed.
Everything else lives in the hidden folder `.project/`, apart from the
repository docs and the code. Grep and Glob of Claude Code search hidden
folders; a plain `rg` needs `--hidden`, which the project CLAUDE.md says.

| File | Content | Written by |
|------|---------|------------|
| `IDEA.md` | What and why: problem, goals, non-goals, target vision, success criterion | the user in the interview |
| `REQUIREMENTS.md` | One line per requirement with ID, goal and test level, per milestone; "Later", "Out of scope", "Coverage" | Claude |
| `SPEC.md` | Stack with versions, references the project must match (path of the copy), accounts and secrets (names only), machine prerequisites, documentation `D<n>` | Claude |
| `ARCHITECTURE.md` | Components, interfaces, extension to the target vision | Claude |
| `UI-SPEC.md` | Binding rules for the user interface, if there is one | Claude |
| `ROADMAP.md` | Milestones with their phases, requirements and success criteria; finished phases one line each; "Later" | Claude |
| `STATUS.md` | First line `STATUS: <value>`; current state in short lines; open manual checks (one line each); open decisions | Claude |
| `DECISIONS.md` | Every decision and assumption taken without asking, every approval, with the cost of a later change, as long as it holds | Claude |
| `BACKLOG.md` | Parking lot: open items with severity and consequence; worked-off and dropped items are deleted | Claude |
| `HANDOVER.md` | What a long conversation hands to the next session: mode, pending decision, what was said but not decided; not committed, deleted when read | Claude |
| `FEEDBACK.md` | Queue of findings reported while a phase was running | Claude |
| `research/EXPERIMENTS.md` | What the feasibility check tried, with the commands to repeat it; `valid` or `superseded` | Claude |
| `research/experiments/` | Scratch folder of the feasibility check; deleted afterwards, in `.gitignore` | Claude |
| `decisions/` | Results of clarification sessions | Claude |
| `phases/<id>/` | The folder of a phase, in `.gitignore`: it exists in one checkout and Release deletes it; `phases/run-<id>.jsonl` is the event stream of its process, read by `wcc progress` | Claude |
| `phases/<id>/CONTEXT.md` | The assumptions and technical choices the phase took | Claude |
| `phases/<id>/PLAN.md` | Shared "Interfaces"; plans with wave, size, `Reads:`, tasks and check marks; findings or items for F and B phases; "Close" | Claude |
| `phases/<id>/TESTS.md` | Test map | Claude |
| `phases/<id>/RESEARCH.md` | What the researcher found, with sources | Claude |
| `phases/<id>/CHECKS.md` | Manual checks with guide and `Result:` | Claude |
| `phases/<id>/PHASE.md` | The roadmap entry of the phase and its requirements, written by `wcc phase-show` for the verifier | Claude |
| `phases/<id>/feedback/` | Images for findings of a feedback phase | Claude |
| `phases/<id>/logs/` | Output of the long runs of a phase, written while they run; `wcc progress` reads from its growth that the phase works | Claude |

| Status | Meaning | `/wcc:project` enters |
|--------|---------|------------------------|
| `IDEA` | The idea is being worked out | Problem |
| `IDEA_DONE` | IDEA.md is finished | Design |
| `SPEC_REVIEW` | The documents wait for approval | Elaboration |
| `READY` | Approved, or a new milestone planned | the setup, then Build |
| `IN_PROGRESS` | Between two phases, or a phase interrupted | Build |
| `MANUAL_CHECK` | The milestone is built, manual checks are open | Check |
| `BLOCKED` | A plan needs a decision or a step of the user | Build, which asks |
| `DONE` | Current milestone finished | Release, then the next milestone |

## Design principles

Keep these when editing. Each answers a problem that comes up when Claude
Code works on a project without such rules. The incidents below name the
commands of their time: until 0.39 the conversation was four skills run in
order (`/wcc:idea`, `/wcc:spec`, `/wcc:change`, `/wcc:report`), building
was `/wcc:phase`, and `/wcc:prepare`, `/wcc:status`, `/wcc:release`,
`/wcc:upgrade`, `/wcc:options` and `/wcc:prototype` were skills of their
own. Read them as the modes and steps of `/wcc:project` they became.

### One conversation in modes

- **A loop, not a sequence.** The four conversation skills ran top to
  bottom: an objection at the approval of the spec could only be squeezed
  in as a single change, and the spec was derived silently and shown as
  ten lines. A colleague's plugin (`improvement`) showed the other way: one
  planning skill as a loop (propose, the user decides, research, solve,
  show, record) with modes that are hints and not gates, and free jumps
  between them. wcc took that over with 0.40.0. The modes are named
  whenever they change, so the user knows which part of the work they are
  in.
- **Look it up before asking, and never ask for permission to work.** Both
  from the same source: a question the code or the documentation can
  answer wastes the user's turn, and so does "shall I write this down?".
  A turn ends on a decision.
- **Design shows a draft before the documents are finished.** The user
  objects to requirements and test levels while changing them is cheap;
  feasibility check and review run on what was agreed, in Elaboration.
- **Every round is recorded before the turn ends.** The files are what a
  compaction or a new session keeps.
- **A long conversation hands over.** The hook names two levels of context
  size, 200k and 300k tokens (the colleague uses 250k and 300k); at the
  upper one the conversation writes HANDOVER.md and starts a fresh
  session. The first version had 150k and 250k. In the first project a
  session of the desktop app started at 80k before anything was said, the
  lower level came in the middle of Elaboration, and the conversation up
  to the approval and the setup took 200k. The handover itself worked: the
  next session started at 81k and went on from the note. The user had
  missed its announcement, the last of five points of a report, so it is
  the first paragraph now, with the size and the reason. In the second
  project the old session started the new one itself and was then woken
  by its first turn end, with 210k tokens, to repeat what the new session
  had said; it would have been woken after every phase. So the old
  session detaches the new one, which ends these reports. Build only got
  the reminder, because the user chose that it goes on. In the fourth
  project the coordinating session then grew to 334k tokens over a day
  and a night: the reminder came in the middle of a phase, where "go on"
  held, and at the two phase ends after it nobody remembered it; the
  handover happened when the user asked for it. Stopping at a phase end
  was ruled out, because the user is away then and a night's build would
  stand still. So nothing stops while the user is silent, and from their
  next message on every answer starts with the offer of a fresh session,
  always as a card and never started by itself: the user may know they
  are about to leave. The new session deletes HANDOVER.md, and by that
  the old one knows it is relieved.
- **No plan mode.** Claude Code's plan mode allows writing only a plan
  file outside the project, and the conversation has to record every round
  in `.project/`. A write guard as in the colleague's plugin (only the
  planning folder writable before the approval) was left out until a
  conversation actually writes code.
- **No fixed project types.** Two files held extra questions and rules for
  API tools, web apps, games and CLIs. The user dropped them with 0.40.0:
  the questions come from the conversation, the rules from research. The
  rule that every phase of a game stops for a play session went with them.

### One process per phase

- **Build starts every phase with `claude -p`**, detached, and is woken once, when it ends. Tried on 2026-12-09 before it was
  built: a headless run loads a plugin skill marked `user-invocable:
  false`, starts agents and writes files under `acceptEdits`; `--resume`
  continues it with its context; while it runs it is listed as a peer
  session, receives a `SendMessage` at its next step, and a message it
  sends wakes an idle session. The colleague's `spawn-claude` opens
  interactive sessions in zellij panes instead, which a plugin cannot
  ship. An interactive `claude` in a terminal tab of the desktop app works
  the same way and was left out, because the plugin also runs in the
  terminal, where there are no tabs; child sessions of the desktop app had
  failed before (below). Without the `claude` command or its login, Build
  builds the phases in its own session.
- **The user sees a phase work, without the model.** In the first project
  built this way the user could not tell whether the first phase was
  working or hanging: the process wrote what it did only into its own
  transcript. So the tool starts the process (`wcc phase-start`) with its
  event stream going to `phases/run-<id>.jsonl`, and `wcc progress` shows it live: the lines the phase says, the
  steps it marks with `STEP:`, agents starting and ending, plans done.
  The user wanted it at the conversation and not in a terminal; tried on
  2026-12-10, the desktop app shows the output of a running background
  command line by line, so the command the session waits with (`--wait`)
  prints these lines while it waits, and `--follow` does the same in a
  terminal.
  In Claude Code in the terminal, tried on 2026-12-10 in the third
  project, the same output is one step away: the user selects the
  running command in the list of background tasks. The session there
  said "under this message or in the list of background tasks", and the
  user had to find out how to open it; Build now says it.
  Passing each step on through the coordinating session was built first
  and dropped the same day: every wake sends that session's whole context
  again to repeat what a script already prints. The session is woken once
  per phase, by `wcc progress --wait`, at the end or after twenty quiet
  minutes. The tool starts the process, not a shell line in the skill:
  the first run had passed `--plugin-dir` for an installed plugin and
  left stdin open.
- **A phase's process is stopped once its result stands.** In the second
  project the third phase had scheduled a wake-up for itself while it
  waited for agents. It gave its result, the process stayed alive for
  seventeen minutes until the wake-up fired, and the phase then wrote a
  second result, "nothing new was built", which replaced the first; the
  coordinating session had no test state to report. So the phase skill
  forbids wake-ups, and `wcc progress --wait` stops a process that has
  said `PHASE <id>:` and nothing for a minute. A rule against lines
  that only say the phase is waiting was added with it and dropped a day
  later: the process ends a turn while its agents work, and every turn
  ends with a sentence. A result in the middle of
  the stream, after which a background task wakes the process, does not
  start with that line.
- **A `result` row is not the end of a process.** `claude -p` writes one
  for every answer, in bursts of dozens, while it waits for a test run and
  works on afterwards. `wcc progress` reported "the process ended" for each
  burst, and the line after it was lost, because the list of events got
  shorter again. The pid decides now; a result counts as the end only
  without a pid file.
- **Background work of a phase has no time limit.** `claude -p` stops
  what still runs in the background ten minutes after its last turn. In
  the reference project that ended an experiment of phase 33 and the
  first attempt at F1, with nothing but a line in `run-<id>.err`. `wcc
  phase-start` switches the limit off
  (`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`); a phase that really hangs
  is what the twenty quiet minutes of `wcc progress --wait` are for.
- **Every plan is built in a worktree the tool makes, in
  `.claude/worktrees/<plan ID>`.** The skill named no place at first; the
  first phase process put each worktree next to the project under its own
  name, which filled the user's folder. Then they lived in one folder
  next to the project, `<project folder>-worktrees`, because linters,
  formatters and test runners of the main checkout would find a second
  copy of the code inside it. In the fourth project that folder held 34
  folders and 7.9 GB after 37 phases: the test containers had written
  files as root, `git worktree remove` let go of the worktree and left
  the folder, and nothing looked there again. A worktree also holds only
  what is committed, and the skill did not say how one becomes runnable:
  in one phase four agents did it in four ways, one of them by copying
  `.env`. The user expected worktrees under `.claude/`, where Claude Code
  puts its own, and pointed out that a phase works only inside them. So
  the place is inside the project, ignored by git and by image builds; a
  tool that still finds the copies gets an exclude, and only if that
  fails is the user asked for another folder (`git config
  wcc.worktrees`). `wcc worktree add` copies `.env` itself and runs the
  commands of "Checkout setup" in the project CLAUDE.md, a clean install:
  copying installed packages from the main checkout was considered and
  dropped by the user, and so was a setup script in the project, one
  more file to explain. A plan that runs alone gets a worktree too, so
  there is one way and the main checkout only holds merged work. The
  setup tries it once with the user there: two worktrees, the fast tests
  in both at the same time, `.env` not readable, nothing left after the
  removal. The proof is noted in the git configuration of the checkout,
  because it holds for one machine. No agent deletes with elevated
  rights; what is left is named by `wcc status` and for the user.
- **A worktree that goes takes along what it made outside its folder.**
  The fourth project gives every worktree a test database of its own on
  the one database server of the tools. `wcc worktree remove` removed
  the folder and knew nothing of the database; after 44 phases about 47
  of them lay there, and the tooling phase that made the tests run in
  eight processes added eight per worktree. The phase named them under
  `Left over:` and rightly deleted nothing. Since 0.48.0 the setup
  writes "Checkout cleanup" next to "Checkout setup", and the tool runs
  it before a worktree goes, also in `wcc phase-drop`. A command that
  fails is named and the worktree goes all the same; a worktree git
  refuses to remove keeps what its tests need.
- **A phase says what it ran, on which commit.** In the fourth project a
  phase reported its checks as green; its last full unit run had a
  failure, after the fix only the folder of that test ran again, and the
  CI was red on two of three databases, which the next phase found. The
  rule to run everything again after a fix was there. So the result has
  a line `Checks:` with each check, its commit and whether that is the
  head, and Build reports no phase as green whose line says otherwise.
  The first phase under it, in the module of the fourth project, wrote
  "behind head: only planning documents changed after it" for every
  check, which was true: the close commits STATUS.md and ROADMAP.md after
  its last run. So the head is the last commit that changed anything
  outside `.project/`.
- **What users get is built at every close.** Phase 42 of the fourth
  project added a check at the start of the application that loads a
  class only the development packages bring. Unit suite, linter and CI
  ran with those packages and were green; the image and the release
  archive, installed without them, no longer built. Only the end-to-end
  tests build the image, and the phase had rightly selected none. The
  next phase found it by chance, in an experiment. A wider end-to-end
  selection was considered and left out: the phase could not have known
  that its change touches the build, and "all when in doubt" adds eleven
  minutes to every phase. So the setup names the command that builds
  what is handed out, the way the release does (`Delivery build:`), and
  the close and the CI run it beside the suite and the linter.
- **The delivery build has a name of its own in the result.** The run
  was first called `build`. The fourth project already had a command
  "Build" that validates the package manifest and the service container,
  and its first phase under 0.47.0, started before the upgrade had
  written `Delivery build:`, ran that one and reported "build green".
  Since 0.47.1 the run and the entry of `Checks:` are called `delivery`.
- **A run on files not committed stands for no commit.** In the same
  phase the verifier's blockers were being fixed in the main checkout,
  and forty seconds before that agent ended the phase started the full
  suite again there: both used one test database, three tests failed,
  and the run could not have counted anyway, because the fix was not
  committed. The order was in the skill. `wcc run` now notes the commit
  a run begins on and says at once, for a run of the phase itself, that
  files were not committed; a plan runs its checks before it commits and
  gets no such line.
- **A phase waits for its CI.** It used to push and leave the run to the
  next phase, so that no phase waits for a hosted runner. Then a red run
  is found by a phase that knows nothing of the change, or by nobody
  after the last phase. Now the close waits up to thirty minutes, fixes
  a red run itself and restarts once what failed outside the project.
  On 2026-12-27 backlog phase B4 of the fourth project did not push and
  so had no CI run: a workspace session had committed planning and said
  each time "nothing pushed", its compaction summary made of that a
  decision of the user, "nothing is pushed or published without the
  release question", the handover carried it on, and the build session
  wrote it into "Current state". The user had said nothing of the kind.
  Since 0.54.5 only a rule in the project CLAUDE.md keeps the push of a
  phase back.
- **A phase runs what the CI runs before it pushes.** Phase 62 of the
  fourth project closed green on its machine and was red on the host
  three times in a row; repairing took three of its seven hours, each
  attempt a push and a wait. Two of the causes can be read from its
  commits: MariaDB ran only in the CI, and tests left files in the
  published assets that broke another test only in the order the CI ran
  them. The workflow had been written from the fast commands and had
  then grown steps of its own. Since 0.58.0 the setup makes one command
  (`CI run:`) that the workflow calls, and the close runs it in a fresh
  worktree beside the suite of the main checkout, which stays because
  the main checkout has to work too. The same phase pushed a fix it had
  not seen green; the push now waits for that command. Reading the
  workflow and running its steps by hand was considered and left out:
  that is the model comparing two lists.
- **`Left over:` is what the tool finds.** In the same phase an agent
  ended at the plan limit left a container and images, and the phase
  reported `Left over: none`: it listed the folders it remembered.
  `wcc worktree list` now names the Compose containers started from the
  plans' worktrees, running or not, and the images Compose built for
  them, and the result takes the line from there. The tool removes
  neither: "Checkout cleanup" of the project ends containers and removes
  volumes and images when a worktree goes, and a worktree that is kept
  keeps what its tests need. An image of a worktree that is gone and has
  no container left is not found.
- **Quiet means no line, no output and no processor time.** `wcc
  progress --wait` took twenty minutes without a line in the stream for
  a possible hang, and a full test run of the fourth project took twelve
  with its output in a file. Another project of the user has runs of
  hours on virtual machines. The output file Claude Code keeps for a
  background command was looked at on a running phase and was empty for
  nine minutes, because the phase redirects into files of its own; so
  the phase writes its long runs to `phases/<id>/logs/`, the tool watches
  that folder and the processor time of the processes below the phase
  (through `ps`, not on Windows), and a project may name its own `Quiet
  limit:`. The stream also holds the steps of the agents; `progress`
  shows the last one per agent and repeats every ten minutes what still
  runs, which wakes nobody.
- **The coordinating session runs nothing beside a phase and passes
  larger wishes on.** In the fourth project it ran the test suite itself
  while a phase did, against the same database, and it discussed changes
  with the user for hours, which is where its context came from. A wish
  that needs more than an answer gets a session of its own that works it
  into the documents; the coordinator detaches it and reads `wcc status`.
- **A long fast run is said once, never asked.** Build reads the
  duration from `Checks:`, offers a tooling phase above five minutes and
  goes on in the same turn; it says it again when the run has grown by
  half.
- **What a phase says while it works is for the user, what it returns is
  for the session.** The first phase process wrote three paragraphs in the
  user's language before its fixed result, which the coordinating session
  read and rephrased. Now the last message is the result alone, in
  English; the lines in between, which `wcc progress` shows, are in
  the language Build passes with `--language`. "The configured language"
  was the rule for a day: the user had none configured, the conversation
  ran in German because they wrote German, and the first phase of the
  second project spoke English.
- **The coordinating session reads only `wcc status` and the fixed result of the phase.** Everything else it would read is sent again at every
  wake.
- **An answer reaches the phase that waits for it.** On 2026-12-27 the
  backlog phase B5 of the fourth project made a question of the user's
  out of one plan and built the six others. The user answered it in a
  second session ten minutes later; that session sent the answer to the
  running phase, which recorded it and built the plan, where it would
  otherwise have ended blocked and been started again. Nothing said so:
  the way to tell a running phase something was there, and the answer
  to an open decision was a change of the session that takes it. Since
  0.55.1 that session sends it and writes nothing, because the phase's
  branch is checked out in the one folder.
- **What a phase's run was refused, the session does on the user's word.**
  Backlog phase B6 of the fourth project was to delete two test files;
  the permission check of the headless run refused the implementer's
  `git rm` three times. The phase tried no other way, built the rest and
  ended blocked, which was right. "Approve the action" was the only
  answer Build knew, and a resumed run is checked by the same check,
  which sees no approval in DECISIONS.md. Since 0.55.5 the coordinating
  session, which has the user's word in its conversation, does that one
  action on the phase's branch and resumes the phase for the rest.
- **A phase asks nobody.** "Discuss" became "Prepare": the planner's
  assumptions go to CONTEXT.md and DECISIONS.md unseen, and only a choice
  with high consequences becomes an open decision that blocks its plans.

### Scripts for what is mechanical

- **The model does not count, search by hand or cut files.** Reading
  STATUS.md and ROADMAP.md, counting backlog items, checking the coverage
  table and finding test names cost tokens in every session and went
  wrong: in the twenty-first phase of the reference project a close cut
  the wrong roadmap entry. The colleague's plugin keeps such work in
  Python scripts with tests; wcc has `bin/wcc` since 0.40.0. His code was
  not taken over: it is bound to his document format, to markers per
  process and to worktrees.
- **The order of the phases is the roadmap's.** On 2026-12-27 the build
  session of the fourth project left the feedback phase F7 for after
  phases 56 and 57, because those rebuild pages several of its findings
  are about, and started phase 52. That was right and stood nowhere:
  the roadmap listed F7 first, `wcc status` named it as next after every
  phase, and a session after a handover would have started it. Since
  0.54.6 Build moves the entries before it starts a phase out of order.
  The session of the fourth project did so after phase 52, and `wcc
  status` then printed "Next: F7" from STATUS.md, written at the close
  before the move, above "Next phase: 55" from the roadmap. Since 0.54.7
  the tool prints only the roadmap's where there is a roadmap.
  A check when a feedback phase is inserted, whether planned phases
  rebuild what it fixes, was left out: that is often not known then.
- **The close's status lines come from the tool.** In the second project
  the feedback phase rewrote "Last done" and "Next" with a script of its
  own that changed nothing, noticed it and needed a second commit. `wcc
  phase-done --did` sets both; the next phase is the first open one of
  the roadmap as it reads then. In the same project Check searched the
  plugin folder for the form in which a feedback phase reads its
  findings, so `check.md` names the file's form.
- **`wcc check` was written against small projects.** Run on the
  reference project before its upgrade, it reported a requirement without
  a test level, because a note followed the level on the line, and fifteen
  placeholders that were command lines in code blocks, a code span over
  two lines and window titles in quotes. The level may now be followed by
  a note, and code and quoted texts are no placeholders. `wcc tests` had
  the same kind of gap: in the second phase of the PayPal module the
  planner wrote "(cases German, English)" after four test names, the
  tool searched those words as parts of the name and reported four
  tests as missing, and the phase read the tool's source to find out
  why. Since 0.54.3 a note in brackets after the name is skipped.
- **Python is a prerequisite.** wcc had none before, because a script has
  to run on every operating system. `bin/wcc` is an `sh` starter, which on
  Windows runs in Git Bash, and looks for `python3`, `python` or `py -3`.
  The tests use `unittest`, so developing the plugin needs no package
  either.
- **A hook costs nothing outside a wcc project.** PostToolUse fires after
  every tool call. The starter leaves before Python starts when the folder
  has no `.project/STATUS.md`, and inside a project it looks at the
  context once a minute: one start of Python took about a second on the
  machine it was written on.
- **A workspace gets the reminder too.** The hook started only where
  `.project/STATUS.md` exists, so a session opened in a workspace, which
  the user works from all day, grew without a word; the user noticed it
  on 2026-12-28. Since 0.57.0 `WORKSPACE.md` in the folder lets the hook
  through as well. Such a session has no `.project/`, so its texts name
  the project the work concerns, and its HANDOVER.md lies in the
  workspace folder, where `wcc status` names it: the session that takes
  over is opened there and may go on in any of the projects.
- **Re-reading after a compaction comes from SessionStart with the matcher
  `compact`.** The colleague uses PostCompact; the documentation gives that
  event no way to add context.
- **The context size is read from the transcript**, the input tokens of
  the last assistant entry. That format is not documented; the hook stays
  silent on anything it does not understand.

### Asking and deciding

- **The interview asks only what the user can answer**, with two to four
  options, a recommendation, "I don't know" and "I need more details".
- **Ask while the user is there; decide and record when not.** The
  interview, the spec approval, the start of a phase, `/wcc:report` and
  `/wcc:change` may ask. Inside a phase a question would stop it for hours,
  so it decides, records in DECISIONS.md with the cost of a later change,
  and blocks only where it must.
- **Each phase starts with "Discuss"**: Claude reads the requirements and the code, presents
  how it would build what they leave open as a list of assumptions to
  confirm, and asks only the open decisions of the phase and real grey
  areas, recorded in `CONTEXT.md`. Confirming a list is faster than
  answering questions, and the user is there anyway because they started
  the phase. The questions come after the list, each on its own: in the
  reference project they stood in the same message as the assumptions, the
  user answered the list with "fits" and three questions were taken as
  answered with their recommendation. Research comes before the list: the
  planner has no web access, and in the reference project's fifth phase
  it asked how a guest takes over network changes, with options from
  memory, although the answer was a fact about the original cloud that
  research would have found. What depends on facts outside the project is
  looked up, not asked. The research once ran while the user read the
  list, to save their time; the planner then worked it in after the
  user's reply, the changed assumptions were only shown, and the user's
  "OK" had confirmed a list that no longer held. So the planner names the
  research first, the user waits for it, and the one list they confirm
  already holds it. The turn ends with the list: in the reference
  project's seventh phase the question menu followed the list in the same
  turn, and the user's reply to the list had to break into the menu. In
  the eighteenth phase the main session summarised finished research
  itself, with the unproven error codes as "here I would use" in prose:
  decisions the user would have passed over. What the research changes
  comes from the planner.
- **Assumptions are decisions, facts come from a reference.** In the
  reference project's sixth phase the planner's list named request fields
  and error codes of the original API from memory, some wrong, although
  the project kept a frozen copy of the API description; the user checked
  facts that were not theirs to confirm. So SPEC.md names under
  "References" what the project must match and where its copy lies, the
  planner reads the part of the phase there, and details of an outside
  system are no assumptions: they come from the reference or go to
  research.
- **Lists for the user speak the user's terms.** Users who are no
  developers found the lists to confirm hard to read: the planner wrote
  each assumption as "how I would do it", and in the reference project
  that read "the access type gets the field `ReachableExternally`" or
  "`mkfs.btrfs -K`", which a non-developer can neither judge nor
  confirm. So what the user confirms says in plain words what happens and
  what they will notice; developer choices follow in a block of their own
  that may be skipped. The user then asked for the block to be hidden
  unless someone wants it: it is left out by default and recorded all the
  same, and `Hide technical choices: no` shows it (in the reference
  project the user confirmed the shared router on purpose). The rule
  stands in the project CLAUDE.md, so it holds for every list in every
  skill.
- **A line says what it means, and a message asks what a person can
  hold.** After the read of the fourth project's unused code a session
  put about thirty decisions into one message, answerable with "all as
  recommended", many as the codes of the report it had read: "B7, B9",
  "C10, C11 `property_info.yaml`". The user could not tell what was
  meant. A code is a handle for the answer, and what nobody would decide
  otherwise is done and reported.
- **Lists hold only what is open.** In the reference project's
  twenty-fifth phase about half of the list repeated what a requirement,
  a decision of the day before and ARCHITECTURE.md already settled (the
  rate-limit headers on every response, the place of the middleware),
  and the few real assumptions were lost among them. So the planner names
  what the phase builds on in one line of IDs and lists only what the
  documents leave open.
- **Questions work without menus.** Where the AskUserQuestion tool is
  missing or its menus do not show (a remote session), the skills ask in
  text with numbered options, without a setting.
- **Completeness is checked, not felt.** Mandatory sections plus the
  `idea-gap-checker`, which sketches an architecture from IDEA.md alone and
  lists what it had to guess.
- **Assumptions are presented as a list to confirm.**
- **Long discussions run in clarification sessions** (child sessions in
  Claude Code Desktop). The signal for "done" is the result file in
  `decisions/`, because a session the user talks to does not report back
  reliably.
- **Consequential decisions are never taken alone.** Data schema, formats,
  public interfaces and authentication are settled in the spec, looked for
  again at the start of each phase, and a reason to stop inside one.
- **Open decisions wait in STATUS.md**, one question each with context,
  options and a recommendation. A bare list of blockers would lose the
  options and the recommendation, and most open decisions arise while
  nobody watches and are answered later without their context. The next
  phase asks those that concern it; `/wcc:change` takes answers any time.
  A chain asks all of them in its first phase, because the user is there
  then and not when it reaches the phase a decision belongs to. Planning
  all phases of a chain at once, as one set of plans in waves, was
  considered and left out: plans are written against the code, which for
  a later phase does not exist yet, the planner would have to read the
  whole milestone in one run, and the close of each phase (verifier, full
  suite, merge, manual checks, feedback phases) would be lost.

### Planning

- **Requirements are atomic.** One line, one checkable capability, an ID
  that never changes, a test level. Requirements that bundled a dozen
  promises in one criterion pulled the same detail into tests, reviews and
  backlog. REQUIREMENTS.md also holds "Later", "Out of scope" and a
  coverage table.
- **Phases have success criteria**: two to five results a user can observe.
  They guide the planning, the verifier and the manual checks.
- **Research comes before choosing and planning.** The model's memory of
  libraries is often a version behind; the `researcher` reads the current
  documentation. The spec asked it for "current stable versions" and
  still took older ones more than once, Node 24 when Node 26 was the
  long-term-support line: the rule left open who names the version, and a
  version the main session names from memory comes back as maintained,
  which is true and not the question. So candidates go to the researcher
  by name only, it reads the newest stable version and its date from the
  release page, and the spec takes that one, for a tool with
  long-term-support lines the newest such line, unless a named part of
  the stack does not support it yet. In the reference project's twentieth phase one researcher
  looked up Samba, Apache, vsftpd, PAM, btrfs snapshots and the provider's
  snapshot API in one run: 228 turns, a context up to 200k tokens and
  24M tokens, the most of any agent of the phase. Every turn sends the
  whole context again, so the planner groups the research by the sources
  it needs and each group gets a researcher of its own, two at a time;
  the parts are joined into one `RESEARCH.md` by a shell command, so the
  main session does not read them. In the twenty-second phase one question
  had to be tried against the running cloud, not read; the main session
  gave it to a general-purpose agent with every right and none of the
  rules. The planner now marks such a group `(experiment)`, and it goes to
  the `feasibility-checker`, which writes only in `research/experiments/`
  and leaves an entry in `EXPERIMENTS.md` that later phases read. In the
  twenty-sixth phase the end-to-end test showed that an idle volume with
  automount is mounted again by itself, against E28; the phase corrected
  the guide and ARCHITECTURE.md and left E28 `valid`. So an observation
  that contradicts an entry sets it to `superseded` in the phase that
  makes it.
- **A spec that waits for approval can be derived again.** After the
  version rule changed, a project stood in `SPEC_REVIEW` with a spec
  written under the old one. The approval takes single changes, and
  `/wcc:spec` in that state derives nothing; the user wanted the whole
  spec anew and had to reset the project by hand. `/wcc:spec again` does
  it: it asks once, because before `/wcc:prepare` no git repository keeps
  the documents, removes what the spec run wrote and the stack decisions
  in `decisions/`, which would otherwise bind the new run to the old
  stack, keeps IDEA.md and the interview's entries, and starts at step 1.
  After the approval it is `/wcc:change`.
- **The riskiest assumptions are tried out before anything is built.** The
  `feasibility-checker` may write only in `research/experiments/`, installs
  nothing and gets no elevated rights; what remains is the result and the
  commands to repeat it, not the code.
- **A change that adds a component is checked like the spec.** In the
  reference project `/wcc:change` took Storage Boxes into the first
  milestone: a second VM with btrfs quotas, snapshots and six file
  protocols for chrooted subaccounts, three new phases. Only the
  `researcher` ran, for the new API. Nothing tried the storage VM, and
  three requirements bundled a dozen promises each (CRUD and eight
  actions; five protocols; snapshots, plan, limits and rollback), which
  the spec-reviewer's atomicity check exists to catch. So a change that
  adds a component or phases runs the `feasibility-checker` on what it
  added and the `spec-reviewer` on the new and changed requirements.
- **Target vision apart from the first milestone.** The architecture is
  designed for the target vision, code is written only for the current
  phase.
- **User interfaces are specified up front** in UI-SPEC.md, or agents
  building views in parallel each invent their own look.
- **Documentation is asked for in the interview and written per phase** by
  the `doc-writer`, which reads the code and runs every example. Its
  requirements are in category `DOC` and hold at every close.
- **Missing credentials and rights are reasons to stop, not bugs.** The
  spec names them, `/wcc:prepare` checks them while the user is there, and
  no agent obtains elevated rights or works around a missing key. A
  credential may come from the login of a tool the user already has (a
  cloud CLI context); then it is used through that tool and not copied
  into `.env`, and `.env.example` exists only when there is a variable.
  The access agents need against a running instance of the project counts
  too: in the reference project's fifth and sixth phases the `doc-writer`
  tried to create a project and a token in the local cloud to run the
  README examples, was refused by the permission classifier, and the
  examples stayed unrun. Agents never create credentials; the spec names
  that access, optional until the phase that builds it. In the seventh
  phase the named access existed, and the permission classifier still
  refused the doc-writer's writes through it while the main session was
  allowed the same commands; `/wcc:prepare` therefore adds an allow rule
  for exactly that tool and context, and the doc-writer calls the tool
  literally so the rule matches. In the eighth phase the classifier refused
  the doc-writer's literal calls despite the rule: a project's allow rules
  apply only after the folder is trusted, and the classifier reads trusted
  infrastructure (`autoMode.environment`) only from the user's own or
  managed settings, so a repository cannot grant itself access.
  `/wcc:prepare` therefore hands the user a ready entry for their own
  settings, and the main session runs once itself what the doc-writer was
  refused: in the seventh phase it was allowed the same commands, with
  the user's conversation in view. In the ninth phase that entry let the
  doc-writer through, but the classifier refused an implementer's stop of
  the local service it had to restart, while the doc-writer had been
  allowed the same command minutes before; the entry therefore also names
  the command that starts and stops the instance. In the eighteenth phase
  the classifier refused an implementer's change that made a script read
  the token out of the cloud CLI's login for a second endpoint, as SPEC.md
  prescribed; the CLI could make that call itself with `--endpoint`, and
  did after the change. So the spec lets the tool make the call and reads
  a credential out of it only for a program that cannot use the tool. At
  the same close the main session declined to run the doc-writer's
  refused example "not past the refusal", although the skill told it to;
  run on the user's word, it was allowed. The skill now says why that is
  no way around the refusal.
- **Tools a phase uses first are checked at its start.** `/wcc:prepare`
  checks the machine once, against the stack in SPEC.md. In the reference
  project's twelfth phase, the first to build the installer, the WiX
  extensions it needed were named nowhere; a plan found them missing, the
  main session's attempt to add them was refused by the permission
  classifier, and two plans blocked until the user installed them. So the
  planner lists in "Discuss" each tool, extension or plugin the phase
  uses first that the package manager does not install, the main session
  runs its check, and the user installs what is missing while there.
- **Where the code lives is asked in the interview.** The reference
  project got its repository, CI and release workflow only by a change at
  the end of its first milestone. The CI then ran for the first time after
  thirty phases, and what a fresh machine lacked showed up only then: the
  pinned copies of the original API description had changed upstream and
  could no longer be fetched. So the interview asks where the code lives
  and how it is published, SPEC.md names host, licence and CI under
  "Repository", `/wcc:prepare` creates the remote, private, on the user's
  yes, and the CI with the fast commands, and every phase pushes its
  milestone branch and reads the CI result at the start of the next.
  Making a repository public stays the user's step, and `main` gets only
  what `/wcc:release` merges. In the reference project a requirement
  promised the first release itself and became a manual check of the
  phase that built the release workflow; the milestone could not reach
  `DONE` before the check, and the release could not run before `DONE`.
  So requirements promise what a phase builds for the release, and the
  release is proven by "Done when" in SPEC.md. The first release of the
  reference project went out with GitHub's generated notes, which without
  pull requests are a single link to the commits, and ROADMAP.md kept the
  whole section of the finished milestone. So `/wcc:release` writes the
  notes for users from the milestone's requirements, shows them in its
  one question and puts them into the annotated tag, which the release
  workflow takes; and it deletes the milestone's phase lines,
  leaving one line with the phase range for the numbering.
- **The project folder is the only source.** In the reference project,
  `/wcc:prepare` searched sibling folders for a module path, found an older
  copy of the project and took its scaffold over, with decisions nobody had
  approved for the new one. The spec names the module or package name, and
  what is missing is asked.
- **A repository that exists is taken over, not rebuilt.** "Support for
  projects not started with wcc" was postponed until the fourth project
  got a second repository, a module written by hand before it, and the
  user wanted both worked on from one place. The documents are written
  for what is there: it becomes milestone 0 with the one line `Done:`,
  which the tool already took for a finished milestone, so nothing needs
  phases or a "Coverage" row, and the status is set to `DONE` directly.
  Each requirement names its test or `no test`; whether missing tests
  are added is the user's choice, and they become the first phase of
  milestone 1. A test that then fails is an open decision, because
  nobody knows whether the code or the sentence written from it is
  wrong. What the code cannot say (goals, non-goals) is recorded as an
  assumption, and the user is asked whether they want to answer more.
- **The project name may come later.** A working title is allowed; the
  folder is renamed before `/wcc:prepare`.

### Tests

- **Test what the requirements promise, once, at the cheapest level that
  proves it.** Every requirement has a test level, confirmed by the user
  with its cost: `unit` (seconds), `e2e` (minutes), `none` (wiring a
  behaviour test covers), `manual`. Rules that only said "at least one
  test" let agents test every promise in every layer and every edge case
  they could think of; tests then outgrew the product two to one.
- **Tests are planned before they are written.** Each phase writes a test
  map: one row per promise, its level, its test name. A promise is tested
  where it arises, behaviour many resources share is tested with all its
  cases where it is implemented and with one case per resource to show it
  is wired in, glue code and configuration get no test, and only edge cases the
  requirement names, that happen in normal operation, or that would destroy
  data or leak a secret. The map is checked before the tests are written;
  afterwards a Grep finds every test name, and finding none is a failure.
  The rule for shared behaviour once said only "one table-driven row over
  all of them"; in the reference project's second phase the planner tested
  paging, filters, sorting and labels where they were implemented and then
  again with every sort key and filter on every endpoint, and test code
  grew to 1.5 times the product code.
- **Tests come first, from a separate agent.** The `test-writer` does not
  see the implementation and writes exactly the rows. Tests written by the
  agent that implements would check what it built, not what was asked; a
  separate writer keeps an objective "done" for a phase that runs without
  questions.
- **A writer's share is limited like a plan.** In the reference project's
  thirteenth phase, the client matrix, two writers wrote about 3,000 lines
  of end-to-end tests each; their context grew to 232k tokens and they used
  36M tokens, nearly as much as all nineteen implementers. Plans had a size
  limit, writers had none. So the planner splits a writer whose rows come
  to more than about 800 lines of tests into parts by test file, run one
  after another, the part with the shared harness first. In phase 62 of
  the fourth project four parts ran that way for 22 minutes, although
  only the first wrote the helpers the three others used. Since 0.56.1
  the part that owns a shared helper runs first and the others together.
- **Only what a change can break runs during development.** A plan runs its
  fast checks while it repairs and its own end-to-end tests once they are
  green. A phase's close runs the unit suite and the linter in full and the
  end-to-end tests of what it covers and changed, by test function. All
  end-to-end tests run at the end of a milestone, before its tag. A green
  test is not run again on unchanged code.
- **End-to-end tests share what is expensive**: one environment per run,
  one run of an expensive step for all checks that need it, the
  environment's lifecycle as one sequence, booted machines shared, waiting
  subtests in parallel, time limits tested with a test clock.
- **Parallel tests take a shared limit in one step, and a run shows its
  progress.** In the reference project's fifth phase the close's full
  end-to-end run hung for over an hour: rows that need two servers took
  their slots one after another, and three of them each held one slot
  while waiting for another. The run had a limit of three hours and logged
  nothing until the end, so the hang showed only as time passing; after
  the fix it took 22 minutes.
- **Every waiting step has its own deadline.** In the reference project's
  eleventh phase a browser test read a form control before the form had
  rendered; the framework's click then waited for an element that never
  came, without a limit of its own, until the test's limit of 40 minutes,
  and printed nothing meanwhile. The rule against fixed waits was there,
  but the test-writer did not take the framework's built-in waits for
  waits. With a deadline per action the next run named the control after
  76 seconds.
- **A promise an existing test proves gets no second test.** In the
  fourth project the user noticed that phases changed code, added little
  and still added tests. Counted over nine phases, the product replaced
  lines (phase 52: 332 added, 258 removed) while the tests only grew
  (813 added, 93 removed). Read, phase 52 had moved the mail settings
  from a page into a card under new requirements: the old tests were
  pointed at the new address with six changed lines, and new tests
  saved the same settings and sent the same test mail again. The map
  is written per requirement of the phase, and nothing made the planner
  look at the tests that were there. Phase 53, which built new
  behaviour, was wider than needed in two ways: a test repeated the
  sizes eleven widgets state in their code, and the end-to-end test
  worked the placing rule out again in eighty lines although a fast
  test proves it with its cases. Since 0.55.3 the planner searches the
  tests before a row gets a new one, and the two other kinds of row are
  ruled out. All tests of that project, 49,000 lines, were then read
  twice, by this repository's session and by the project's own with
  three patterns given: both found the same sure duplicates, about one
  per cent of the lines, so the size comes from what is promised and
  not from tests written twice. What the project's session did not
  find it had not been asked for: about 600 lines of helpers copied
  into test classes, and about ten tests that something removed is
  gone. Those came from eight requirements, seven of them with a clause
  a change had added when it moved a page, a switch or a right, so that
  the change could be checked. Since 0.55.4 no requirement says before
  the first release that something earlier is gone.
- **Findings about the tests get no tests about the tests.** The proof is
  that existing tests stay green, plus a measurement.
- **Product code holds what the product uses, and "every" is measured
  by what the product collects.** In the first phase of the fourth
  project a documentation test needed to know which extension points
  exist, and a list of sixteen names went into the product, read by that
  test alone. Forty phases later the list lacked a point modules can
  hook into the login, named one that belongs to a core module, and
  had become the measure of a second requirement. A read of the whole
  product found thirteen places of that kind: three such lists, and ten
  parameters, overridable methods and configuration entries that exist
  so a test can change behaviour, one a branch on the test environment,
  one commented "added for the tests". No rule named it: the reviewer
  removed what nothing sets, and a test set it. The same read measured
  what protects the data: every one of 128 pages checked its right, and
  nothing but the login was closed where a page says nothing, so no test
  would have noticed the page that forgets. The user's rule is that
  product code holds only what the product uses. A place where a test
  replaces something stays allowed when the product passes through it
  with the real thing, because a clock or a path that can be passed in
  is ordinary design. The session that then planned the checks proposed
  none for queries put together from input, because tests do not read
  source files; the project's code analysis ran in every build. "A
  check" names it since.

- **Before the first release nothing converts an earlier state.** The
  fourth project, whose first milestone is the whole product, had no
  installation anywhere, and its phases planned a migration with its
  test for every change of stored data: phase 52 one that removes the
  grants of two rights, phase 55 three for a switch that became a right
  and a field flag that became a choice of three, promised by two
  requirements and a success criterion. The user saw it on 2026-12-27
  and called it dead code; the build session passed the rule into the
  running phase 55, which took the migrations out again, and a backlog
  phase removed the earlier ones. Nothing had told the planner that
  there was no earlier state. The sign is the roadmap: a released
  milestone and an adopted one leave a line `Done:`. An adopted project
  may have installations or none, so on the user's word the adoption
  asks and notes `Installations: none` or `yes`, the upgrade asks the
  projects adopted before, and Release sets `yes`. Since
  0.55.0 the project CLAUDE.md, the planner, the reviewer and Design say
  it. The first phase planned under it, phase 53 of the same project,
  added two columns to the migration that creates a table. A fresh
  worktree got them; the test databases of the main checkout, created
  before, did not, and 202 tests failed there at the close. The phase
  ran its suite in a fresh worktree instead, and the main checkout was
  repaired only because the build session told the resumed phase to
  drop and recreate the databases. Since 0.55.2 the plan that changes
  what creates stored data has "Checkout setup" build the test database
  anew, which the close runs in the main checkout anyway, and the result
  says that an installation of the user has to be set up anew.

### Checks a project builds

Phase 39 of the fourth project was to add a scanner against the running
installation, an analysis that follows input through the code and a
code-scanning workflow. It ran twelve hours, the user stopped it and had
everything deleted. What follows is what the plugin let happen; 0.44.0
holds the rules, 0.45.0 the tool.

- **A check starts from what it protects.** The user had asked whether
  penetration tests and fuzzing make sense. The session answered with a
  tool, and three minutes after "yes, build it in" the requirement read
  "a scanner attacks the installation, logged in as the administrator".
  The review of a change that adds phases was left out "because it is
  only one requirement". Half a day into the phase the user asked what
  an attack protects when the attacker is the administrator anyway; they
  had wanted the data protected against the unauthorised and against
  accounts with few rights. So a change that adds a check first shows
  what is protected against whom, what the check can and cannot show,
  what it costs and what is there already, and a requirement says what
  holds, never the tool. The project then planned fast tests over every
  address instead, which answer the user's question in seconds.
- **Whoever builds a check does not prove it alone.** All five
  requirements had the level `none`, which is for wiring: no row in the
  test map, no test-writer. The implementer built the scan and showed
  once, by hand, that it fails. `wcc tests` printed "0 rows, 0 without a
  test", and the phase called that right. Every rule against SQL
  injection was skipped by a wrong setting through two passing runs and
  two reviews. A requirement that promises that something is found or
  refused is behaviour: a test-writer plants the fault before the check
  exists.
- **Success criteria are not reworded.** The roadmap said "a planted
  finding of medium risk makes the run fail"; the planner made it "one
  accepted entry taken out of the accept list", which shows that the
  list works and nothing about the scanner. A planted injection would
  have shown the skipped rules in the first run. A criterion the planner
  doubts is the user's question, and the verifier and the reviewer hold
  the proof against the roadmap's wording.
- **Green means it ran.** The scanner logged "skipped plugin" and
  "invalid value" for its own configuration and cut eight attack rules
  off after three minutes each; the runs passed and were reported green.
  The cap came from the experiment and was recorded nowhere. Whoever
  reports a run names what it skipped, cut off or refused, a limit that
  costs coverage is a decision, and the reviewer of a plan that builds a
  check reads the log of its run.
- **Research says what it tried.** The feasibility-checker ran its
  experiment with one setting and proposed the opposite one without
  running it; the planner fixed the proposal under "Interfaces", and the
  implementer built it with names the tool does not know. Results mark
  what was tried and what is only proposed, and a proposal is the first,
  short task of the plan that uses it.
- **The builder does not judge the findings.** All findings of the
  scanner and 120 of the analysis were ruled false positives by the
  Sonnet implementers that had to finish their plans; ten exceptions
  silenced the analysis, one of them "nearly all of the file findings",
  and the review passed in a minute. The reviewer checks each reason in
  the code. The first rule sent every exception wider than one place to
  the user; they asked whether the reviewer could not judge that first,
  so it passes what can hide nothing, has the rest narrowed, and only
  what cannot be narrowed becomes an open decision.
- **A long run is not repeated to see.** One plan made ten scan runs;
  three of 32 minutes failed on the same abort, one after a change of
  the logging only. The runner had no way to scan one user alone, so
  every attempt began again with the two others. "Three repair attempts"
  was there and read as not counting experiments. Each failed run of
  more than about ten minutes counts, the cause is shown with the
  shortest command first, and a plan that builds such a run builds it so
  a part runs alone.
- **A phase that works in circles is noticed.** The phase's main
  session waited for one agent from 07:08 to 15:18, the coordinating
  session was not woken once in twelve hours, and the progress line read
  the first sixty characters of a shell command for ten of them. The
  user asked nine times how far it was; each answer cost the coordinator
  a look into the phase's logs and worktrees, which is how the faults
  were found and what the session is not there for. Quiet was the only
  alarm, and a phase that scans is not quiet. Long runs now go through
  `wcc run`, so the tool knows which run of which plan is going and how
  the earlier ones ended, shows that, and counts the failed ones instead
  of the agent. `wcc progress --wait` returns when one agent has worked
  ninety minutes (`Plan limit:` for projects with longer plans), the
  phase going on: the user had ruled out anything that stops a night's
  build, so the session only looks and has the one plan ended that
  turns in circles.
- **Stopping and removing a phase is the tool's.** After the stop the
  scan script and six containers ran on and were ended by hand. The
  session then said the phase was removed; the user found the worktree
  and the phase folder still there. `wcc phase-stop` ends what the
  agents started and the containers of the plans' worktrees, which it
  knows by the folder Compose started them from; containers of the main
  checkout it only names, because they may be the user's installation.
  `wcc phase-drop` removes a phase that is not merged and prints what it
  did, so nothing is reported from memory.
- **Agents do not push.** A plan pushed a throwaway branch with a
  planted injectable workflow to the public repository, to see the
  code scanning find it, and deleted it; the coordinating session later
  told the user that nothing of the phase had ever been on the host.

### Implementation

- **One milestone per run, started by the user.** Every phase reads the
  project files afresh, so what an earlier one left in the context helps
  nothing and is sent again with every call. One phase per run, each
  started by hand, was the rule and the default for that reason; the user
  preferred to pay it rather than start every phase, and since 0.39.0
  `Chain phases: yes` is the default: the phases of a milestone follow
  each other in one session, each reading the files again, and
  `Chain phases: no` brings the single phase back. Running each phase in
  a session of its own without the user was tried in Claude Code Desktop and does not work: a session that
  starts child sessions is woken at every turn end of the child, not when
  the phase is done, and after many such wakes the app waits for the
  user; a scheduled run is refused the creation of the next scheduled
  task while nobody has opened it. With the chain, a phase marked
  `Stops for: manual check` would end it at once, so
  `Manual checks: at the end`, the default with the chain, closes such a
  phase and collects the checks for the end of the milestone, at the
  price that later phases build on what nobody has looked at. The skill
  first named the stop and added the exception for the chain after it; in
  the first project under 0.39.0 the second phase, marked for a manual
  check, stopped unmerged with the defaults set and offered `/wcc:report`.
  So "Manual requirements" now decides by the options first, and a
  chained report asks nothing.
- **The main session stays small.** Everything in its context is sent
  again with each of its turns, and a phase has about two hundred. In the
  reference project's first phase under 0.31 the main session read and
  wrote the whole planning before the first plan started and carried that
  through every later turn: its context grew from 80k to 430k tokens and it
  used more than all implementers together. So the `planner` agent reads
  the planning documents and the code, drafts the assumptions of
  "Discuss" and writes PLAN.md and TESTS.md; the main session gets the
  waves. It reads STATUS.md and ROADMAP.md by the parts it needs; output
  goes to files; agents get the plan ID and the phase folder instead of
  copied text, read what the plan's `Reads:` line names, and return a short
  result in a fixed form; the `researcher` writes RESEARCH.md itself. STATUS.md
  lines stay one or two sentences and a finished phase shrinks to one line
  in ROADMAP.md, so the files every skill reads stay small.
- **Plans are small**: one component, one to three tasks, no task over five
  files, about 400 lines, also when a plan bundles backlog items. An agent
  sends its whole context with every turn, so a large plan costs more than
  two halves; in the reference project one oversized plan used a fifth of
  its phase's tokens.
- **Waves are computed when planning**, from the dependencies and the files
  of each plan. A plan that depends on another starts only after
  that one is reviewed.
- **Four agents at the same time by default.** In the
  reference project two agents finished a phase in 1:25 h instead of 2:09 h
  with fewer tokens and no conflicts; each agent costs the same alone or in
  parallel. `Parallel agents:` allows one to four. Two was the default as
  the measured value; the user set it to four with 0.39.0, which has not
  been measured.
- **Plans carry what agents share.** "Interfaces" in PLAN.md holds the
  signatures new in the phase that tests and several plans build on, so
  test-writers working per component before any code exists agree with
  each other and with the implementers.
- **Implementation runs in its own agent**, the `implementer`, with only the
  tools it needs and its fixed rules, so the prompt holds only the plan ID.
- **The implementer reports after its commit, not with it.** In the
  third project three of twelve Sonnet implementers sent their commit
  command and the hand-back of their report in one step, and because the
  commit hash was not known yet the report read "placeholder". The phase
  noticed, looked at the branch itself and ran the checks again, which
  cost its turns. The agent now writes the result only after its last
  command has returned. In phase 04 of the example module the
  doc-writer, a Sonnet agent as well, handed back "placeholder" the same
  way; since 0.54.2 it has the rule too. A day later the doc-writer of
  backlog phase B4 of the fourth project did it again, with the rule: the
  phase had told it to commit, which it never does, as phases had in
  about thirteen of seventy runs, because the skill said only that the
  phase commits the documents. The phase then checked the work itself.
  Since 0.54.4 the skill says that the doc-writer does not commit, and a
  phase asks an agent once for a result that came back empty.
- **Agents wait for their own commands inside their turn**, with a
  foreground loop for long ones; a command still running when an agent
  returns wakes the main session again and again.
- **No debug access in the product, no way around a protection.** The
  rules forbid it and the reviewer searches every diff for it.
- **Repairing and adding is allowed, changing and replacing stops the
  plan.** When in doubt, it stops. The rule protects what others build on;
  what a plan's own change leaves without any caller may go, also from an
  internal interface, while a public one (API, file format, command line,
  configuration) keeps it. In the reference project's first backlog phase
  a plan replaced the per-server metrics call with one for all servers,
  the old method stayed in the platform interface with no caller, and the
  phase asked the user whether to remove it.
- **A plan stays in its files.** In phase 62 of the fourth project an
  implementer changed a file outside its plan that the plan beside it
  changed too. git joined both without a conflict, each review had seen
  one side, and the joined file was read by nobody. The planner's rule
  that plans of one wave touch different files was there and binds only
  the plan. Since 0.58.0 the implementer stops where another plan names
  the file and marks a file no plan names, and `wcc plan overlap` lists
  what two plans changed before a merge.
- **Three repair attempts, then block late.** Dependent plans are skipped,
  the rest is finished, then `BLOCKED` follows.
- **A failure from outside the plan goes to a fresh implementer.** In the
  reference project's third phase the rebuild plan was written in minutes;
  its end-to-end run then hit three defects of other components, and the
  same agent chased them for two hours with a context of up to 250k
  tokens, more than half of all implementer tokens of the phase.
  Experiments did not count as repair attempts. Now the implementer stops
  once its own part passes the fast checks, and a new one fixes the cause
  from a small context; one review covers the plan and the fix.
- **Only the main session writes the shared documents**; subagents report.
  The exceptions are the phase's PLAN.md and TESTS.md, which the `planner`
  writes first, and its RESEARCH.md, which the `researcher` writes.
  `/wcc:change` may run in another session while a phase runs. In the
  reference project's twenty-first phase it inserted phase 23 before the
  last phase; the close then cut its own roadmap entry by a script "up to
  phase 16", from the roadmap it had read at its start, took phase 23
  along out of ROADMAP.md, and named phase 16 as next in STATUS.md. So
  the close reads both files again and cuts only up to the next entry.
- **Git rules for parallel agents**: stage by name, no stash, no reset, one
  branch per plan; worktrees are removed after their merge without force.
  A worktree git calls modified with an empty `git diff` has a stale index
  entry (in the reference project the size of a file's CRLF version after
  it was rewritten with LF); `git add` of the named files clears it, where
  `--force` would also discard real changes.
- **One branch per phase**, so the base branch holds only finished phases;
  one branch and one tag per milestone. Skills that change planning
  documents between phases commit them, and a phase commits what another
  skill left in `.project/` on the base branch before it branches: in the
  reference project `/wcc:change` settled an open decision without committing it,
  and the next phase took the changed files along on its own branch, so
  the base branch lacked the decision until that phase was merged.
- **A phase is one commit of the history.** After ten days the fourth
  project had 1,881 commits on its milestone branch: 669 that changed
  code, 508 of planning documents alone, 464 merges, 135 of tests alone
  and 105 of documentation, about 24 per phase, because plans are small
  and each is a branch with its tests committed first. The user found
  that unreadable; what the phases built was not to be seen in it. Three
  ways were named: leave it, one commit per milestone on `main` at the
  release, one commit per phase. The user chose the third: a number of
  commits is fine, and a phase is the unit they think in. Since 0.56.0
  `wcc phase-merge` takes the phase over with `git merge --squash` and
  deletes the branch; inside the phase nothing changed, because building,
  reviewing and resuming need the plans' commits. What is lost is which
  plan changed which line, once the phase is closed. A squash had been
  ruled out before for the release, where it would have lost the phases
  too. The commits planning sessions make between phases stay single.
  The command says whether the content is what the checks ran on,
  because the commit a check names is no longer in the history.
- **No falling back to a similar package name**: a near miss may be
  malicious.

### Reviews and backlog

- **Reviews have a stopping rule**: blockers are fixed, one round per plan,
  the architecture is not up for debate.
- **The reviewer removes what cannot be needed**: a guard for a state never reached, a check made elsewhere, an
  option nothing sets, a generalisation with one use. Only with evidence
  from the repository. It is the counterweight to agents that harden
  everything.
- **A reviewer's bug follows the path through the code.** In the
  reference project's twenty-eighth phase a reviewer reported that an API
  error fault on reads breaks the tray's fault pages, as a blocker and a
  backlog item. The tray reaches the API only through a proxy the fault
  layer never touches, as a requirement promises; the reviewer had assumed
  otherwise and run no test. A fix and a false backlog item followed. So a
  bug that depends on another component names where the code shows that
  behaviour.
- **The backlog is a parking lot.** An item needs a severity (`security`,
  `data`, `bug`, `later`, `minor`) and a stated consequence; at most two per
  review and verifier, usually none. Nothing in it is scheduled by itself:
  `/wcc:phase` and `/wcc:status` show the count per severity, and the user
  takes items in with `/wcc:change`, which makes them a backlog phase. With
  automatic backlog milestones, reviewers filled their quota and those
  milestones took longer than feature work while writing mostly tests.
- **The phase is checked as a whole.** The `verifier` works backwards from
  the success criteria and requirements, checks every row of the test map,
  the documentation and ARCHITECTURE.md against the code, and believes no
  report.
- **ARCHITECTURE.md holds what other components build on**; how a component
  works inside goes into code comments.

### Manual checks and feedback

- **Manual checks have a guide** in `CHECKS.md`, written at the close while
  the code is fresh, and stop a phase only if later phases depend on them.
- **`/wcc:report` walks the user through them** one at a time: Claude
  prepares what it can, says what should happen, and
  saves each answer at once.
- **Findings are sorted with the user**: bugs become a feedback phase with a
  failing test first, minor findings are parked, and a wish is worked into
  the documents by the steps of `/wcc:change` and then built like a bug.
  Whatever concerns a phase waiting in `MANUAL_CHECK` goes into that phase.
  While a phase is running they wait in FEEDBACK.md.
- **Report is for what is built, change for what is new.** The line ran
  first between recording (`/wcc:report`) and changing the documents
  (`/wcc:change`); in the reference project's fourteenth phase the user's
  findings were mostly wishes about the console just built, each went from
  report to change, the user wanted all of them in the waiting phase, which
  no skill offered, and found the difference between the two skills hard to
  explain to others. Users think in "I noticed" and "I want something new",
  so the skills split that way.

### State

- **State lives in files, not in the context**, so phases can be
  interrupted and resumed: check marks in the plan, phases as roadmap lines.
- **DECISIONS.md holds only what is valid.** Agents find entries by
  searching for a component, so a revoked entry next to the one that
  replaced it shows two answers, and only the dates tell them apart. In
  the reference project the file had grown to 343 entries by the tenth
  phase; no agent had yet taken a revoked entry for valid, the rule
  came before that. An entry that revokes or changes one names it under
  `Replaces:`, and the old one is deleted.
- **What the code says is not kept twice.** After 54 phases of the
  fourth project, whose first milestone is the whole product,
  DECISIONS.md had 955 entries and 386 KB and EXPERIMENTS.md 202 entries
  and 394 KB; nothing was to be removed before the release, and the
  user worried about the tokens. Measured over a day, 71 of 109 agents
  read planning documents, 14 KB at the median and 106 KB at most, so
  the cost was small and the growth was the problem: three quarters of
  the decisions were choices of single phases at a low cost of change
  (where a checkbox sits, how a command asks), which the code and its
  tests say. Since 0.52.0 such a choice is written only into the
  phase's `CONTEXT.md`, where the reviewers of the milestone look and
  which goes with the phase folder at the release; `wcc tidy` removes
  what is there already, at every release and before on the user's
  word, which Build offers when `wcc status` counts a hundred. The risk
  taken: a reviewer may report a deliberate choice of an earlier phase
  as a fault. The user asked for the experiments too, because the code
  confirms most of them: a confirmed one goes when no document and no
  open phase names it, a refuted one stays, since nothing in the code
  says what was tried in vain. The user also asked whether the tool
  could print one entry; agents had listed headings with Grep and read
  by line numbers, so `wcc list` and `wcc show` do it. Measured on the
  same day, most of what agents read of the planning was the phase's
  own PLAN.md: 81 searches and 37 reads, 930 KB, by agents looking for
  their plan. `wcc plan show` prints a plan with the interfaces and its
  rows of the test map, `wcc phase-show` a phase with its requirements
  (0.53.0). The research of a phase, 50 KB in two phases looked at, was
  read whole or searched by each agent, while the planner already named
  in `Reads:` the headings a plan needs; `--reads` resolves that line,
  for the research as for sections, decisions, experiments and
  requirements, so an agent gets in one call what it was told to read.
  Four plans of the fourth project gave 7 to 31 KB that way. The
  verifier only reads and has no shell; the user proposed an exception
  for `wcc`. An agent's `tools:` takes whole tools, so a shell for `wcc`
  is a shell for everything, and the tool itself also writes. So the
  phase writes `wcc phase-show` into `PHASE.md` of its folder and the
  verifier reads that. The user also wanted the skill to notice the size by itself:
  `wcc status` prints `Tidy:` and `Large:`, and every call of
  `/wcc:project` offers the clean-up once, not Build alone. On
  2026-12-28 a session of the fourth project shortened DECISIONS.md by
  hand, where `wcc tidy` found nothing more: 73 of 339 entries went, 22
  of them "Upgrade to wcc <version>", one per upgrade, which said what
  the version line and the commit say. Since 0.55.6 the upgrade writes
  an entry only for an answer of the user, and `wcc tidy` takes the
  notes that are there. The rest the session removed by reading
  (corrections of documents that are done, entries a requirement says
  by now); the tool keeps every entry that names the user.
- **An entry inside the format block is an entry.** DECISIONS.md shows
  its format in a code block at the top, and "newest entries first"
  puts a new entry above the first heading, which is the sample's. From
  the upgrade to 0.48.0 on, the sessions of the fourth project wrote 21
  entries into that block, and the tool, which skips headings in code
  blocks, did not list them: in phase 47 an agent asked `wcc show` for a
  decision of phase 46 and got nothing. Since 0.53.1 the tool reads
  them, `wcc check` warns, and `wcc tidy --yes` writes them below the
  block. The cause stayed: phase 50 of the same project wrote its
  decision above the sample's heading again, noticed it and moved the
  entry. Since 0.54.1 the format names the heading in a sentence and
  shows only the lines below it, and a comment at the end of the head
  says where a new entry goes. The same phases wrote `Phase: 47` where the format says `phase
  47`; `wcc tidy` takes both.
- **What is finished is deleted, not filed.** Full entries of finished
  phases, worked-off backlog items and revoked decisions first moved to
  ROADMAP-DONE.md, BACKLOG-DONE.md and DECISIONS-DONE.md, files no skill
  read. With 0.39.0 the user dropped them: what is done is done, and the
  git history keeps it. The release notes, which were written from the
  success criteria in ROADMAP-DONE.md, come from the milestone's
  requirements since.
- **Phase folders are never in git.** They were committed on the phase
  branch at first, so worktrees held them and a milestone tag kept them
  after `/wcc:release` removed them (below). The user then wanted them out
  of git altogether, and deleted at the release with nothing kept: they
  are working files of a run, and what holds stands in DECISIONS.md,
  ARCHITECTURE.md and the documentation. So `.gitignore` holds
  `.project/phases/`, agents get the folder's absolute path in the main
  checkout because a worktree lacks it, committed files do not point into
  it (the project CLAUDE.md says so, and `/wcc:upgrade` resolves the
  references older projects have, so `/wcc:release` has none to rewrite),
  assumptions a phase accepts without a reply go to DECISIONS.md, because
  `CONTEXT.md` would otherwise be their only record, and an interrupted phase resumes only in the checkout that began
  it.
- **A finished milestone leaves no phase folders behind.** At the end of
  the reference project's first milestone `.project/phases/` held 33
  folders that no skill reads, with plans and assumptions long out of
  date, next to five references from DECISIONS.md into them, and an
  experiment had left a file `NUL` in the root. Before the first
  publication the user did not want plans in what `main` shows, but wanted
  to keep branches and real merges for later fixes; a squash would have
  lost the history, a second repository for the phase folders would have
  meant two places to commit. So each milestone has its own branch, the
  base branch of its phases. `/wcc:release` deletes the folders, tidies branches, worktrees and stray files,
  and merges the milestone into `main`; until 0.39.0 the folders were
  committed and the milestone's tag kept them. Publishing belongs
  to the same step, because it starts from what `main` holds then, so the
  skill also pushes and tags the version when "Release" in SPEC.md
  describes how; the phase that builds CI and the release workflow does
  not publish. It is a skill of its own, run between the milestone's tag
  and the next milestone, because it deletes and publishes and asks once
  first. It needs no migration: a project without the section publishes
  nothing.
- **Formatters keep off the planning documents.** In the first project
  under 0.40.0 the setup's formatter reflowed `.project/` and joined the
  success criteria of every phase into one line; `wcc check` found it at
  the next step. The setup now excludes `.project/` and the project
  CLAUDE.md when it configures linter and formatter.
- **The milestone tag follows the milestone.** The close of the last
  phase set `wcc-milestone-<n>` "unless the tag exists". In the first
  project under 0.40.0 the user's wishes at the manual checks became a
  fifth phase of the same milestone, and its close left the tag on the
  fourth. The tag is local and never pushed, so the close and Release
  move it to the head of the milestone branch.
- **The release is noted before the merge.** Release wrote the line
  about the published version into STATUS.md as its last step. In the
  second project under 0.40.0 that commit came after the merge and the
  tags, so `main` and `wcc-milestone-1` lay one commit behind the
  milestone branch and did not say that they were released. The note
  now goes into the clean-up commit, and is corrected only if the
  publication fails.
- **`DONE` waits for the manual checks.** In the third project the user
  wrote "publish it as soon as F1 is done" while the check of F1 was
  asked. The session set `DONE`, published, recorded that the check was
  open and left the phase folders, because the release question had been
  skipped: a published milestone with the status `DONE` and one open
  check. The tool now refuses `DONE` while "Open manual checks" has a
  line, so the session asks the check first.
- **The upgrade edits the project CLAUDE.md in the open.** The upgrade
  of the fourth project to 0.58.0 wrote its three new lines into the
  project CLAUDE.md with a Python script through the shell, and the
  permission check of auto mode refused it without a reason; the earlier
  upgrades had used the edit tool. The session left the file and went
  on, which was right. Since 0.58.1 the upgrade names the edit tool and
  says what to do when an edit is refused. A `wcc` command that writes
  the lines was left out: it would get past a check that is the user's.
- **A project rule older than a default is asked about once.** The
  reference project had decided "phases do not push" before the plugin
  let every phase push its milestone branch, and its CI ran only on
  `main`. The upgrade to 0.40.0 kept the rule, as it keeps every rule of
  a project, and said nothing; the user wanted the project to follow the
  plugin. A migration entry now detects the old rule and asks.
- **Several repositories are worked on from the folder above them.** The
  fourth project grew a second repository, a module that requires the
  core. Checking the core out inside the module was the first idea and
  the user doubted it; their own was a skill called in the parent folder
  that finds the projects below and hands the work out. So the parent is
  a workspace: no repository, no planning, two files, and every wish
  goes into the documents of the project it concerns. The user's
  condition was that a module phase which finds the core lacking
  something does not wait for them to carry it over, least of all at
  night. A phase never writes into another repository, so it blocks that
  one plan, finishes the rest and names the need under `Needs:`. Build
  finds the neighbour through the workspace, also from a session inside
  the module, and puts a need phase (`N<n>`) before the neighbour's next
  phase. That phase, which reads the neighbour's documents anyway,
  decides what the need means there: what only adds is built and
  recorded as an assumption, what changes or replaces something existing
  becomes an open decision of that project, and only the plan that
  asked waits. Deciding it in the coordinating session was left out: it
  would have to read the neighbour's requirements and architecture, and
  it is woken after every phase. Without a workspace the same phase
  simply ends blocked, with what the other project lacks. SPEC.md of the
  module was to repeat the version of the core it requires; the user
  asked what that says when the core is long past it, and the manifest
  is the one place for it. What a need phase adds is in no released
  version of the core, so the module's release was to wait for the
  core's; the user found that blocks too much while the core has no
  release at all. It is a sentence in the one question Release asks.
- **A line in flight says when the waiting is over.** The example
  module of the fourth project had two requirements that waited for
  planned phases of the core, as words in its roadmap and as lines in
  WORKSPACE.md. The core built both phases in a session of its own;
  nobody said that the module's phase could now be built, and the core
  reported its milestone as built while a requirement of its own waited
  for two phases of the module. The user took the module's roadmap for
  out of date. The tool now reads the roadmap of the other project for
  every line, `wcc status` of a project prints the lines that name it,
  and Build passes them on. The lines are not removed by it: they also
  say what should not be released first. A day later four of eight
  lines read "needs … from …" although both sides were built, and the
  user noticed that nobody tidied the list: the template described a
  second form of the line and its removal, and no step of any session
  made either. Since 0.54.0 the tool does both (`wcc workspace tidy`),
  called by Build after a phase and by Release.
- **A phase that waits for another project is not started.** The demo
  module of the fourth project was approved while its first phase
  builds on four phases of the core that were only planned. `wcc
  status` showed the line in flight, and nothing kept Build in the
  module from starting the phase. Since 0.51.0 the tool says `Next
  phase waits:` when a line in flight begins with the project and the
  next phase, or one of its requirements, and names phases open in the
  other roadmap; Build then asks whether to build those first. A line
  for a single plan is left to "A phase needs another project".
- **A new project can begin in the workspace.** The user brought an
  idea for demo data into the workspace session. The rules knew wishes
  for projects that exist and the adoption of code; the session found an
  earlier decision that this is a module of its own, made the folder and
  began with Problem, which was right and its own idea. `workspace.md`
  names the way since 0.49.0. For the next module the session made the
  folder `module-paypal` without a word: Problem asks for the name last,
  and here the folder is needed first. The user missed the question, so
  since 0.53.2 the workspace asks it before it makes the folder.
- **A draft names what it uses of another project without a promise.**
  The first draft of the demo module of the fourth project said that
  everything works without a change to the core, after a read of the
  core's code. It was true, and the module would have written members,
  roles, passwords and mass mails through services the core's handbook
  promises to no module, acting as the administrator by a way described
  nowhere. The user asked what was to be documented there, and from the
  answer came five phases of the core: its services check rights and
  input themselves, a command acts as the system, the handbook describes
  the services. Nothing in the draft had put that question, so since
  0.50.0 it is a point of the draft.
- **Folders are counted, because nobody sees them fill.** After 62
  phases the fourth project had 730 product files in 100 folders, a
  median PHP file of 48 lines, and flat folders of 60, 49 and 32 files;
  its Dockerfile had grown to seven stages, one per phase that needed
  one. Every plan had added a file or a stage, and every review had
  seen the diff of one plan. The user had the layout rebuilt in a phase
  of its own and set a rule of about 12 files per folder. Since 0.58.0
  Design lays out the folders and agrees a `Folder limit:`, the planner
  places files by it and gives what has one use no file of its own, and
  `wcc folders` names at every close the folders the phase filled beyond
  the limit and the large files it made longer; the verifier makes a
  backlog item of what no document explains, never a blocker. Whether
  the planner's rule changes what is planned is untried.
- **A scratch folder goes when its content is in a document.** On
  2026-12-28 a handover of the fourth project ordered the experiment
  folder deleted after the commit; the list of 42 services a later phase
  was to build stood only in a file there, and the documents held its
  numbers. The next session deleted the folder as told. The list
  survived by chance, in the scratchpad of the session that had made it.
  Since 0.58.0 the feasibility-checker returns such data in its result,
  the folder is searched for before it is deleted, and a handover names
  no scratch file as the place of anything.
- **STATUS.md says where the project stands.** In the fourth project
  "Current state" had grown to 45 lines, thirty of them "Since phase
  <n>, run <command>" for the user's own installation, read again by
  every session and every phase. The phase brings the main checkout up
  to date itself ("Checkout setup" after its merges); what the user has
  to do before a manual check is part of that check's guide; `wcc check`
  warns above ten lines.
- **The development environment gets phases of its own.** Slow tests,
  root-owned files and a failing setup of the fourth project had no
  place: they are no bug of the product, cover no requirement, and as
  backlog items they would wait for the user to take them in. A tooling
  phase (`T<n>`) is built like a feedback phase and proven by the same
  tests staying green plus a measurement before and after.
- **What checks only the default branch waits for the first release.**
  `main` holds no code before it, so code scanning there checked nothing
  and reported nothing; Release switches it on and reads its first run.
- **`/wcc:upgrade` brings projects along.** It knows no project, only the
  migration catalogue and the current templates, changes the form of the
  files, never their decisions, and asks once.

## Bringing existing projects along

Whoever changes something that affects existing projects adds an entry to
`skills/project/references/migrations.md` in the same change: the version,
how to detect that it is missing, what the upgrade changes, and what is put
to the user afterwards. A project is affected when a skill, an agent or
the `wcc` tool newly expects, renames or reads in another form a section,
line, term or path in the project files. Rules only in `project-CLAUDE.md`
need no entry. The detection checks file content, never project names or
history. The upgrade runs by itself at the start of `/wcc:project` and
asks only where a line could be a rule of the project.

## Customising

| Wish | Where |
|------|-------|
| Fixed conversation language | Best in your own `~/.claude/CLAUDE.md`. In the plugin: "Language" in `skills/project/SKILL.md` and "Language and documents" in `project-CLAUDE.md` |
| Different document language | The language rule in both skills and in `project-CLAUDE.md`, templates in `assets/`, return language in `agents/*.md`, and every key term (see "Language") |
| The loop, the modes, how questions are asked | `skills/project/SKILL.md` |
| Several projects worked on from one folder | `references/workspace.md`, `lib/wcc/workspace.py`, the templates `workspace-CLAUDE.md` and `workspace-WORKSPACE.md` |
| What happens when a phase needs another project | "Plans that cannot be finished" and `references/needs.md` in `skills/phase/`, "A phase needs another project" in `references/build.md` |
| How an existing repository is taken over | `references/adopt.md` |
| What Problem asks | `references/problem.md`, `assets/IDEA.md` |
| What the draft in Design shows; form of requirements, test levels, phases | `references/design.md`, `assets/REQUIREMENTS.md`, `assets/ROADMAP.md`, `agents/spec-reviewer.md` |
| Checks and approval | `references/elaboration.md`; the mechanical ones in `lib/wcc/check.py` |
| Machine checks | Step 1 of `references/prepare.md` |
| How a phase is started and reported | `references/build.md` |
| Rules while a phase is built (what is allowed, stop conditions) | "During a phase" in `project-CLAUDE.md`; "Plans that cannot be finished" in `skills/phase/SKILL.md` |
| What a phase assumes and what it leaves to the user | "Prepare" in `skills/phase/SKILL.md`, step 1 of `agents/planner.md` |
| Plans, tasks, waves, size limits | Step 2 of `agents/planner.md` |
| What a removed worktree takes along | "Checkout cleanup" in the project CLAUDE.md, written by step 5 of `references/prepare.md`; `run_cleanup` in `lib/wcc/worktree.py` |
| Where plans are built, how a checkout becomes runnable | `WORKTREES_DIR` in `lib/wcc/terms.py`, `lib/wcc/worktree.py`; step 8 of `skills/phase/SKILL.md`; steps 5 and 6 of `references/prepare.md`; per checkout `git config wcc.worktrees <path>` |
| The build of what users get as a check | The bullet on `Delivery build:` in step 5 of `references/prepare.md`; step 10 and "After the phase" of `skills/phase/SKILL.md` |
| The command the CI and the close both run | The bullets on `CI run:` and on the workflow in step 5 of `references/prepare.md`; step 10 and "After the phase" of `skills/phase/SKILL.md` |
| Which files count as changed by two plans | `overlap` in `lib/wcc/phases.py`; "Shared files and merges" in `skills/phase/SKILL.md`; the paragraph after step 6 of `agents/implementer.md` |
| What counts as left with the container service | `left_in_docker` in `lib/wcc/phases.py`; the bullet on "Checkout cleanup" in step 5 of `references/prepare.md` |
| How many files a folder holds, which file counts as large | `Folder limit:` in the project CLAUDE.md, agreed in "Architecture" of `references/design.md`; `LARGE_FILE_LINES` and `GENERATED` in `lib/wcc/structure.py`; step 2 of `agents/planner.md`; check 9 of `agents/verifier.md` |
| What `wcc run` says about files not committed | `state_of` and `report` in `lib/wcc/runs.py` |
| What a phase reports about its checks, how long it waits for the CI | "After the phase" and step 10 of `skills/phase/SKILL.md`; "When a phase ends" in `references/build.md` |
| When a plan counts as too long, what a long run is | `PLAN_MINUTES` in `lib/wcc/progress.py`, `LONG_RUN_SECONDS` and `ATTEMPTS` in `lib/wcc/runs.py`; per project `Plan limit:` in the project CLAUDE.md; "While a phase runs" in `references/build.md` |
| What a stop ends, what a removed phase takes along | `lib/wcc/phases.py` |
| When a phase counts as quiet | `QUIET_MINUTES`, `REPORT_MINUTES`, `CPU_SHARE` in `lib/wcc/progress.py`; per project `Quiet limit:` in the project CLAUDE.md, written by step 6 of `references/prepare.md` |
| Which decisions and experiments `wcc tidy` removes, from how many on `wcc status` says so, from which size a document counts as large | `decisions_to_go`, `experiments_to_go`, `DAYS`, `WORTH` and `LARGE_KB` in `lib/wcc/entries.py`; what the conversation offers then: step 5 of "At the start of every call" in `skills/project/SKILL.md`; which assumptions a phase records where: "Prepare" in `skills/phase/SKILL.md` |
| Length of "Current state" | `STATE_LINES_MAX` in `lib/wcc/terms.py` |
| Work on the development environment | `skills/phase/references/tooling.md`, "Development environment" in `references/change.md` |
| Number of agents at the same time | "four" in steps 7 and 8 and in "Prepare" of `skills/phase/SKILL.md` |
| How tests are planned and how many | Step 2 of `agents/planner.md` (test map), `agents/test-writer.md`, "Tests" in `project-CLAUDE.md` |
| End-to-end rules, what runs when | `skills/phase/references/e2e.md`, "Tests" in `project-CLAUDE.md` |
| What is asked before a check is planned | "A check" in `references/change.md`; the rule for `none` and for naming no tool in `references/design.md` |
| What may be in the product for the tests, how "every one of a kind" is tested | Step 2 of `agents/planner.md`, rules 7 and 8 of `agents/test-writer.md`, the blockers of `agents/code-reviewer.md`, "Tests" in `project-CLAUDE.md` |
| How a check is proven, what counts as green, who accepts a finding | Step 2 of `agents/planner.md` (rows for planted faults), step 4 of `agents/implementer.md`, the blockers of `agents/code-reviewer.md`, "After the phase" in `skills/phase/SKILL.md` |
| Stricter or looser reviews | `agents/code-reviewer.md`, `agents/verifier.md`, `agents/spec-reviewer.md` |
| What enters the backlog, how it is worked off | `skills/phase/references/backlog.md`, the reviewer and verifier, "Backlog" in `references/change.md`, template `BACKLOG.md` |
| Manual checks and findings | `references/check.md`, `skills/phase/references/feedback.md`, "Manual requirements" in `skills/phase/SKILL.md` |
| Open decisions | "Open decisions" in `skills/phase/SKILL.md` and in `references/change.md`, "Before the first phase" in `references/build.md`, template `STATUS.md` |
| Clarification sessions, handover | `skills/project/SKILL.md`; while a milestone is built, "Handing over while coordinating" in `references/build.md` and `HANDOVER_TEXT` in `lib/wcc/hooks.py`; in a workspace, "Handover" in `references/workspace.md` and the `WORKSPACE_…` texts there |
| When the context reminder speaks | `WARN_TOKENS` and `HANDOVER_TOKENS` in `lib/wcc/hooks.py`, or the environment variables `WCC_CONTEXT_WARN_TOKENS` and `WCC_CONTEXT_HANDOVER_TOKENS` |
| Status values and allowed changes | `lib/wcc/terms.py`, the status table above, `assets/STATUS.md` |
| How plans are implemented | `agents/implementer.md`; its prompt in step 8 of `skills/phase/SKILL.md` |
| Folder for the planning documents | "All planning documents live in …" in both skills, `project-CLAUDE.md`, the agents, `lib/wcc/terms.py`, README |
| Documentation of projects | The topic in `references/problem.md`, "Documentation" in the IDEA and SPEC templates, `DOC` in `REQUIREMENTS.md`, `agents/doc-writer.md`, `agents/verifier.md` |
| How a phase reaches its base branch, what its commit says | `take_over` in `lib/wcc/phases.py`; step 10 of `skills/phase/SKILL.md` |
| Branch and tag names | `skills/phase/SKILL.md`, `references/change.md`, `references/release.md` |
| Model of an agent | `model` in the header of `agents/*.md`; the model of a phase in "Starting a phase" of `references/build.md`; the stronger model for a failed plan in step 8 of `skills/phase/SKILL.md` |

Paths starting with `references/` or `assets/` are in `skills/project/`. A
rule that appears in several places is changed in all of them; the project
CLAUDE.md and the agents must agree.

## Testing changes

```
python3 -m unittest discover tests
claude plugin validate .
claude --plugin-dir .
```

The first covers the tool and the hooks. Then try `/wcc:project` in an
empty test folder; reload the plugins after editing a skill or agent. With
a second copy of the plugin installed under the same name, disable it
first. Two test cases cover most of it: a small project with fixed rules
(a Tetris-like game) and a project that starts small with a large target
vision (a re-implementation of an existing API with many resource types).

## Conventions when editing

- The `description` of a skill decides when it triggers; keep the English
  trigger phrases. They match input in other languages by meaning.
- State a rule once, with its reason, in the place that uses it. Do not
  repeat it with emphasis, and do not add an example of an incident to a
  skill or agent: agents read every sentence as an instruction, and a
  growing list of special rules makes them do more, not better. Reasons and
  history belong in this file.
- Keep `skills/project/SKILL.md` short; what belongs to one mode goes into
  `references/` and is read when the mode is entered.
- What a rule can decide goes into the `wcc` tool with a test, not into a
  skill as an instruction to count or compare.
- Agents that only judge have read access (`tools: Read, Grep, Glob`); the
  `code-reviewer` also has `Bash` to read diffs and run tests and must not
  change files. The `feasibility-checker` writes only in
  `research/experiments/`. The `implementer` has no web access; what it
  needs to know comes from the `researcher` through the phase folder.
- Raise `version` in `plugin.json` with every change of behaviour, with a
  migration entry if projects need it.
- Adjust author and owner in `plugin.json` and `marketplace.json` when
  passing the plugin on under your own name.

## Decisions taken

- **The approval before anything is built stays**: the one fixed stop.
- **One command.** Eleven skills became `/wcc:project` with modes and one
  internal skill with 0.40.0; users found the line between the skills hard
  to explain, and the loop needs them in one place.
- **Milestone, phase, plan, task, wave, requirement, success criteria,
  mode** as the words for the levels of work, each with one meaning (see
  "Words").
- **Planning documents are English**, so others can work on a project; the
  conversation follows the user.
- **`.project/` as a hidden folder**, with a folder per phase.
- **`.env` is protected by a deny rule**, not a hook: the rule needs no
  script. Since 0.41.0 it is `Read(//**/.env)`, one pattern for the file
  wherever it lies, because the tool copies `.env` into every worktree;
  a second rule per place was the first idea and the user wanted one.
  The documentation says such a rule also covers the file commands of
  the shell it recognises and that others can still read the file, so
  the setup's trial run tries the read once. The plugin has hooks and scripts since 0.40.0, for what a rule
  cannot do.
- **No options.** There were none at first, five from 0.33 on, none again
  with 0.40.0 (see "Fixed behaviour"). What decides the result was always
  fixed: end-to-end tests run in full at the end of a milestone, the
  backlog runs when the user takes items in, and the agents keep their
  fixed `model:`.
- **Models by role** (the user's choice with 0.40.0, not measured): the
  conversation runs on the model the user picked. Build starts a phase
  with that model but never above Opus, because the largest model reaches
  the user's limits sooner and building needs less than planning. In a
  phase the planner, the test-writers, the reviewer and the verifier
  inherit Opus: the plan and the tests decide everything after them, and
  whoever checks must be at least as strong as whoever builds.
  `implementer`, `doc-writer`, `researcher` and `spec-reviewer` run with
  `model: sonnet`: plans are small and their tests exist. A plan Sonnet
  cannot finish, or a failure from outside the plan, goes to an
  implementer started with Opus before it blocks.
  `idea-gap-checker` and `feasibility-checker` run with `model: opus`
  whatever the conversation runs on: each runs once per project, a gap or
  risk it misses surfaces in the build, and the largest model adds little
  for its cost.
- **The rebuild was developed on the branch `loop`** and merged into
  `main` on 2026-12-10, after the user had run three projects with it.
- **Postponed**: a short path for single fixes after `DONE`.

## Open points

1. **Three projects have run under 0.40.0**, on 2026-12-09 and -10, each
   a small browser game from the idea to its release: two in the desktop
   app and one in Claude Code in the terminal. Their phases ran in
   processes of their own, 3 to 37 minutes and 1.60 to 8.10 dollars each,
   26 to 31 dollars per project, nine tenths of it Opus; no plan blocked
   and none that Sonnet could not finish. The plugin changed while they
   ran, so no project ran under one version. Untried: a blocked phase and
   its `--resume`, clarification sessions,
   the handover in the terminal, and `wcc progress --wait` stopping a
   process that lingers. The upgrade ran once, on the reference
   project from 0.36.0: one minute, no question, one commit, the
   project's own section of CLAUDE.md untouched.
   A fourth project, a web application of 37 phases built on
   2026-12-19 to -23 under 0.40.x, led to 0.41.0. Nothing of 0.41.0 has
   run in a project yet: the trial run of the worktrees, a phase waiting
   for its CI, the handover while coordinating with its card, a tooling
   phase, and the upgrade of a project with worktrees in the old place.
   The processor time of a phase was tested on Linux only. Taking over
   a repository (0.42.0) and the workspace with its need phases (0.43.0)
   have not run either. The context reminder in a workspace (0.57.0)
   and a handover there have run in the tests only. How
   a project gets the unreleased state of the one it builds on is left
   to "References" in its SPEC.md and has not been tried. The rules of
   0.44.0 for checks a project builds have not run in a phase. Of the
   tool of 0.45.0 one phase of the fourth project ran its close through
   `wcc run` (fifteen calls, one failed long run counted and shown);
   untried are `wcc run` used by an agent, the wake at the plan limit,
   the stop of containers (tried only with docker replaced; Compose
   only) and `wcc phase-drop` outside the tests. On 2026-12-25 the
   fourth project built a backlog phase and two security phases under
   0.46.1, 17 to 29 dollars and about two hours each: agents used `wcc
   run` thirteen times, a blocked phase was resumed after the user's
   answers and closed, the test-writers planted the faults before the
   checks existed, the reviewers refused product code that went past a
   new rule and checked the exceptions at their places, and `Accepted:`
   named them. The wake at the plan limit did not come up. In phase 44 and the tooling phase T1 `wcc run`
   named the commit of every run, and T1 ran the delivery build at its
   close; the note on files not committed did not come up. T1 brought
   the fast run from 16:41 to about 3:30 with eight processes, in four
   and a half hours and for 18 dollars, three hours of it measuring.
   The upgrade to 0.48.0 ran in the fourth project: it wrote
   "Checkout cleanup" with a script of about seventy lines in the test
   folder, tried it with a probe worktree, and named 83 old test
   databases without deleting them. Of 0.49.0 the way of a new
   project in the workspace ran, for the demo module, and the lines in
   flight showed their state; Build has not passed one on yet. Nothing
   of 0.50.0 to 0.53.0 has run in a project; `wcc tidy`
   was only counted on the fourth project (681 of 949 decisions and 73
   of 206 experiments could go), and whether reviewers find a choice in
   the `CONTEXT.md` of an earlier phase is untried. `wcc phase-merge`
   (0.56.0) has run in the tests only: untried are a close that uses it,
   the fix of a red CI after it, and a release over phases taken over
   that way. Nothing of 0.58.0 has run in a project. `wcc folders` and
   `wcc plan overlap` ran in the tests and, reading only, on the fourth
   project; the listing of containers and images was tried only with
   docker replaced, and that Compose labels the images it builds with
   its project is assumed. Open from phase 62: six of its seven plans
   needed a repair after the review, and whether that came from plans
   near the size limit has not been looked at.
2. **Windows.** The starter and the hooks need Git Bash and a Python on
   the PATH. The starter ran there on 2026-12-17; `wcc progress --wait`
   crashed, because `os.kill(pid, 0)` sends Ctrl+C on Windows instead of
   asking whether the process lives. Asking, stopping and detaching have
   a way of their own there since 0.40.2, tested only with the system
   calls replaced. The hooks were not looked at there.
3. **The transcript format the context hook reads is not documented** and
   may change; the hook then says nothing.
4. **The thresholds of the context reminder (200k, 300k)** rest on one
   project.
5. **Session tools.** Clarification sessions and the handover use
   `mcp__ccd_session__start_session` (Claude Code Desktop). Whether the
   session starts at once or shows a card first is untested; the skill
   covers both, and the terminal gets the text to paste.
6. **A manual check that does not fit** keeps its line under "Open manual
   checks" until the fix is built; whether Check then asks it again
   reliably has not been tried.
7. **Two ideas not built:** a script that lists tests without coverage of
   their own, and mutation testing as a one-off quality check.
