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
- The plugin does not set a conversation language: Claude talks to
  everyone in the language they write in or have configured, and a rule
  in a project would force one on everyone who clones it. A skill called
  without text carries no language, so every skill says to use the
  configured language first and offers quoted answer options in the
  user's language. Results of agents and messages from other sessions
  arrive in English; the skills that start them say that this does not
  change the user's language.
- A term of a framework, a language or a tool is not translated: it
  keeps the name the documentation uses and is explained in the user's
  language around it.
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
  "Checkout setup", "Checkout cleanup", `Quiet limit:`, `Plan limit:`, `Folder limit:`, "Folders", `Structure:`, `Installations:`, `Delivery build:`, `CI run:`, `ci-local`, `(not in the plan)`, `hosted only:`, `Checks:`, `Project rules:`, `Left over:`, `Accepted:`,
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
docs/                             read when needed, not loaded by themselves:
  design-history.md               the incidents behind the rules of this file, the open points
  customising.md                  which files and sections hold which rule
  tool.md                         what each command of the tool does
```

A plugin cannot ship a CLAUDE.md that is always loaded, so Problem copies
`skills/project/assets/project-CLAUDE.md` into the project. A change to
that template reaches existing projects through the upgrade, which
`/wcc:project` runs by itself when the project's `wcc version:` is older.

## The tool

`wcc` reads and rewrites the planning documents where that is mechanical;
skills and agents call it instead of reading, counting or editing. Every
command reads the files when it runs, so it sees what another session
changed meanwhile. `wcc --help` lists the commands; `docs/tool.md` says
what each does and is kept up to date with them.

- The documents: `status`, `init`, `set-status`, `next-id`, `list`,
  `show`, `tidy`, `check`, `tests`, `backlog drop`
- A phase: `phase-start`, `phase-stop`, `phase-show`, `phase-done`,
  `phase-merge`, `phase-drop`, `insert-phase`, `progress`
- Its plans: `plan show`, `plan tick`, `plan overlap`, `run`,
  `worktree add|remove|list|proven`, `checkout-setup`, `folders`
- Several projects: `workspace`, `workspace init`, `workspace tidy`
- The hooks: `hook <name>`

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

Keep these when editing. Each answers a problem that came up when Claude
Code worked on a project without such a rule. Here a principle stands as
its rule with a sentence of reason. The incident behind it, what was
considered and what was left out are in `docs/design-history.md`, under
the same heading and the same bold title. Read the entry there before a
rule is changed or dropped: most of what looks like a simpler way was
tried or ruled out. A new incident is written there, and only its rule
and reason here.

### One conversation in modes

- **A loop, not a sequence.** Propose, the user decides, research,
  solve, show, record; the modes are hints and not gates, with free
  jumps, and are named whenever they change. Skills run in a fixed order
  left no room for an objection at the approval.
- **Look it up before asking, and never ask for permission to work.** A
  question the code or the documentation can answer wastes the user's
  turn; a turn ends on a decision.
- **Design shows a draft before the documents are finished.** The user
  objects while changing is cheap; feasibility check and review run in
  Elaboration, on what was agreed.
- **Every round is recorded before the turn ends.** The files are what a
  compaction or a new session keeps.
- **A long conversation hands over.** The hook names 200k and 300k
  tokens; at the upper one the conversation says so in its first
  paragraph, writes HANDOVER.md, and starts and detaches a fresh
  session. While a milestone is built nothing stops while the user is
  silent; from their next message on every answer starts with the offer
  of a fresh session, as a card, never started by itself. The new
  session deletes HANDOVER.md, by which the old one knows it is
  relieved.
- **No plan mode.** It allows writing only a plan file outside the
  project, and every round is recorded in `.project/`.
- **No fixed project types.** The questions come from the conversation,
  the rules from research.

### One process per phase

- **Build starts every phase with `claude -p`**, detached, and is woken
  once, when it ends; without the `claude` command or its login it
  builds in its own session. A child session of the desktop app wakes
  its parent at every turn end.
- **The user sees a phase work, without the model.** `wcc phase-start`
  sends the event stream to `phases/run-<id>.jsonl` and `wcc progress`
  shows it, with `--wait` under the conversation and with `--follow` in
  a terminal. Passing each step on through the coordinating session
  sends its whole context at every wake. The tool starts the process,
  not a shell line in the skill.
- **A phase's process is stopped once its result stands.** The phase
  skill forbids wake-ups, and `wcc progress --wait` stops a process that
  has said `PHASE <id>:` and nothing for a minute; a process that
  lingered replaced its result with an empty one.
- **A `result` row is not the end of a process.** `claude -p` writes one
  for every answer; the pid decides, and a result counts only without a
  pid file.
- **Background work of a phase has no time limit.** `wcc phase-start`
  sets `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`, because `claude -p`
  otherwise stops background work ten minutes after its last turn; the
  quiet limit is for a real hang.
- **Every plan is built in a worktree the tool makes, in
  `.claude/worktrees/<plan ID>`**, also a plan that runs alone. `wcc
  worktree add` copies `.env` and runs "Checkout setup", a clean
  install; the setup tries it once with the user and notes the proof in
  the git configuration of the checkout. A tool that finds the copies
  gets an exclude, and only if that fails another folder (`git config
  wcc.worktrees`). No agent deletes with elevated rights; `wcc status`
  names what is left. Worktrees elsewhere filled the user's folders, and
  every agent made its own runnable in its own way.
- **A worktree that goes takes along what it made outside its folder.**
  "Checkout cleanup" runs before a worktree is removed, also in `wcc
  phase-drop`; a command that fails is named and the worktree goes all
  the same.
- **A phase says what it ran, on which commit.** The result has a line
  `Checks:` with each check, its commit and whether that is the head,
  the last commit that changed anything outside `.project/`; Build
  reports no phase as green whose line says otherwise.
- **What users get is built at every close.** The setup names
  `Delivery build:`, and the close and the CI run it beside the suite
  and the linter: checks that run with the development packages do not
  show that the image no longer builds.
- **The delivery build has a name of its own in the result.** `delivery`,
  because a project may call another command "build".
- **A run on files not committed stands for no commit.** `wcc run` notes
  the commit a run begins on and says, for a run of the phase itself,
  that files were not committed; a plan runs its checks before it
  commits and gets no such line.
- **A phase waits for its CI.** Up to thirty minutes; it fixes a red run
  itself and restarts once what failed outside the project, or a red run
  is found by a phase that knows nothing of the change. Only a rule in
  the project CLAUDE.md keeps the push of a phase back.
- **A phase runs what the CI runs before it pushes.** The setup makes
  one command (`CI run:`) that the workflow calls; the close runs it in
  a fresh worktree once the verifier's blockers are fixed, and the push
  waits for it. A workflow with steps of its own fails only on the host.
- **A version only the host checks is offered to the local run.** The
  setup asks, with what it adds to each close; what stays with the host
  stands behind `hosted only:`. Such a version turns red after the phase
  is merged and pushed.
- **What the hosted run does beyond the local one is read from the
  workflow**, at every close, and stands under `Checks:`: a matrix the
  local run does not have was forgotten by phases that wrote it from
  memory.
- **What costs most at a close waits for the verifier.** Only the unit
  suite and the linter run beside it; its blockers are mostly sentences
  of the documentation, and each fix makes every check run again.
- **A run belongs to the worktree of its plan.** `wcc run` says when it
  was started outside of it: such a run is green for another checkout.
- **`Left over:` is what the tool finds.** The line comes from `wcc
  worktree list`, which names the Compose containers and images of the
  plans' worktrees and removes neither; a phase lists what it remembers.
- **Quiet means no line, no output and no processor time.** A phase
  writes its long runs to `phases/<id>/logs/`; the tool watches the
  stream, that folder and the processor time below the phase, and a
  project may name its `Quiet limit:`. A long test run with its output
  in a file is no hang.
- **The coordinating session runs nothing beside a phase and passes
  larger wishes on.** A wish that needs more than an answer gets a
  detached session of its own: a run beside a phase shares its database,
  and a discussion fills the coordinator's context.
- **A long fast run is said once, never asked.** Above five minutes
  Build offers a tooling phase and goes on in the same turn; it says it
  again when the run has grown by half.
- **What a phase says while it works is for the user, what it returns is
  for the session.** The last message is the fixed result alone, in
  English; the lines in between are in the language Build passes with
  `--language`, because a configured language may not exist.
- **The coordinating session reads only `wcc status` and the fixed
  result of the phase.** Everything else is sent again at every wake.
- **An answer reaches the phase that waits for it.** The session that
  takes the answer to an open decision of a running phase sends it and
  writes nothing, because the phase's branch is checked out in the one
  folder.
- **What a phase's run was refused, the session does on the user's
  word.** The coordinating session has that word in its conversation,
  does the one action on the phase's branch and resumes the phase; a
  resumed run meets the same permission check.
- **A phase asks nobody.** The planner's assumptions go to CONTEXT.md
  and DECISIONS.md unseen; only a choice with high consequences becomes
  an open decision that blocks its plans.

### Scripts for what is mechanical

- **The model does not count, search by hand or cut files.** It costs
  tokens in every session and went wrong; `bin/wcc` does it, with tests.
- **The order of the phases is the roadmap's.** Build moves the entries
  before it starts a phase out of order, and `wcc status` prints only
  the roadmap's next phase where there is a roadmap.
- **The close's status lines come from the tool.** `wcc phase-done
  --did` sets "Last done" and "Next" from the roadmap as it reads then.
- **`wcc check` was written against small projects.** The parsers take
  what real projects write: a note after a test level, code and quoted
  text that are no placeholders, a note in brackets after a test name.
- **Python is a prerequisite.** `bin/wcc` is an `sh` starter that looks
  for `python3`, `python` or `py -3`; the tests use `unittest`, so
  nothing needs a package.
- **A hook costs nothing outside a wcc project.** The starter leaves
  before Python starts when the folder has no `.project/STATUS.md`, and
  inside a project it looks at the context once a minute.
- **A workspace gets the reminder too.** `WORKSPACE.md` lets the hook
  through; its texts name the project the work concerns, and HANDOVER.md
  lies in the workspace folder.
- **Re-reading after a compaction comes from SessionStart with the
  matcher `compact`.** PostCompact has no way to add context.
- **The context size is read from the transcript**, the input tokens of
  the last assistant entry. The format is not documented; the hook stays
  silent on anything it does not understand.

### Asking and deciding

- **The interview asks only what the user can answer**, with two to four
  options, a recommendation, "I don't know" and "I need more details".
- **Ask while the user is there; decide and record when not.** Inside a
  phase a question would stop it for hours, so it decides, records in
  DECISIONS.md with the cost of a later change, and blocks only where it
  must.
- **Each phase starts with "Discuss"**, since 0.40.0 "Prepare", whose
  list nobody is shown. What holds of it: research comes before the
  assumptions, and what the research changes comes from the planner, not
  from a summary of the main session.
- **Assumptions are decisions, facts come from a reference.** SPEC.md
  names under "References" what the project must match and where its
  copy lies; a detail of an outside system comes from there or from
  research, never from memory.
- **Lists for the user speak the user's terms.** What the user confirms
  says in plain words what happens and what they will notice; technical
  choices are recorded and shown only when asked for.
- **A line says what it means, and a message asks what a person can
  hold.** A code is a handle for the answer, and what nobody would
  decide otherwise is done and reported.
- **Lists hold only what is open.** What a phase builds on is one line
  of IDs, or the real assumptions are lost among what is settled.
- **Questions work without menus.** Where the AskUserQuestion tool is
  missing or its menus do not show, the skills ask in text with numbered
  options.
- **Completeness is checked, not felt.** Mandatory sections plus the
  `idea-gap-checker`, which sketches an architecture from IDEA.md alone
  and lists what it had to guess.
- **Assumptions are presented as a list to confirm.** Confirming a list
  is faster than answering questions.
- **Long discussions run in clarification sessions.** The signal for
  "done" is the result file in `decisions/`, because a session the user
  talks to does not report back reliably.
- **Consequential decisions are never taken alone.** Data schema,
  formats, public interfaces and authentication are settled in the spec,
  looked for again at the start of each phase, and a reason to stop
  inside one.
- **Open decisions wait in STATUS.md**, one question each with context,
  options and a recommendation, because most are answered later without
  their context. Build asks all of them before its first phase, while
  the user is there.

### Planning

- **Requirements are atomic.** One line, one checkable capability, an ID
  that never changes, a test level; a requirement that bundles promises
  pulls the same detail into tests, reviews and backlog.
- **Phases have success criteria**: two to five results a user can
  observe, which guide the planning, the verifier and the manual checks.
- **Research comes before choosing and planning.** The model's memory of
  libraries is often a version behind. Candidates go to the `researcher`
  by name only, and it reads the newest stable version from the release
  page. The planner groups the research by sources, each group gets a
  researcher of its own, two at a time, joined by a shell command. A
  group that has to be tried is marked `(experiment)` and goes to the
  `feasibility-checker`; an observation that contradicts an experiment
  sets it to `superseded` in the phase that makes it.
- **A spec that waits for approval can be derived again**, on the user's
  word and after one question: what the run wrote and the stack
  decisions in `decisions/` go, IDEA.md and the interview's entries
  stay.
- **The riskiest assumptions are tried out before anything is built.**
  The `feasibility-checker` writes only in `research/experiments/`,
  installs nothing and gets no elevated rights; what remains is the
  result and the commands to repeat it.
- **A change that adds a component is checked like the spec**: the
  `feasibility-checker` on what was added, the `spec-reviewer` on the
  new and changed requirements.
- **Target vision apart from the first milestone.** The architecture is
  designed for the target vision, code is written only for the current
  phase.
- **User interfaces are specified up front** in UI-SPEC.md, or agents
  building views in parallel each invent their own look.
- **Documentation is asked for in the interview and written per phase**
  by the `doc-writer`, which reads the code and runs every example; its
  requirements are in category `DOC` and hold at every close.
- **Missing credentials and rights are reasons to stop, not bugs.** The
  spec names them and the setup checks them while the user is there; no
  agent obtains elevated rights, creates a credential or works around a
  missing key. A credential from the login of a tool is used through
  that tool. The spec also names the access agents need against a
  running instance; the setup hands the user an entry for their own
  settings, with the command that starts and stops the instance, because
  a repository cannot grant itself access. What the doc-writer was
  refused the main session runs once, on the user's word.
- **Tools a phase uses first are checked at its start.** The planner
  lists each tool, extension or plugin the package manager does not
  install, and its check runs before the plans do.
- **Where the code lives is asked in the interview.** SPEC.md names
  host, licence and CI under "Repository"; the setup creates the remote,
  private, on the user's yes, and the CI; every phase pushes its
  milestone branch. Making a repository public stays the user's step,
  and `main` gets only what Release merges. A requirement promises what
  a phase builds for the release, never the release itself. Release
  writes its notes from the milestone's requirements into the annotated
  tag and leaves one roadmap line per milestone.
- **The project folder is the only source.** Nothing is taken from a
  sibling folder; the spec names the module or package name, and what is
  missing is asked.
- **A repository that exists is taken over, not rebuilt.** The documents
  are written for what is there, as milestone 0 with the one line
  `Done:` and the status `DONE`. Each requirement names its test or `no
  test`; missing tests are the user's choice and become the first phase
  of milestone 1, and one that then fails is an open decision. What the
  code cannot say is recorded as an assumption.
- **The project name may come later.** A working title is allowed; the
  folder is renamed before the setup.

### Tests

- **Test what the requirements promise, once, at the cheapest level that
  proves it.** Every requirement has a test level, confirmed by the user
  with its cost; "at least one test" let the tests outgrow the product
  two to one.
- **Tests are planned before they are written.** The test map has one
  row per promise. A promise is tested where it arises; behaviour many
  resources share is tested with all its cases where it is implemented
  and with one case per resource; glue code and configuration get no
  test; edge cases only where the requirement names them, they happen in
  normal operation, or they would destroy data or leak a secret. The map
  is checked before the tests are written and every name searched
  afterwards.
- **Tests come first, from a separate agent.** The `test-writer` does
  not see the implementation; tests by the agent that implements check
  what it built, not what was asked.
- **A writer's share is limited like a plan.** Rows that come to more
  than about 800 lines of tests are split by test file; the part that
  owns a shared helper runs first, the others together.
- **Only what a change can break runs during development.** A plan runs
  its fast checks and its own end-to-end tests; the close runs the unit
  suite and the linter in full and the end-to-end tests of what the
  phase covers and changed; all of them run at the end of a milestone. A
  green test is not run again on unchanged code.
- **End-to-end tests share what is expensive**: one environment per run,
  one run of an expensive step for all checks that need it, the
  lifecycle as one sequence, booted machines shared, waiting subtests in
  parallel, time limits tested with a test clock.
- **Parallel tests take a shared limit in one step, and a run shows its
  progress.** Otherwise each holds one slot while waiting for another,
  and the hang shows only as time passing.
- **Every waiting step has its own deadline**, the framework's built-in
  waits included; without one a missing element costs the whole limit of
  the test.
- **A promise an existing test proves gets no second test.** The planner
  searches the tests before a row gets a new one; no test repeats values
  the code states or works out end to end what a fast test proves; and
  before the first release no requirement says that something earlier is
  gone.
- **A test that waits for a later plan stays red, and the tool names
  it.** `wcc tests <id> --open` lists the rows whose plan is not ticked;
  implementers and reviewers hold failures against it. Lists passed on in
  prompts were wrong, and a test nobody expects to be red gets bent.
- **An existing test whose expectation changes is the test-writer's.** It
  is a row of the map; `Adjusts:` is for tests that keep what they check.
- **Findings about the tests get no tests about the tests.** The proof
  is that existing tests stay green, plus a measurement.
- **Product code holds what the product uses, and "every" is measured by
  what the product collects.** No list, parameter or switch exists for a
  test alone; a place where a test replaces something is allowed when
  the product passes through it with the real thing. "Every one of a
  kind" is tested against what the product collects, so that the one
  that forgets is noticed.
- **Before the first release nothing converts an earlier state.** No
  migration while the roadmap has no line `Done:`; an adopted project
  notes `Installations: none` or `yes`, and Release sets `yes`. A plan
  that changes what creates stored data has "Checkout setup" build the
  test database anew, and the result says that an installation of the
  user has to be set up anew.

### Checks a project builds

The rules of 0.44.0 and the tool of 0.45.0, after a phase that built a
scanner for twelve hours and was deleted.

- **A check starts from what it protects.** A change that adds a check
  first shows what is protected against whom, what the check can and
  cannot show, what it costs and what is there already; a requirement
  says what holds, never the tool.
- **Whoever builds a check does not prove it alone.** A requirement that
  promises that something is found or refused is behaviour, not `none`:
  a test-writer plants the fault before the check exists.
- **Success criteria are not reworded.** A criterion the planner doubts
  is the user's question; the verifier and the reviewer hold the proof
  against the roadmap's wording.
- **Green means it ran.** Whoever reports a run names what it skipped,
  cut off or refused; a limit that costs coverage is a decision; the
  reviewer of a plan that builds a check reads the log of its run.
- **Research says what it tried.** Results mark what was `tried` and
  what is `proposed, not tried`; a proposal is the first, short task of
  the plan that uses it.
- **The builder does not judge the findings.** The reviewer checks the
  reason of each exception in the code, passes what can hide nothing and
  has the rest narrowed; only what cannot be narrowed becomes an open
  decision.
- **A long run is not repeated to see.** Each failed run of more than
  about ten minutes counts as a repair attempt, the cause is shown with
  the shortest command first, and a plan that builds such a run builds
  it so a part runs alone.
- **A phase that works in circles is noticed.** Long runs go through
  `wcc run`, which counts them; `wcc progress --wait` returns when one
  agent has worked ninety minutes (`Plan limit:`), the phase going on,
  and the session has only the one plan ended that turns in circles.
- **Stopping and removing a phase is the tool's.** `wcc phase-stop` ends
  what the agents started and the containers of the plans' worktrees and
  only names those of the main checkout; `wcc phase-drop` removes a
  phase that is not merged and prints what it did, so nothing is
  reported from memory.
- **Agents do not push**, not a throwaway branch to try something on the
  host either.

### Implementation

- **One milestone per run, started by the user.** The phases follow each
  other by themselves, each reading the files afresh, and manual checks
  wait for the end of the milestone: the user preferred that to starting
  every phase.
- **The main session stays small.** Everything in its context is sent
  again with each turn. The `planner` reads the documents and writes
  PLAN.md and TESTS.md; agents get the plan ID and the phase folder,
  read what `Reads:` names and return a short result in a fixed form;
  output goes to files; STATUS.md lines stay short and a finished phase
  is one roadmap line.
- **Plans are small**: one component, one to three tasks, no task over
  five files, about 400 lines. An agent sends its whole context with
  every turn, so a large plan costs more than two halves.
- **A foundation is switched beside the old one.** The new is built next
  to it, the callers and the fixtures go behind one place, one small plan
  switches, another removes the old. A plan that replaces what everything
  stands on in one step breaks what no size rule counts.
- **Waves are computed when planning**, from the dependencies and the
  files of each plan; a plan that depends on another starts only after
  that one is reviewed.
- **Four agents at the same time by default.** The user's choice, not
  measured; two were measured faster and cheaper than one after another.
- **Plans carry what agents share.** "Interfaces" in PLAN.md holds the
  signatures new in the phase, so test-writers and implementers agree
  before any code exists.
- **Implementation runs in its own agent**, the `implementer`, with only
  the tools it needs and its fixed rules, so the prompt holds only the
  plan ID.
- **The implementer reports after its commit, not with it.** An agent
  writes its result only after its last command has returned; the
  doc-writer does not commit; a phase asks an agent once for a result
  that came back empty.
- **Agents wait for their own commands inside their turn.** A command
  still running when an agent returns wakes the main session again and
  again.
- **No debug access in the product, no way around a protection.** The
  reviewer searches every diff for it.
- **Repairing and adding is allowed, changing and replacing stops the
  plan.** When in doubt, it stops. What a plan's own change leaves
  without any caller may go from an internal interface; a public one
  keeps it.
- **A plan stays in its files.** The implementer stops where another
  plan names the file and marks a file no plan names, and `wcc plan
  overlap` lists what two plans changed before a merge: git joins both
  without a conflict, and nobody has read the result.
- **Three repair attempts, then block late.** Dependent plans are
  skipped, the rest is finished, then `BLOCKED` follows.
- **A failure from outside the plan goes to a fresh implementer.** The
  implementer stops once its own part passes the fast checks; a new one
  fixes the cause from a small context, and one review covers both. It
  gets one failure; the next cause goes to the next one.
- **Only the main session writes the shared documents**; subagents
  report. The exceptions are PLAN.md and TESTS.md of the phase (the
  `planner`) and its RESEARCH.md (the `researcher`). Another session may
  change the documents while a phase runs, so the close reads STATUS.md
  and ROADMAP.md again and cuts only up to the next entry.
- **A phase corrects a fact in the project CLAUDE.md, never a rule.**
  Only what its own change made wrong (a name, a path, a time limit in
  the code), only its main session, and named under `Project rules:`, so
  that the user sees it. Left to the user, such a line misled the next
  phase.
- **Git rules for parallel agents**: stage by name, no stash, no reset,
  one branch per plan; worktrees are removed after their merge without
  force. A worktree git calls modified with an empty diff has a stale
  index entry, which `git add` of the named files clears.
- **One branch per phase**, so the base branch holds only finished
  phases; one branch and one tag per milestone. Whoever changes planning
  documents between phases commits them, and a phase commits what was
  left in `.project/` before it branches.
- **A phase is one commit of the history.** `wcc phase-merge` takes it
  over with a squash and says whether the content is what the checks ran
  on; inside the phase the plans keep their commits, which building,
  reviewing and resuming need.
- **No falling back to a similar package name**: a near miss may be
  malicious.

### Reviews and backlog

- **Reviews have a stopping rule**: blockers are fixed, one round per
  plan, the architecture is not up for debate.
- **The reviewer removes what cannot be needed**: a guard for a state
  never reached, a check made elsewhere, an option nothing sets, a
  generalisation with one use. Only with evidence from the repository;
  it is the counterweight to agents that harden everything.
- **A reviewer's bug follows the path through the code.** A bug that
  depends on another component names where the code shows that
  behaviour.
- **The backlog is a parking lot.** An item needs a severity and a
  stated consequence; at most two per review and verifier, usually none.
  Nothing in it is scheduled by itself: the user takes items in, which
  makes them a backlog phase. Scheduled by themselves, reviewers filled
  their quota.
- **The phase is checked as a whole.** The `verifier` works backwards
  from the success criteria and requirements, checks every row of the
  test map, the documentation and ARCHITECTURE.md against the code, and
  believes no report.
- **ARCHITECTURE.md holds what other components build on**; how a
  component works inside goes into code comments.

### Manual checks and feedback

- **Manual checks have a guide** in `CHECKS.md`, written at the close
  while the code is fresh.
- **`/wcc:report` walks the user through them**, today Check, one at a
  time: Claude prepares what it can, says what should happen, and saves
  each answer at once.
- **Findings are sorted with the user**: bugs become a feedback phase
  with a failing test first, minor findings are parked, and a wish is
  worked into the documents and then built like a bug. While a phase is
  running they wait in FEEDBACK.md.
- **Report is for what is built, change for what is new.** Users think
  in "I noticed" and "I want something new", not in recording and
  changing documents.

### State

- **State lives in files, not in the context**, so phases can be
  interrupted and resumed: check marks in the plan, phases as roadmap
  lines.
- **DECISIONS.md holds only what is valid.** Agents find entries by
  searching, so an entry that revokes or changes one names it under
  `Replaces:`, and the old one is deleted.
- **What the code says is not kept twice.** A choice of one phase at a
  low cost of change is written only into the phase's `CONTEXT.md`;
  `wcc tidy` removes such decisions, the notes of upgrades and the
  confirmed experiments nothing names, and keeps refuted ones and every
  entry that names the user. `wcc status` prints `Tidy:` and `Large:`,
  and the conversation offers the clean-up once. Agents get entries from
  `wcc list`, `wcc show` and `wcc plan show --reads` instead of reading
  whole documents; the verifier, which has no shell, reads `PHASE.md`.
  The upgrade writes a decision only for an answer of the user.
- **An entry inside the format block is an entry.** The tool reads it,
  `wcc check` warns and `wcc tidy --yes` moves it below the block; the
  format names the heading in a sentence, so that no new entry lands
  above a sample heading.
- **What is finished is deleted, not filed.** The git history keeps it,
  and no skill read the files it was moved to.
- **Phase folders are never in git.** They are working files of a run.
  Agents get the folder's absolute path in the main checkout, committed
  files do not point into it, and an interrupted phase resumes only in
  the checkout that began it.
- **A finished milestone leaves no phase folders behind.** Release
  deletes them, tidies branches, worktrees and stray files, merges the
  milestone into `main`, and publishes when "Release" in SPEC.md says
  how; it asks once first.
- **Formatters keep off the planning documents.** The setup excludes
  `.project/` and the project CLAUDE.md from linter and formatter.
- **The milestone tag follows the milestone.** The close and Release
  move `wcc-milestone-<n>`, which is local, to the head of the milestone
  branch.
- **The release is noted before the merge**, in the clean-up commit, so
  that `main` and the tag say that they are released.
- **`DONE` waits for the manual checks.** The tool refuses it while
  "Open manual checks" has a line.
- **The upgrade edits the project CLAUDE.md in the open**, with the edit
  tool. A `wcc` command that writes the lines would get past a
  permission check that is the user's.
- **A project rule older than a default is asked about once**, by a
  migration entry that detects it; the upgrade otherwise keeps every
  rule of a project.
- **Several repositories are worked on from the folder above them.** A
  workspace holds no repository and no planning; every wish goes into
  the documents of the project it concerns. A phase never writes into
  another repository: it blocks the one plan, finishes the rest and
  names the need under `Needs:`. Build puts a need phase (`N<n>`) before
  the neighbour's next phase, and that phase decides: what only adds is
  built, what changes or replaces becomes an open decision there. The
  version a project requires of another stands in its manifest alone,
  and what is built on something unreleased is a sentence in Release's
  question.
- **A line in flight says when the waiting is over.** The tool reads the
  other project's roadmap for every line, and `wcc status` prints the
  lines that name the project; `wcc workspace tidy`, called by Build
  after a phase and by Release, shortens and drops them.
- **A phase that waits for another project is not started.** The tool
  says `Next phase waits:`, and Build asks whether to build the other
  phases first.
- **A new project can begin in the workspace.** The session asks for the
  folder's name before it makes it, and begins with Problem.
- **A draft names what it uses of another project without a promise.**
  What works today through something the other project promises to
  nobody is a wish for that project.
- **Folders are counted, because nobody sees them fill.** Design agrees
  a `Folder limit:`, the planner places files by it, and a phase looks at
  each plan with `wcc folders <plan>` before its review, where dividing
  is cheap. What is left is no backlog item, because the backlog takes no
  cleanups: `wcc status` counts it under `Structure:`, and the
  conversation offers a tooling phase.
- **A scratch folder goes when its content is in a document.** The
  feasibility-checker returns data in its result, the folder is searched
  before it is deleted, and a handover names no scratch file as the
  place of anything.
- **STATUS.md says where the project stands.** No instructions for the
  user's installation; `wcc check` warns above ten lines of "Current
  state".
- **The development environment gets phases of its own.** A tooling
  phase (`T<n>`) is built like a feedback phase and proven by the same
  tests staying green plus a measurement before and after.
- **What checks only the default branch waits for the first release.**
  `main` holds no code before it; Release switches such a check on and
  reads its first run.
- **`/wcc:upgrade` brings projects along.** It knows no project, only
  the migration catalogue and the current templates, changes the form of
  the files, never their decisions, and asks once.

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

`docs/customising.md` names for every wish (a rule, a limit, a text, a
name) the files and sections that hold it. Look there before searching:
a rule that appears in several places is changed in all of them, and the
project CLAUDE.md and the agents must agree. Whoever adds such a place
adds its row.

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
  growing list of special rules makes them do more, not better. The rule
  and a sentence of reason belong in this file, the incident and what was
  left out in `docs/design-history.md`.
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
- **`.env` is protected by a deny rule**, not a hook: `Read(//**/.env)`,
  one pattern for the file wherever it lies, because the tool copies
  `.env` into every worktree. Other commands can still read the file, so
  the setup's trial run tries the read once.
- **No options.** What decides the result was always fixed (see "Fixed
  behaviour").
- **Models by role** (the user's choice, not measured): the conversation
  runs on the model the user picked, and a phase on that model but never
  above Opus. Planner, test-writers, reviewer and verifier inherit it:
  the plan and the tests decide everything after them, and whoever
  checks must be at least as strong as whoever builds. `implementer`,
  `doc-writer`, `researcher` and `spec-reviewer` run with `model:
  sonnet`; a plan Sonnet cannot finish, or a failure from outside the
  plan, goes to an implementer started with Opus before it blocks.
  `idea-gap-checker` and `feasibility-checker` run with `model: opus`.
- **The rebuild was developed on the branch `loop`** and merged into
  `main` on 2026-12-10, after the user had run three projects with it.
- **Postponed**: a short path for single fixes after `DONE`.

What has run in a project and what is untried stands under "Open points"
in `docs/design-history.md`.
