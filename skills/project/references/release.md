# release: bring a finished milestone into main and publish it

A milestone is built on its own branch `wcc/milestone-<n>`, the base branch
of its phases. `main` gets it only here. The phase folders are not in
git; Release deletes them, because no skill reads them any more and
their plans and assumptions are out of date. What still
holds lives in DECISIONS.md, ARCHITECTURE.md, `research/EXPERIMENTS.md`,
`decisions/` and the documentation; of the first and the third, what
the built code says by now goes too (`wcc tidy`). The milestone branch stays
for later fixes; after a feedback phase Release runs again. A project
whose base branch is `main` itself skips the merge.

If the user only asks what a release would do, report what would change
and write nothing. A version the user names is the version to publish.

## 1. Preconditions

Stop and say why if one does not hold:

- `.project/STATUS.md` exists and its first line is `STATUS: DONE`. Any
  other value means a phase or a manual check is still open; say
  what `wcc status` shows instead. A user who wants to publish while a
  check is open is asked that check first: one answer settles it.
- The project is a git repository, the base branch named in STATUS.md is
  checked out, and the working tree has no uncommitted changes to tracked
  files. If it has, show them and stop.
- The finished milestone has its tag `wcc-milestone-<n>` (`git tag
  --list`). It is set by the close of the last
  phase and never pushed. If it is missing, or the milestone branch has
  commits after it (a manual check recorded, a phase added after the
  first close), set it to the head of the milestone branch with `git tag
  -f` and say so in the list.

## 2. Collect

Find, without changing anything:

1. **Phase folders**: the files `phases/run-*` the phase processes left,
   and each folder in `phases/` whose phase is a checked
   line in the section of a tagged milestone in ROADMAP.md. A folder of an
   unchecked phase, or one that "Open manual checks" in STATUS.md names,
   stays; name it. If git tracks files in `phases/` (`git ls-files
   .project/phases`), or a tracked file names a path inside one of the
   folders (`git grep -n "phases/<id>/"` per folder), the project is from
   an older version: run the upgrade (`upgrade.md`) first.
2. **Roadmap**: the section of the finished milestone in ROADMAP.md.
3. **Branches**: local branches `wcc/phase-*` and plan branches that are
   merged into the base branch (`git branch --merged`). Unmerged ones are
   named and kept; milestone branches always stay.
4. **Worktrees**: what `wcc worktree list` prints, the folders left over
   that git does not list included, each with its size.
5. **Merge**: whether the base branch is a milestone branch that `main`
   (or the default branch) does not contain yet.
6. **Scratch**: `research/experiments/`, if it exists; and what `wcc
   tidy --days 0` says can go.
7. **Stray files**: untracked files that `.gitignore` does not cover
   (`git status --porcelain`), each with its path and size. Look into
   each one before naming it, so the user can decide.
8. **Other projects**: whether `wcc workspace` shows a line under "In
   flight" saying that this project uses what another has not released
   yet. That stops nothing; it is part of the question in step 3.
9. **Release**: the section "Release" in SPEC.md. If it says `none` or is
   missing, nothing is published. Otherwise check what it names under
   "Tools" and "Remote" (a login, the remote and its URL), and propose the
   version by its rule, or take the one the user named. A version tag
   that exists already is never reused. Draft the release notes in
   English, for people who use the project, not for its developers: what
   they can do now that they could not before, from the requirements of the
   milestone in REQUIREMENTS.md, in their terms; how to
   install or update, from the user documentation; known limitations the
   documentation names. A few short sections, no requirement IDs, phase
   numbers or commit lists.

## 3. Ask once

Show the result as one short list, grouped as above, with numbers (folders,
branches) instead of every path where there are many; name
every stray file, and say that the phase folders are deleted for good,
since git does not hold them. For a release, name the version, the remote and each
step that leaves this machine (the push of `main`, the tag, what the tag
starts), and the release notes in full. If this project uses what another has not released
yet, say so in the same list, in one sentence: the version published now
runs with no released version of that project, and whoever installs it
needs that project's next release. Ask once whether to apply it,
whether the version and the notes fit, and for
each stray file whether to delete it; a file the user wants to keep stays
untracked. If the user only asked what would happen, stop after the list. If a tool or the remote
the release needs is missing, say how to set it up and leave the release
out of this run.

## 4. Tidy and merge

1. Delete the phase folders, each by its full path, and nothing else in
   `phases/`.
2. Delete the phase lines of the milestone's section in ROADMAP.md and
   leave only its
   heading with one line below it: `Done: phases <lowest>–<highest>,
   <B, F, T and N phases, each as a range>; tag wcc-milestone-<n>` and the
   version, if one is published. `wcc next-id` numbers new phases on from
   that line.
3. Delete `research/experiments/` and the stray files the user agreed to.
   Then `wcc tidy --yes --days 0`: the decisions of the built phases
   with a low cost of change and the confirmed experiments nothing names
   any more are in the code now, and it prints how many went.
4. Remove each worktree with `wcc worktree remove <name>`, never by
   force. A worktree git refuses because of changes is named and kept.
   Then `git worktree prune`. A folder left over that git does not list
   is deleted only if the user agreed to it in the question, and never
   with elevated rights: what this user cannot delete is named with the
   command the user runs.
5. Delete the merged branches with `git branch -d`, never `-D`.
6. Note in STATUS.md under "Current state" that the milestone reaches
   `main`, and the version if one is published: the note has to be in
   the commit that is merged and tagged. If a version is published,
   change the line `- Installations: none` of the project CLAUDE.md, if
   it is there, to `- Installations: yes`.
7. Commit the changed files, staged by name, with
   the message `Clean up after milestone <n>`, on the base branch, and
   move the milestone tag to it with `git tag -f`.
8. If the merge is due, check out `main` and merge the milestone branch
   with `git merge --no-ff wcc/milestone-<n>`, message `Milestone <n>`. On
   a conflict, abort the merge, name the files and stop.

## 5. Publish

Only with a release the user agreed to; otherwise leave the push to the
user. Follow the steps of the section "Release" in SPEC.md, from `main`:

1. Push `main` to the remote it names. Push nothing else: no
   `wcc-milestone-*` tag, never `--all` or `--tags`. The milestone branch
   reaches the remote with each phase, if "Repository" names one.
2. If it names a check before the tag (CI green on the pushed commit),
   wait for it inside your turn, with a time limit of about twice its
   usual run. If it fails, stop before the tag and report what failed.
3. Create the version tag as an annotated tag on the commit just pushed,
   with the agreed release notes as its message, and push it alone, by
   name. The release takes its notes from the tag as "Notes" under
   "Release" says; if it names nothing, set them with its tool after the
   release exists.
4. Wait for what the tag starts, then run the check under "Done when".
   A tag that was pushed is never moved or deleted; if the release failed,
   report what is missing, and a repaired release takes the next version.
5. With the first release `main` holds code for the first time. What the
   host checks only on the default branch (code scanning, dependency
   checks) is switched on now, if "Repository" in SPEC.md names it: add
   its workflow or setting on the base branch, bring it to `main` with
   the next merge or, if the user agrees, now, and read its first run.
   Findings of that run are sorted like findings of the user (`check.md`).

Check out the base branch again at the end. If the version was not
published after all, correct the note in STATUS.md and commit that.

In a workspace, once the version is published, or `main` holds the
milestone where nothing is published: `wcc workspace tidy --released
<this project>`. It drops the lines of "In flight" that waited for this
release; name the projects they stood for in the report, since each may
now raise the lowest version its manifest accepts.

## 6. Report

At most five lines: what was removed, whether `main` holds the milestone, the version published and
where, what was kept and why. The status stays `DONE`. Next comes
the next milestone (`change.md`), if the user wants one; if the project is finished, there is
nothing more to do.
