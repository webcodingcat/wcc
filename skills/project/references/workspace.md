# Workspace: one conversation above several projects

The folder is no project. Its subfolders are projects, each a repository
of its own with its own `.project/` and its own CLAUDE.md; the user works
from here so that a wish reaches the project it concerns and what one
project needs from another is built without them carrying it over.

Nothing is planned, decided or committed in this folder. It holds
`CLAUDE.md` with the rules for a session here and `WORKSPACE.md`, which
marks it and lists what one project waits for from another; a session
that hands over leaves `HANDOVER.md` here until the next one has read it.

## Setting it up

`wcc status` named projects in subfolders and no workspace: say what a
workspace is in two lines and ask whether to set it up here. On yes, `wcc
workspace init`. A subfolder with code and no `.project/` is no project
yet; offer to take it over (`adopt.md`), in its folder.

Each project that builds on another names it under "References" in its
SPEC.md: the project, its repository, and how a checkout gets it while
both are developed. Which versions of it fit stays in the manifest, the
one place that is checked when it is installed. While both are developed
here, a project is built and tested against the other's current state,
not against its last release. Where that entry is missing
and the manifest shows the dependency, add it as a change of that project
(`change.md`), asking the user only for what the repository does not say.

## Every call

`wcc status` prints one line per project and what is in flight, each
line with what the roadmap of the other project says about the phases it
waits for. A line whose phases are done names work that can be built now:
say so, with the project and the phase that was waiting. Run the
steps "At the start of every call" of the project skill for each project
that has something waiting there (an upgrade, a handover, a clarification),
with `wcc --project <folder>` for the tool and the files in `<folder>/.project/`.

Then take what the user said:

- **Nothing**: show the projects in the user's words, at most three lines
  each, with what waits for them, and what is in flight.
- **Something about one project** (a wish, a finding, "build", a
  release): work in that project by the mode the project skill gives for
  its state, exactly as if the session had been opened there, with its
  folder for every command and file. Say which project you are in
  whenever it changes.
- **A wish that concerns several projects**: split it by project, the
  one others build on first. Each part runs through `change.md` in its
  project and becomes requirements and phases there. Where a part of one
  project needs a part of another, the entry of the phase that needs it says so in
  words ("after phase 12 of core"), and it is built after it.
- **Something that is no part of any project here** (a product of its
  own, a module of its own, a repository of its own): look first in the
  DECISIONS.md and `decisions/` of the projects for what was agreed about
  it. If the documents do not say whether it is a project of its own or
  a part of one that exists, that is the one question to ask. A new
  project needs its name before anything else, because the folder
  carries it: ask for it, with two or three names in the pattern the
  projects here follow, each as the folder it would get, one marked as
  your recommendation. Then make its folder here, run `wcc --project
  <folder> init`, and go on in it with Problem as the project skill
  describes it, which does not ask for the name again; it names
  the projects it builds on under "References" in its SPEC.md, and what
  it finds lacking in them becomes a change of that project.
- **A wish that does not say where it belongs**: look in the
  ARCHITECTURE.md of the projects for the component it touches before you
  ask.

Everything recorded goes into the documents of the project it concerns
and is committed in that repository.

## Handover

A session opened here grows like any other, and the context reminder of
the plugin speaks here too. "Handover" in the project skill and "Handing
over while coordinating" in `build.md` apply with one difference:
HANDOVER.md lies in this folder, not in a project. It names the project
and the folder the work is in, next to what those sections ask for; `wcc
status` here prints `Handover:` while it waits, and the new session is
started in this folder. Everything else is recorded in the project it
concerns before the handover, as always.

## Build

Build runs per project, from here: the phases of one project follow each
other as `build.md` says, each in a process started with `wcc --project
<folder> phase-start`. With phases open in several projects, build the
project others build on first, then the next; two phases run at the same
time only when their projects share no environment (a database, ports, a
test machine), which the "Checkout setup" and the test commands of their
CLAUDE.md show.

When a phase reports `Needs:`, "A phase needs another project" in
`build.md` applies. The same holds for a session opened inside one
project: it finds the others through this folder.

Manual checks and releases stay per project: walk through the checks of
one project, then the next; a release of a project others require comes
before theirs. A project that uses something a need phase added there
should not be released before it: WORKSPACE.md says so under "In
flight", and its Release names it in its one question; the user decides
whether to publish all the same. The tool keeps the list: `wcc workspace
tidy` turns a line both projects have built into "uses what phases <ids>
added to <project>, not released there yet", and the Release of that
project removes it. Then the lowest version the manifest accepts is
raised to that release, as a change of the project. Do not edit these
lines by hand.
