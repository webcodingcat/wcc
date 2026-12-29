# Elaboration: finish the documents and get them approved

What was agreed in Design is written out, checked, and presented once more
as what will be built. After the approval nobody is asked until the
milestone is built.

If STATUS.md already says `SPEC_REVIEW`, an earlier session stopped while
waiting for the approval: derive nothing again and go straight to "Summary
and approval" with the existing documents.

## Finish

Complete REQUIREMENTS.md, SPEC.md, ARCHITECTURE.md, ROADMAP.md and, with a
user interface, UI-SPEC.md by the rules in `design.md`. Record the stack
with the rejected alternatives and the sources in DECISIONS.md.

## Check

1. Run `wcc check` and fix every error it prints: a requirement without a
   test level or without exactly one phase, a phase without two to five
   success criteria, a placeholder left from a template.
2. Run the `feasibility-checker` agent on IDEA, SPEC and ARCHITECTURE. It
   finds the riskiest assumptions and verifies them by research or a small
   experiment in `research/experiments/`. If an assumption fails, change
   the architecture now, record it in DECISIONS.md, and tell the user in
   Design terms what changed.

   The agent installs nothing. If it reports missing tools, show the user
   the list in one go: tool, version, the check that waits for it, install
   command, and whether the project needs it anyway or only this check.
   Offer "Installed" and "Skip". After "Installed", check that the tools
   are there and run the agent again for the checks that were waiting. A
   tool the project itself needs goes into the stack or into "Machine
   prerequisites" in SPEC.md.

   The agent cannot get administrator rights. For every check it returns
   as `needs elevated rights`, say what is being checked and why it
   matters, give the exact command to run in a terminal with elevated
   rights, and offer "Report result" and "Skip". A skipped check becomes an
   entry in DECISIONS.md with `Type: assumption` and `Cost of change:
   high`, and appears in the summary. If the agent reports that the project
   itself needs elevated rights, write that into "Machine prerequisites".

   When no check waits any more, write `research/EXPERIMENTS.md` from
   `../assets/EXPERIMENTS.md`: one entry per checked assumption, numbered
   on from `wcc next-id E`, with what
   is needed to repeat the check. Refer to the entry (`E<n>`) in
   DECISIONS.md wherever a decision rests on it. Then delete
   `research/experiments/`: the code of an experiment is not reused, only
   what it showed. Before you delete, search the planning documents, the
   entries and a waiting HANDOVER.md for paths into the folder: what one
   of them names there (a list, a table) is taken into the entry or the
   document first, in full.
3. Run the `spec-reviewer` agent, once, and give it the output of
   `wcc check`. Fix blockers. Fix its notes now if cheap, otherwise drop
   them; the backlog is for the code.

## Summary and approval

`wcc set-status SPEC_REVIEW`. Then present what will be built, in at most
ten lines:

- stack, with one line of reasoning
- components
- documentation: which documents, for whom, or none
- the phases of milestone 1
- test levels in the user's terms, for example "38 requirements are
  checked in code (seconds), 12 against the real environment (about 15
  minutes per full run), 6 get no test of their own, 4 you check by hand
  at the end"
- what the user has to provide before Build: accounts, keys, tools, and
  elevated rights if the project needs them
- what changed since the draft the user last saw, and the decisions with
  high consequences from DECISIONS.md with the most consequential
  assumptions, together at most five. If there are more decisions with
  high consequences, show them all in a list below: the user approves them
  here, and nowhere else.

Wait for the approval. An objection is no single change to squeeze in: say
which mode it belongs to, go back there, and return here when it is
settled. If it touches the idea itself, IDEA.md changes first.

After the approval, `wcc set-status READY`, record the approval in
DECISIONS.md, and go on with the setup (`prepare.md`) in the same session.

## Deriving again

When the user says, before approving, that the whole design went wrong, or
a plugin update changed the rules it was written under, start over from
IDEA.md. Before the project is set up there is usually no git repository,
so nothing keeps the old documents. Say in two or three lines what goes and
what stays, and that every requirement ID, test level and phase is decided
anew and the feasibility checks run again; offer "Derive again" and "Keep
it".

After "Derive again":

- delete REQUIREMENTS.md, SPEC.md, ARCHITECTURE.md, ROADMAP.md, UI-SPEC.md
  and the folder `research/`
- remove from DECISIONS.md the entries Design and Elaboration wrote (the
  stack, the architecture, test levels, skipped checks). Entries from
  Problem stay; when in doubt an entry stays.
- delete from `decisions/` what settles the stack or a version of it, the
  whole file or the part of it, so the stack is chosen anew; name these
  files before the question. What `decisions/` settles about the idea
  stays, and so does IDEA.md with its constraints.
- `wcc set-status IDEA_DONE`; in a git repository commit this, the files
  staged by name

Then enter Design without reading what was deleted back from the
conversation: the new documents come from IDEA.md and fresh research.
