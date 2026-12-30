# Setup: check the machine and set up the project

A phase must not fail halfway because a tool is missing. The setup
finds that out while the user is present. It is repeatable: whatever
already exists is only checked, so it also serves a fresh checkout or a newly
installed machine.

## Preconditions

SPEC.md exists and the status is `READY` or later; before that there is
nothing to set up. The setup does not change the status. For a repository
that is being taken over (`adopt.md`) it runs before the status is set.

The project folder and SPEC.md are the only sources. Other folders on the
machine, such as an older copy or a sibling project, hold decisions nobody
approved for this project; do not search or read them.

## Step 1: check the system

Read the stack from SPEC.md and check that every tool it needs is installed
and new enough: git, runtime, package manager, and the browser test tool if
the stack names one. Check by running the tool, not by guessing.

Read "Machine prerequisites" in SPEC.md and check each entry the
same way. If it names elevated rights, check whether this session has them
(on Windows for example `net session`, elsewhere `id -u`).

If something is missing, list it with the install command for the user's
operating system and stop. Do not install system software yourself: that
changes the user's machine and is their decision. The same holds for
elevated rights: do not try to obtain them. Tell the user that the
phases need Claude Code started as administrator, what for, and that
every agent of the run then has those rights; then stop.

Check two things wcc itself needs, and name what is missing without
stopping for it:

- `wcc version` prints a version: Python 3.9 or newer is on the PATH.
  Without it no `wcc` command works; stop and give the install hint.
- `claude auth status` reports a login: Build then runs every phase in a
  process of its own. Without the `claude` command or its login, Build
  builds the phases in this session one after another, which works and
  makes the session grow. Say which of the two holds, and that
  `claude` and then `/login` in a terminal brings the first.

## Step 2: repository

If the folder is not a git repository, first check the project name. The
repository, package names and the scaffold make a later rename expensive, so
this is the last cheap moment. Ask the user, with the rename as
recommendation, if either holds:

- the heading of IDEA.md ends in `(working title)`
- the folder name is not the slug of the project name in IDEA.md

The options are "Rename the folder first" and "Keep it as it is". For a
rename: if there is no name yet, agree on one, update the headings of the
planning documents in `.project/`, and tell the user to close this session,
rename the folder and type `/wcc:project` in a new session there, which
runs the setup again;
then stop. If the user keeps it, record that in DECISIONS.md and continue.
Do not ask again when the folder is already a git repository.

If SPEC.md does not name the module or package name, ask the user now and
add it under "Stack".

Then run `git init`, add a `.gitignore`
fitting the stack and commit the existing files. Phases need commits and
worktrees, so this is not optional. `.env`, `.project/phases/` and
`.claude/worktrees/` must be in `.gitignore`: the phase folders are
working files of one checkout, and every plan is built in a worktree
below `.claude/worktrees/`. Where the project builds container images,
`.dockerignore` gets `.claude/worktrees/` too.

A milestone is built on a branch of its own, so `main` gets only finished
milestones. If the status is `READY` and
STATUS.md names no base branch (`Base branch: -`), create
`wcc/milestone-<n>` for the current milestone from `main` (or the default
branch), check it out, and write it as `Base branch` into STATUS.md. Later
commits of the setup go to that branch.

If "Repository" in SPEC.md names a host, check the login of its tool with a
read-only call. If the remote does not exist yet, show the user what will be
created (name, host, private) and create it on their yes, private, through
the tool (for GitHub `gh repo create <owner>/<name> --private --source .
--remote origin`), or add `origin` if the user created it. Making it public
is the user's step. If the licence is named, add its standard text as
`LICENSE`.

## Step 3: accounts and secrets

Read "Accounts and secrets" in SPEC.md. For an environment variable:

- make sure `.env.example` lists the variable name, without a value; create
  `.env.example` only if there is at least one variable
- check that the variable is set, in `.env` or in the environment. Check only
  that it exists and is not empty. Never print, log or copy its value.

For the login of a tool, check it with a read-only call through the tool
itself, in the context SPEC.md names; never read the tool's credential
file. The tools under "Release" in SPEC.md count too, but only as a
report: they are needed by Release, not by the phases.

Where it can be done without side effects, check that a credential works,
for example with a read-only call. An optional entry that is missing is
reported, not a reason to stop.

If something is missing, tell the user exactly what to create and where to
put it, and stop. The user enters secrets themselves; do not ask for them in
the chat.

Add `Read(//**/.env)` and `Read(//**/.env.local)` to `permissions.deny`
in the project's `.claude/settings.json`, so no agent reads the secrets by
accident during a run. The pattern covers the file wherever it lies: the
`wcc` tool copies `.env` into the worktree of every plan, and a rule for
the project root alone would leave those copies readable. A project with
further secret files (`.env.test.local`, a key file) gets a rule of the
same form for each: the tool copies exactly the files in the project
root that these rules name. `.env.example`
stays readable.

For the access agents need against a running instance through a tool's
login, add an allow rule for exactly that tool and context to
`permissions.allow` there (for example `Bash(hcloud --context <name> *)`).
Without it the permission check of an unattended run may refuse writes
against what looks like an unknown service. Never allow the tool as a whole.
In auto mode the classifier can still refuse such writes, and it reads
trusted infrastructure only from the user's own settings, never from the
project. So give the user a ready entry for `autoMode.environment` in
`~/.claude/settings.json`, one sentence naming the context, the service
and that it is a local development instance (for example "The hcloud
context `<name>` points at a local development cloud on this machine;
creating and deleting resources there is routine test work."), and one
more for the command that starts and stops that instance, if the project
has one, with its path and its subcommands. The user
adds it; do not write that file. `claude auto-mode config` shows whether
it is in effect.

## Step 4: project

- No project scaffold yet: create it as SPEC.md and ARCHITECTURE.md describe
  it: package manifest, test framework, linter, build, and one trivial test
  that passes. Use the versions named in SPEC.md. Add no feature code; that
  belongs to the phases. Configure the linter and the formatter so that
  they leave `.project/` and the project CLAUDE.md alone: the `wcc` tool
  reads those files by their line structure, and a formatter that reflows
  them breaks it. Run `wcc check` after the first format run.
- Add `.project/research/experiments/` to `.gitignore`. It is the scratch folder of
  the feasibility check; Elaboration deletes it, and if an interrupted run
  left it behind, it must not be committed or built.
- Scaffold exists: install the dependencies.
- Every reference under "References" in SPEC.md is readable at the path
  named there; if the setup fetches its copy, fetch it and write the path
  there.

If a package cannot be installed or does not exist under the name in SPEC.md,
stop and tell the user. Never try a similar name: a near miss may be a
malicious package.

## Step 5: prove it

Run build, linter and tests. All three must succeed. Then:

- write the exact commands into the section "Build and test commands" of the
  project CLAUDE.md. If some tests need the real environment or a browser
  and take long (end-to-end tests), give them a command of their own, separate
  from the fast tests, logging each test as it starts and ends, with a time
  limit of about twice the expected run, and say so in the line; a phase uses it to
  choose which end-to-end tests run. Name in the line
  how to append a filter by test name to it (for example `-run <regexp>`).
  For the fast tests and the linter, also name how to run them on one
  package, module or directory (for example `go test ./internal/store/...`):
  a phase checks each plan that way and runs the full commands only at
  its close
- if the project hands out something that is built (an image, an archive,
  a package, a binary), write the command that builds it the way the
  release does, without what only development installs, as a line `-
  Delivery build: <command>` there. It builds and starts nothing. The
  tests and the linter run with the development packages; this command is
  what shows that what users get still builds. A phase runs it at its
  close. A project that hands out its source as it is has no such line
- if "Repository" in SPEC.md names a CI, make one command of the project
  (a script or a target of its build tool) that runs what the CI checks,
  in the CI's order and in one checkout: the fast tests, the linter, the
  delivery build and whatever else is checked there (an audit of the
  packages, the build of the documentation). Write it as a line `- CI
  run: <command>` there. The workflow calls this command, so the hosted
  run and a run on this machine cannot drift apart; a phase runs it in a
  fresh worktree before it pushes
- write the section "Checkout setup" into the project CLAUDE.md, before
  "Build and test commands": one code block with the commands that make a
  fresh checkout run, in order, each a clean install or build from what
  is committed and `.env` (install the packages, build the assets, create
  and migrate the test database). Nothing in it copies from another
  checkout, and nothing needs elevated rights. `wcc worktree add` runs
  the block in every plan's worktree, and a phase runs it in the main
  checkout after its merges. A project that needs no such command has no
  such section
- if a command of "Checkout setup" or a test run makes something outside
  the checkout's folder that is named after the checkout (a database, a
  volume, a cache folder elsewhere), write the section "Checkout cleanup"
  after it: one code block with the commands that take exactly that away,
  run in the worktree. Each succeeds when there is nothing to remove, and
  none touches what the main checkout or another worktree uses. Where
  a checkout starts containers of its own, the block ends them and
  removes their volumes and the images built for them (for Compose its
  `down` with both). `wcc worktree remove` runs the block before the
  worktree goes, and `wcc worktree list` names the containers and images
  of worktrees that are still there
- write a section "Prerequisites and setup" into the project README, so
  someone without this plugin can set up their machine too, with the
  same commands as what to run after pulling
- if "Repository" in SPEC.md names a CI, write its workflow so that it
  sets up the tool versions of SPEC.md and what the tests need (a
  database, a browser) and then calls the command of `CI run:`, on pushes to
  `main` and `wcc/milestone-*` and on pull requests. Where the project is
  checked with more than one version (of the language, a database), look
  whether this machine can run the others too, usually as a second image
  of the tools, and offer it to the user with what it adds to each close:
  a version only the host checks turns red after the phase is merged and
  pushed. On a yes the command of `CI run:` runs the tests once per
  version and the workflow's matrix calls it for one version each. What
  only the hosted run does, by the user's choice or because this machine
  cannot (another operating system), is a matrix around the command, and
  the line `CI run:` ends with `; hosted only: <what>`. A workflow the
  project already has is kept; it gets pushes to `wcc/milestone-*`
  as a trigger, because a phase waits for the run of its push, and its
  steps move into the command of `CI run:` where that changes nothing
  of what they check. What the host runs
  only on the default branch (code scanning, dependency checks) is left
  off for now: `main` holds no code before the first release, and Release
  switches it on
- commit
- with a remote: push `main` and the base branch, wait for the CI run of
  the base branch's pushed commit inside your turn and fix what fails
  on the hosted runner without changing what a test checks; the setup is
  done when it is green. A host may start no run for the first push into
  a repository it has just created: if none shows after two minutes, push
  one empty commit and wait two more; if there is still none, record it
  under "Next" in STATUS.md, tell the user where to look, and go on

## Step 6: prove the worktrees

Every plan of a phase is built in a worktree of its own, up to four at the
same time, with nobody there to help. Try it once now, while the user is:

1. `wcc worktree add probe-1` and `wcc worktree add probe-2`.
2. Run the fast tests in both at the same time, with the command of the
   project CLAUDE.md. Both must be green.
3. Try to read `.env` in one of them with the Read tool. It must be
   refused; do not look for another way to read it.
4. `wcc worktree remove probe-1` and `probe-2`. Both must report nothing
   left, and what "Checkout cleanup" is to take away must be gone.

Fix what fails, then repeat from 1:

- a command of "Checkout setup" fails or something is missing: correct
  the section.
- the two runs disturb each other (one database, one port, one cache
  folder): give each checkout its own, derived from its folder, in the
  test configuration.
- files remain that this user cannot delete (a container wrote them as
  another user): make the project's containers run as the user who
  starts them. Tell the user which folder is left; deleting it needs
  their rights and is their step.
- `.env` was readable: the deny rule of step 3 is not in effect; correct
  it, and tell the user if it only takes effect in a new session.
- a tool of the main checkout (linter, formatter, test runner, bundler,
  image build) now finds the code a second time under
  `.claude/worktrees/`: exclude the folder in that tool's configuration.
  Only if that cannot be done, ask the user whether the worktrees should
  live in another folder, and which; `git config wcc.worktrees <path>`
  sets it for this checkout.

Then `wcc worktree proven` notes that it passed, in this checkout only:
another machine proves it again. Commit what the fixes changed.

If "Stack" or "Machine prerequisites" in SPEC.md names steps that run for
long without printing anything (a machine that boots, an image that
builds, a long simulation), ask the user for the longest such silence and
write `- Quiet limit: <minutes> min` under "Build and test commands" in
the project CLAUDE.md, a third above it. `wcc progress --wait` reports a
phase as possibly hanging only after that time without any sign of work;
without the line it is twenty minutes. If a single plan of this project
will hold runs of hours by nature, also write `- Plan limit: <minutes>
min` there: `wcc progress --wait` returns to have a plan looked at when
one agent works longer than that, ninety minutes without the line.

## Step 7: report

Tell the user in at most five lines what was checked, what was created, and
whether Build can start in separate processes (below). Then offer to
start Build.
