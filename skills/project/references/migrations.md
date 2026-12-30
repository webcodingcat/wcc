# Migrations

One entry per plugin version whose change needs something in an existing
project. Every entry says how to detect that it is still needed, so it can be
checked on any project, whatever version it claims. Entries only for
versions that need nothing in a project are left out.

Changes to rules in the project CLAUDE.md need no entry here: the upgrade
compares the project CLAUDE.md with the current template anyway. An entry is
needed when a planning document needs a new section, a renamed key, content
in a new form, or a follow-up with the user.

Format:

```
## <version> <short title>

- Detect: <what in the project shows that the entry is still needed>
- Do: <what the upgrade changes now>
- Follow-up: <what is put to the user afterwards, and why; omit if none>
```

Newest entries first.

## 0.60.0 A matrix of the workflow runs here too

- Detect: the project CLAUDE.md has a line `- CI run:`, the CI workflow
  has a matrix, and one of its values is neither run by that command nor
  named on the line after `hosted only:`.
- Do: nothing.
- Follow-up: say what only the host checks and what running it here would
  add to each phase, and ask whether the local run is to cover it
  (recommended where a second image of the tools is enough). On a yes
  insert a tooling phase (`wcc insert-phase T`) that has the command run
  every value. On a no, or where this machine cannot, add `; hosted only:
  <values>` to the line.

## 0.58.0 One command for what the CI runs

- Detect: "Repository" in `.project/SPEC.md` names a CI or the project
  has a CI workflow, and "Build and test commands" of the project
  CLAUDE.md has no line `- CI run:`.
- Do: make the one command that runs the steps of the workflow in their
  order, as step 5 of `prepare.md` describes it, and run it once in a
  fresh worktree (`wcc worktree add upgrade-ci`, removed afterwards). If
  it passes, write `- CI run: <command>` and let the workflow call it,
  with what only the hosted run can do as a matrix around it; push
  nothing. If it fails, write neither and insert a tooling phase (`wcc
  insert-phase T`) whose item says what differs between this machine and
  the hosted run.
- Follow-up: tell the user how long the command took, because every
  phase runs it before it pushes from now on.

## 0.58.0 A folder limit

- Detect: the project CLAUDE.md has no line `- Folder limit:`.
- Do: where the project CLAUDE.md or ARCHITECTURE.md already states how
  many files a folder holds at most, write `- Folder limit: <n> files`
  into "During a phase" of the project CLAUDE.md with that number.
  Otherwise nothing.
- Follow-up: where no number was found, ask once whether the project
  wants a limit (recommended: 12), with what `wcc folders` would report
  for it today in one line; on a yes write the line, and add "Folders" to
  ARCHITECTURE.md from `../assets/ARCHITECTURE.md` with the layout the
  code has. Folders that are over the limit already are no fault of a
  phase: a tooling phase moves them if the user wants it.

## 0.58.0 What worktrees left with the container service

- Detect: `wcc worktree list` prints a line `container:` or `image:`
  while no phase runs.
- Do: where the tests or "Checkout setup" start containers from the
  checkout and "Checkout cleanup" does not end them, add the command that
  does, with their volumes and the images built for them.
- Follow-up: tell the user what is left with the command that removes
  it; running it is theirs to say.

## 0.55.0 An adopted project says whether it is installed anywhere

- Detect: `.project/ROADMAP.md` has the line `Done: adopted from the
  existing code` and no other line `Done:`, and the project CLAUDE.md
  has no line `- Installations:`.
- Do: nothing.
- Follow-up: ask whether the project is installed anywhere with data that
  has to survive a change, and write `- Installations: none` or `-
  Installations: yes` under "Build and test commands" in the project
  CLAUDE.md. With `none`, phases build nothing that converts an earlier
  state until the first release.

## 0.54.1 The format of DECISIONS.md shows no heading

- Detect: `.project/DECISIONS.md` has the line `## <date> <short title>`,
  or `wcc check` warns of entries inside the code block that shows the
  format.
- Do: move every entry that stands inside that code block, unchanged, to
  the place directly above the first entry below the head. Then replace
  the head, from `Format:` to the closing line of the code block, by the
  sentence and the code block of `../assets/DECISIONS.md`, drop "Newest
  entries first." from the first paragraph, and put the comment that ends
  the template's head directly above the first entry.

## 0.48.0 A worktree that goes takes along what it made outside its folder

- Detect: the project CLAUDE.md has a section "Checkout setup" and no
  section "Checkout cleanup", while the setup commands or the test
  configuration make something outside the checkout's folder that is
  named after the checkout (a test database per worktree or per test
  worker, a volume).
- Do: write "Checkout cleanup" after "Checkout setup", as step 5 of
  `prepare.md` describes it, and try it once: `wcc worktree add probe-1`,
  the fast tests there, `wcc worktree remove probe-1`, then look that
  what the worktree made is gone and what the main checkout uses is
  still there. Delete nothing that was there before.
- Follow-up: tell the user what earlier worktrees have left (how many
  databases or volumes, how much space) with the one command that
  removes them; running it is theirs to say.

## 0.47.0 The delivery build is a check of every phase

- Detect: "Build and test commands" of the project CLAUDE.md has no line
  `- Delivery build:`, while the project hands out something that is
  built: "Release" in SPEC.md, a release workflow, a `Dockerfile` or a
  packaging script says so.
- Do: find the command the release builds with, without what only
  development installs, and run it once. If it passes, write `- Delivery
  build: <command>` under "Build and test commands" and add the command
  to the CI workflow next to the fast commands. If it fails, write
  neither and add a backlog item of severity `bug` that says what does
  not build. A project that hands out its source as it is gets nothing.
- Follow-up: tell the user how long the build took, because every phase
  runs it at its close from now on, and what failed if it did.

## 0.41.0 Worktrees inside the project, a short "Current state"

- Detect: `.gitignore` has no line `.claude/worktrees/`; or
  `permissions.deny` in `.claude/settings.json` holds `Read(./.env)`; or
  `wcc worktree list` names a path in `<project folder>-worktrees` next
  to the project; or the project CLAUDE.md has build and test commands
  but no section "Checkout setup", while its README or its commands show
  that a fresh checkout needs an install or build step; or `wcc check`
  warns that "Current state" in STATUS.md is too long.
- Do: add `.claude/worktrees/` to `.gitignore`, and to `.dockerignore`
  if the project has one. Replace `Read(./.env)` and `Read(./.env.local)`
  in `permissions.deny` by `Read(//**/.env)` and `Read(//**/.env.local)`,
  and every other rule there of the form `Read(./<file>)` for a secret
  file of the project by `Read(//**/<file>)`.
  Remove the worktrees in the old folder whose branches are merged with
  `wcc worktree remove <name>`; one of an interrupted phase stays where
  it is until that phase has merged it. Write "Checkout setup" into the
  project CLAUDE.md as step 5 of `prepare.md` says, from the commands the
  README and the project CLAUDE.md already name. Shorten "Current state"
  to its fields and what still holds: a note about the user's own
  installation goes into the `Setup:` line of the open manual checks it
  concerns in `phases/<id>/CHECKS.md` and, where the project has
  developer documentation, into it as what to run after pulling;
  something that waits for the user goes under "Open manual checks" or,
  for the release, stays as one line; an agreement goes to DECISIONS.md
  if it is not there; what only tells what happened is deleted.
- Follow-up: name the folders `wcc worktree list` still reports as left
  over, with their size, for the user to delete: files a container wrote
  as another user need their rights. Say that Build tries the worktrees
  once before its next phase (`wcc status` says they are not proven).

## 0.40.0 One command, no options

- Detect: a file in `.project/`, other than those in `decisions/`, or
  the project `CLAUDE.md` names
  `/wcc:idea`, `/wcc:spec`, `/wcc:change`, `/wcc:report`, `/wcc:feedback`,
  `/wcc:phase`, `/wcc:prepare`, `/wcc:status`, `/wcc:release`,
  `/wcc:options`, `/wcc:upgrade` or `/wcc:prototype`; or
  `.project/OPTIONS.md` exists; or ROADMAP.md holds a line `Stops for:
  manual check`.
- Do: in the comments and headers of STATUS.md, ROADMAP.md, BACKLOG.md and
  FEEDBACK.md, take the wording of the templates in `../assets/`; in
  lines the project wrote itself ("Next:" in STATUS.md, entries of
  DECISIONS.md), replace the command with `/wcc:project`. Leave every
  other "feedback" as it is (FEEDBACK.md, feedback phases, `source:
  feedback`), and the records in `decisions/`, which keep the commands
  of their time. Delete OPTIONS.md (`git rm` where it is tracked): its
  options are fixed now. Remove the lines `Stops for: manual check` from
  ROADMAP.md; manual checks wait for the end of the milestone.
- Follow-up: if OPTIONS.md set `Accept assumptions: no`, `Chain phases:
  no` or `Manual checks: wait`, tell the user in one line that phases now
  take their assumptions without showing them, follow each other, and
  collect manual checks for the end of the milestone.

## 0.39.0 No files for finished work

- Detect: `.project/ROADMAP-DONE.md`, `.project/DECISIONS-DONE.md` or
  `.project/BACKLOG-DONE.md` exists, or BACKLOG.md holds checked items.
- Do: delete the three files (`git rm` where they are tracked; the
  history keeps them), delete the checked items from BACKLOG.md, and take
  the header paragraphs of DECISIONS.md and BACKLOG.md and the comment at
  the top of ROADMAP.md from the templates. Remove what tracked files say
  about the three files.

## 0.39.0 Phase folders are not in git

- Detect: `.gitignore` has no line `.project/phases/`, or `git ls-files
  .project/phases` lists files.
- Do: add `.project/phases/` to `.gitignore`. Take the tracked files out
  of the index with `git rm -r -q --cached .project/phases`, which leaves
  them on disk. Remove the arrow `→ phases/<id>/` from the phase lines in
  ROADMAP.md; an arrow `→ wcc-milestone-<n>` stays.
  Resolve every other place in tracked files that names a path inside an
  existing phase folder (`git grep -n "phases/"`): where the line cannot
  be understood without what it points to, put that into the line in one
  sentence, then remove the path. A path marked with a milestone tag
  stays. Commit `.gitignore`, the removal from the index and the files
  changed.
  Tell the user that the folders now exist only in this checkout and that
  earlier milestone tags still hold those committed before.

## 0.35.0 Phases push the milestone branch

- Detect: "Repository" in SPEC.md names a host, and SPEC.md or the
  project `CLAUDE.md` says that phases do not push, or the CI workflow
  SPEC.md names does not run on pushes to `wcc/milestone-*`.
- Do: nothing; the project decided this.
- Follow-up: ask once whether the project takes the behaviour of the
  plugin: every phase pushes its milestone branch, the CI runs on it, and
  the next phase reads that result at its start; `main` still gets only
  what Release merges. On a yes, change it as `change.md` says: "Repository"
  in SPEC.md, the project's rule in `CLAUDE.md`, the entry in DECISIONS.md,
  the triggers of the workflow and what the developer documentation says
  about them.

## 0.32.14 Revoked decisions leave DECISIONS.md

- Detect: the header of `.project/DECISIONS.md` has no `Replaces:` line in
  its format.
- Do: take the format and the paragraph on replaced entries from the header
  of `../assets/DECISIONS.md` into the header of DECISIONS.md.
  Delete every entry
  that a later entry plainly revokes or changes, and add
  `Replaces:` to that later entry; where it is not plain whether an entry
  still holds, leave it.

## 0.32.10 Auto mode entry for agent access

- Detect: "Accounts and secrets" in `.project/SPEC.md` names access agents
  use against a running instance through a tool's login, and
  `claude auto-mode config` lists no environment entry for that context.
- Do: show the user the `autoMode.environment` entry as step 3 of
  `prepare.md` describes it, for their own
  `~/.claude/settings.json`; do not write that file.

## 0.32.9 Permission rule for agent access

- Detect: "Accounts and secrets" in `.project/SPEC.md` names access agents
  use against a running instance through a tool's login (a named context
  of a CLI), and `permissions.allow` in `.claude/settings.json` has no
  rule for that tool and context.
- Do: add the rule as step 3 of `prepare.md` describes it,
  for that context only.

## 0.32.7 References in SPEC.md

- Detect: `.project/SPEC.md` has no heading `## References`.
- Do: add the section `## References` from `../assets/SPEC.md`
  before "Accounts and secrets". Fill it with the external descriptions
  SPEC.md, ARCHITECTURE.md or DECISIONS.md already say the project must
  match (an API it re-implements, a file format, a protocol), each with
  the path of its copy and its version as those files state them; ask the
  user for a path no file states. Without any, write "none".
