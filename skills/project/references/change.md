# Changes after the approval

Once the documents are approved, something new or different runs through
the same modes in small: Problem if it touches the idea, Design for its
requirements, tests and phases, and the steps below work it into every
document. This file also covers the open decisions a phase collected, the
backlog and the next milestone.

## Open decisions

A phase collects what only the user can decide under "Open
decisions" in STATUS.md, each entry with a question, options and a
recommendation. The user is here now, so this is where they are answered.

- **The user named no change:** show the backlog line of `wcc status`
  and, if entries are open, present them all as one question:
  per entry its ID, the question, the options and the recommendation,
  offered in the user's language. The user may answer some and defer the
  rest. Each answer is a change: work it in with the steps below and remove
  its entry. If no entry is open and no change was named, ask what should
  change.
- **With a change that starts the next milestone:** if entries are open,
  show them first in the same way. The next milestone is planned on top of the
  answers; deferred entries stay open.
- **Any other change:** if it settles an open entry, remove that entry too.

An answer the user gives in their own words can differ from every option;
take it as it is. Record each answer in DECISIONS.md with its `Q<n>`.

An entry a plan of a running phase waits for (the entry names its phase
in brackets, `wcc progress <id>` says whether it runs) is answered to
that phase:
send the answer to the session `wcc-phase-<id>` with SendMessage, in
English, with the `Q<n>` and the user's words, and write nothing
yourself. The phase has its branch checked out here, records the answer
and builds the plan in the same run.

## Backlog

BACKLOG.md is a parking lot; nothing in it runs unless the user takes it in
here. When the user asks for the backlog, or names items:

1. Show the open items grouped by severity (`security`, `data`, `bug`,
   `later`, `minor`), one line each, with your recommendation per item:
   take in, keep, or drop.
2. Take the user's choice. Items to take in become one backlog phase: `wcc insert-phase B
   "Backlog: <short title>"` inserts it in ROADMAP.md before the first
   phase of the current milestone that has not started and prints its ID;
   copy the items into `phases/B<n>/PLAN.md` under "Items". If the status
   is `DONE`, `wcc set-status READY`.
3. Dropped items are deleted with `wcc backlog drop "<part of the item>"`.
   Kept items stay.

## Development environment

What concerns the way the project is built and tested, not the product
(the tests take too long, a check is flaky, the setup of a checkout fails,
test containers leave files behind), becomes a tooling phase: `wcc
insert-phase T "Tooling: <short title>"` inserts it like a backlog phase
and prints its ID; write what to improve into `phases/T<n>/PLAN.md` under
"Items", each with the value measured now where there is one and the
command that measures it. It needs no requirement. If the status is
`DONE`, `wcc set-status READY`.

## A check

When the change is a check of the project (a scanner, an analysis of the
code, tests that go over everything, a gate in the CI or the release),
nothing is written before the user has confirmed what it is for. Show in
a few lines, and end the turn with them:

- what is to be protected, and against whom: who attacks or errs, and
  with which access (nobody logged in, an account with few rights, an
  administrator)
- what the proposed check can show of that, and what it cannot
- what it costs: to build, per run, and how often it runs
- what the project already has towards the same goal

Propose the cheapest check that shows it. What is decided by the source
alone (how a query is put together, where output is left unescaped) is a
rule of the code analysis or the linter the project already runs, not a
test: tests do not read source files. The requirements that follow
say what holds and get a test level by the rules in `design.md`.

## Steps

1. Classify the change:
   - **Idea** (goal, non-goal, target vision, constraint): change IDEA.md
     first.
   - **Requirements, spec or architecture** (requirement, stack,
     component): IDEA.md stays as it is.
   - **Next milestone** (a target vision item should be built now): if
     `Base branch` in STATUS.md names a milestone branch, check that it is
     merged into `main` (or the default branch), which Release
     does; if not, say so and stop.
     Create `wcc/milestone-<n>` from `main`, check it out and write it as
     `Base branch` into STATUS.md, so this change and every phase of the
     milestone land there. Then move or
     write its requirements in REQUIREMENTS.md under `## Milestone <n>`, by
     the rules in `design.md`, add a section `## Milestone <n>:
     <title>` with phases and their success criteria to ROADMAP.md before
     "Later", remove the item from "Later", and fill "Coverage". Phase
     numbers continue from `wcc next-id phase`.
   - **Repository or release** (where the code lives, how it is
     published): change "Repository and publication" in IDEA.md and
     "Repository" or "Release" in SPEC.md. A new host or CI is set up by
     running the setup (`prepare.md`) again; what a release needs beyond
     it becomes a phase, with requirements as "Release" in `design.md`
     says.
   - **Tooling for Claude** (for example an MCP server): besides the
     documents, it must be configured in the project so Claude Code can use it.
     Add one sentence to the project CLAUDE.md on what it is for.
2. Update every affected document: REQUIREMENTS.md, SPEC.md,
   ARCHITECTURE.md, UI-SPEC.md, ROADMAP.md and the folders of phases not
   started. A new requirement is one line with a new ID and its test level
   by the rules in `design.md` and a line in "Coverage"; a
   changed one keeps its ID and is reworded to what holds now, without
   a clause about what it replaced where `design.md` rules that out;
   say which levels are `e2e`, `none` or `manual`. A change to behaviour that
   is already documented names the affected documents in the phase that
   builds it, so its documentation plan updates them. A change to the documentation
   itself (a new audience, a new document, a project that had none) goes
   into "Documentation" in IDEA.md and SPEC.md; if it has to cover what is
   already built, schedule a phase for it. If the change brings a new library, API or
   tool, let the `researcher` agent check it first and take its version by
   the rule in `design.md`. If it
   adds a component or phases, a single phase with a single requirement
   included, run the `feasibility-checker` with the new
   requirement IDs and the sections the change added, as
   `elaboration.md` says, then the `spec-reviewer` with the new and changed
   requirement IDs and phases, and fix what it finds before step 7. Run `wcc check`
   afterwards and fix what it prints. If the
   change replaces something an entry in `research/EXPERIMENTS.md` was checked with,
   set that entry to `superseded` with the reason; do not delete it. Never
   leave two documents contradicting each other, nor two places in one:
   search every document for the terms, names and values the change
   affects and update each place, because a rule is often stated in more
   than one section. Every phase reads
   these documents, so add only what other components build on to
   ARCHITECTURE.md, not how a component does its work inside 
3. Record the change in DECISIONS.md with `Type: change`, `What` and `Why`
   in one sentence each. Entries the change revokes or changes are deleted,
   as the header of DECISIONS.md says.
4. State the cost honestly before applying it if code already exists:
   - additions are cheap and are scheduled as a new phase or plan
   - a stack change means rewriting existing code; name the affected
     phases and schedule the rebuild as its own phase
   - a target vision item the architecture cannot absorb needs a rebuild phase
5. Remove the entries under "Open decisions" in STATUS.md this change
   settles, and check off the BACKLOG.md items it takes up. Write `- none` if the section
   is empty then. In the phase folders, turn plans marked `[!]` with ` - waits for
   Q<n>` of a settled entry back to `[ ]`, adjusted to the answer.
6. Update the status: if it was `BLOCKED` because of this point, or `DONE`
   and the roadmap now has open phases again, `wcc set-status READY`. Leave earlier
   values (`IDEA` to `SPEC_REVIEW`) as they are.
7. If the project is a git repository, commit the documents this change
   touched, staged by name, on the current branch.
8. Summarize in at most five lines what changed and what happens next. If the
   change needs new tools on the machine, the setup (`prepare.md`) runs
   next, otherwise Build; offer to go on with it.
