# Adopt: take over a repository that exists

The folder holds code and no `.project/`. Nothing is rebuilt: the planning
documents are written for what is there, so that the next wish can be
planned and built like in any wcc project. What exists becomes milestone
0, finished; the first thing built with wcc is milestone 1.

The repository is the only source: its README and other documentation, its
manifest, its code, its tests, its workflows and its git history. Other
folders on the machine are not read.

## 1. Read

Run `wcc init`; it appends the rules to a CLAUDE.md the project has and
keeps everything else. Then read, without asking:

- what the project is for and who uses it: README, documentation, the
  description in the manifest
- the stack with its versions: manifest, lock file, tool configuration,
  the workflows
- the components and what they offer each other and the outside: the
  folders of the code, its public interfaces (commands, routes, events,
  file formats, configuration)
- what it promises: every capability a user or another program can rely
  on, found in the code and the documentation
- how each promise is tested: the test that proves it, by file and name
- how it is built, tested and published: scripts, workflows, tags

In a large repository, give the reading to agents by component and have
each return these points in short lines; read their results, not the code
again.

## 2. Write

Write the documents from the templates in `../assets/`, in the form the
other modes give them, for the state the code is in:

- **IDEA.md**: every section of the template. What the repository says is
  taken from it; what it does not say (a goal, a non-goal, the target
  vision) is written as your best reading and marked `(assumption)`.
- **SPEC.md**: the stack as it is, "Repository" and "Release" as the
  workflows and tags show them, accounts and secrets by the names the
  code reads, the documentation the repository has.
- **ARCHITECTURE.md**: the components and what others build on, as built.
- **REQUIREMENTS.md**: one line per promise under `## Milestone 0`, by the
  rules for requirements in `design.md` (one checkable capability, an ID,
  a test level). After the level, each line names its proof: `; test:
  <file>: <test name>` or `; no test`. The level is the cheapest one that
  would prove the promise, also where no test exists. "Coverage" stays
  empty: milestone 0 has no phases.
- **ROADMAP.md**: `## Milestone 0: <what exists, in a few words>` with the
  one line `Done: adopted from the existing code` below it, and "Later".
  The line holds no number: `wcc next-id` reads phase numbers from it.
- **DECISIONS.md**: one entry `Adopted at <short commit>` with `Type:
  approval` once the user has agreed (step 3), and one entry with `Type:
  assumption` per assumption in IDEA.md.
- **STATUS.md**: `- Milestone: 0 (adopted)`, `- Base branch: -`.

Run the `spec-reviewer` on the requirements and `wcc check`, and correct
what they find.

## 3. Show and ask

Show the user what you understood, in their terms and short enough to read
in two minutes: what the project is for, its parts in a line each, the
requirements grouped by category with their proof, and the assumptions.
Then ask, one question each:

1. whether the requirements fit: what is missing, wrong, or no promise at
   all. Work the answer in.
2. about the tests, only if requirements have no test: name them, and ask
   whether the tests are to be added now. If yes, they become the first
   phase of milestone 1 (below).
3. whether the project is installed anywhere with data that has to
   survive a change. Write the answer under "Build and test commands"
   in the project CLAUDE.md, `- Installations: none` or `- Installations:
   yes`: with `none`, nothing is built that converts an earlier state
   until the first release under wcc.
4. whether they want to answer further questions, about what the
   repository could not say: each assumption of IDEA.md becomes a question
   as Problem asks them. If not, the assumptions stand as recorded.

## 4. Set up

Run the setup (`prepare.md`). It only checks and adds: the branches, tags
and history stay as they are, and so does a workflow that exists, except
for what the setup needs from it, which is shown to the user before it is
changed. "Checkout setup" and "Build and test commands" of the project
CLAUDE.md are written from the commands the repository already uses, and
the worktrees are proven.

Then `wcc set-status DONE --force`: nothing was built along the status
values in between. Commit the planning documents and the project
CLAUDE.md on the branch that is checked out, staged by name.

## 5. What comes next

Report in at most five lines: what was written, how many requirements
with and without a test, what the setup found. The next wish of the user
is the next milestone, by `change.md`; milestone 0 has no branch of its
own, so `wcc/milestone-1` starts from the default branch.

Tests to add: move the requirements without a test from `## Milestone 0`
to `## Milestone 1`, without the `; no test`, and make them one phase
"Tests for the existing behaviour" (more than one for more than about
fifteen requirements, by component), with the success criteria that each
has its test and that the tests are green. In that phase a test that
fails shows that the code does not do what the requirement says: which of
the two is wrong is the user's, so it becomes an open decision and
nothing is changed to make the test pass.
