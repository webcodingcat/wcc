# Upgrade: bring a project up to the installed wcc version

The skills of a newer wcc version search the project files for keys,
sections and rules that an older version did not write. A plugin cannot ship
a CLAUDE.md that is always loaded, so the project CLAUDE.md is a copy of a
template and never changes when the plugin does. The upgrade closes that gap,
by itself at the start of a call, when `wcc status` prints a line
`Upgrade:`. It changes the form of the project files, never their decisions: what the
user decided stays decided, and what needs a new decision is put to the user
afterwards, as a change (`change.md`).

## 1. Versions

- The installed version is the output of `wcc version`.
- The project version is the line `wcc version: <x.y.z>` near the top of
  the project CLAUDE.md.
- If the project version is newer than the installed one, say that the
  plugin is older than the project, recommend updating the plugin, and stop.
  Writing older rules over newer ones would undo them.

## 2. Is a run going?

The upgrade edits STATUS.md, ROADMAP.md and the project CLAUDE.md, which a
phase reads and writes. If the status is `IN_PROGRESS`, ask whether
a phase is being built in another session right now. If so, the upgrade
waits: say that the next `/wcc:project` after it ends runs it, and stop.

If the project is a git repository, check that the files the upgrade will
touch have no uncommitted changes. If they have, show them and ask whether
to commit them first, include them, or stop. Work on the branch that is
checked out. On a phase branch `wcc/phase-<id>`, say that the upgrade
reaches the base branch with the merge of that phase.

## 3. Collect

Read `migrations.md` next to this file. Check every entry, not
only the ones newer than the project version: each entry says how to detect
that it is still needed, and a project may have been upgraded by hand or
only in part. Collect each entry whose check finds something to do.

Then compare the project with the current templates, to catch what no entry
describes:

- **Project CLAUDE.md** against `../assets/project-CLAUDE.md`. If the
  project had a CLAUDE.md before wcc, the rules sit under `## wcc rules`;
  compare only that part. Go section by section:
  - a rule of the template that is missing or worded differently in the
    project: take the template wording.
  - the sections "Checkout setup", "Checkout cleanup" and "Build and test commands": keep the
    project's content; it was written by the setup for this project.
  - lines that name something of this project (a path, a command, a tool, a
    service, a requirement) or that no template would contain: they were
    added for this project. Keep them in the section they are in.
  - a line where you cannot tell whether it is an outdated template rule or
    a deliberate project rule: do not decide; put it in the list for the
    user in step 4.
- **Planning documents** against the templates in `../assets/`: compare the section headings and the key terms (`Type`,
  `Cost of change`, `Wave:`, `Size:` and the
  like). A heading or key that the template has under a new
  name is renamed. A section that is missing and needs no content is added
  with the template's placeholder. A section that is missing and needs
  content, decided by the user or derived from IDEA.md, is not invented: it
  becomes a follow-up (a change as `change.md` says for IDEA,
  REQUIREMENTS, SPEC, ARCHITECTURE and ROADMAP, the setup for build and test
  commands).

Leave alone: the code, the content of entries (requirements, decisions,
backlog items, experiments), the folders of finished phases, and
`decisions/`. Their form may be older, but nothing reads them by key any
more, and rewriting them would change the history of the project.

## 4. Decide what needs the user

What the catalogue and the templates prescribe is applied without asking:
it changes the form of the files, not what was decided. Only lines from
step 3 that could be an old rule or a rule of this project are the user's
call: ask them in one question, each with your recommendation.

If nothing is to be done, set the version line if it is missing or older
(step 5) and go on with what the user called for.

## 5. Apply

- Make the changes from step 4, with the user's answers for "Your call".
- Change the project CLAUDE.md with the edit tool, one place at a time,
  never with a script or a shell command that rewrites the file: it holds
  the rules of every session, and the permission check refuses a rewrite
  it cannot read. If an edit is refused all the same, leave the file,
  finish the rest and tell the user which lines are missing, so they can
  ask for them by name.
- Set the line `wcc version: <installed version>` in the project CLAUDE.md,
  right below its first heading (below `## wcc rules` if the rules sit
  there).
- Only where the user answered a "Your call": record that answer in
  DECISIONS.md as a decision of the user, with `Phase: upgrade`, what was
  asked and what they chose. An upgrade without such an answer writes no
  entry: the version line and the commit say that it ran.
- In a git repository, commit the changed files by name, never with
  `git add -A`, with the message `Upgrade wcc project files to <installed
  version>`.

## 6. Report

One or two lines: from which version to which and what changed. Put each
follow-up to the user as a change once the call they made is served. Then
go on with what the user called for.
