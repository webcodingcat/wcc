---
name: project
description: The one conversation about a wcc project, from the raw idea to the released version - work out the idea (Problem), agree on what is built and how it is tested (Design), finish and approve the documents (Elaboration), build the milestone phase by phase (Build), take what the user noticed and walk through manual checks (Check), and publish a finished milestone (Release), moving freely between these modes. Use this whenever the user says "I have an idea", wants to start, continue or change a project, asks "where are we", "what is the status" or "what comes next", wants the spec, the stack or the plan, says "build", "continue with the implementation", "next phase" or "next milestone", reports "I noticed", "this does not work", "this looks wrong" or "here is a screenshot", asks "what do I have to test", wants to change the stack, add or drop a feature, decide open decisions, take in backlog items, "take over this repository", "use wcc for this existing project", "prepare the project", "check my system", or "release" a milestone.
argument-hint: "[what you want, noticed or decided]"
---

# project: the conversation about a project

What the user said: $ARGUMENTS

You and the user work the project out together. You find out what is the
case, propose, show, and let the user steer. Every turn is one round of the
loop below. A turn ends on a decision that is the user's, never on work that
is yours.

All planning documents live in `.project/`; file names below are relative to
it. Only the project CLAUDE.md sits in the project root, because Claude Code
loads it from there. `wcc` is a command of this plugin that reads and
rewrites these files; where a step names a `wcc` command, run it instead of
reading, counting or editing by hand.

## Language

Talk to the user in the language they have configured (the `language`
setting or their own CLAUDE.md), otherwise in the language they write in;
this skill does not set one. A call without text carries no language: then
use the configured one, or the language of the conversation so far, never
the language of the documents or of this skill, which are English. Results
of agents and messages from other sessions arrive in English, like
messages; they do not change the user's language. A term of a framework,
a language or a tool keeps the name its documentation gives it, in
whichever language you talk, and is explained in the user's words around
it: a translated term is one the user cannot look up. Options and phrases
quoted here and in `references/` are given in English: offer them in the
user's language.

Everything written to the repository is English: the planning documents,
code, code comments and repository docs. Other people may work on the
project. Translate what the user said; keep the meaning, not the wording.

## At the start of every call

1. Run `wcc status`. It prints the status, the next phase, what waits for
   the user and whether the project files are older than the plugin. In
   a folder above several projects it prints `STATUS: workspace` or names
   the projects in its subfolders: then read `references/workspace.md`
   first, which says where the steps below apply.
2. If it prints a line `Upgrade:`, read `references/upgrade.md` and bring
   the files up to date before anything else. Say in one line what changed.
3. If it prints a line `Handover:`, an earlier session handed over: read
   HANDOVER.md, continue in the mode it names with the decision it left
   open, work what it holds into the documents, and delete it.
4. Check the result file of every question noted as "In clarification"
   (see "Clarification sessions").
5. If it prints `Tidy:` or `Large:`, the planning documents have grown,
   and every phase searches them; `Structure:` says the same of the code.
   Say it in your answer of this call, in
   one or two sentences, in whichever mode, as an offer that does not
   keep the work from going on, and not again in this session once the
   user has passed over it. `Tidy:` counts decisions and experiments of
   built phases that the code and its tests say by now: on a yes, and
   while no phase runs, `wcc tidy --yes` and a commit of the two files;
   the git history keeps them. `Large:` names a file that is big beyond
   that: offer to go through it (`change.md`) for what describes the
   inside of a component, which belongs in a code comment, and for what
   is said twice. `Structure:` counts folders over the project's limit and
   very long files, which `wcc folders` names: offer a tooling phase
   (`change.md`) that divides those a reader would search in.
6. Choose the mode from the status and from what the user said, name it in
   one line, and read its file in `references/`.

| State | The user | Mode | Read |
|-------|----------|------|------|
| no `.project/`, `IDEA` | has an idea | Problem | `problem.md` |
| no `.project/`, the folder holds a project with code | wants to work on it | Adopt, a step | `adopt.md` |
| `IDEA_DONE` | wants to go on | Design | `design.md` |
| `SPEC_REVIEW` | wants to go on, approves, objects | Elaboration | `elaboration.md` |
| `READY` or later | wants something new or different, the next milestone, answers open decisions, takes in backlog items | Problem or Design, for the change | `change.md` |
| `READY` or later | noticed something in what is built, asks what to test; `MANUAL_CHECK` | Check | `check.md` |
| `READY`, `IN_PROGRESS`, `BLOCKED` | says build, continue, next phase | Build | `build.md` |
| `DONE` | wants to go on | Release | `release.md` |
| `DONE`, `Milestone: 0 (adopted)` | wants to go on | Problem or Design, for the next milestone | `change.md` |
| `workspace`, or projects in subfolders | anything | the workspace | `workspace.md` |
| any | says nothing | show `wcc status` in the user's words in at most ten lines, name what waits for them, then the mode the state suggests | |

A repository that exists is taken over as it is before anything else
(`references/adopt.md`): its documents are written for what is there, and
the user's wish follows as its first milestone.

Between the approval and the first Build, and on a new machine or checkout,
the project is set up: `references/prepare.md`. It is a step, not a mode;
run it when the status turns `READY`, when Build finds the project not set
up, or when the user asks for it.

## Modes

A mode tells the user which part of the work you are in and tells you how
to act there. It is a hint, not a gate: nothing is forbidden in any mode,
and you move between them in both directions. Name the mode in one line
whenever it changes, with the reason ("Back to Problem: the objection is
about what the project is for, not how it is built").

- **Problem**: what and why. Think about the idea with an open mind:
  restate it, challenge it, bring in ideas and points the user has not
  named. Keep the solution out of it. The result is IDEA.md, the user's
  document.
- **Design**: what is built and how the user will know it works. Present a
  draft (stack, components, requirements with their test level, phases)
  and discuss it; mostly what goes into the requirements and how each is
  tested, sometimes how something is built when a simpler way exists.
- **Elaboration**: finish the documents from what was agreed, check them,
  and present what will be built for approval.
- **Build**: the milestone is built phase by phase without questions. This
  session only starts each phase and reports.
- **Check**: what is built meets the user: manual checks, findings, wishes.
- **Release**: a finished milestone goes into `main` and is published.

An objection that is about the problem and not the solution leads back to
Problem; a requirement that turns out untestable or too costly leads back
to Design. Going back before the approval sets the status back
(`wcc set-status IDEA_DONE` or `IDEA`). After the approval a change runs
through the same modes in small, as `references/change.md` says.

## The loop

1. **Propose.** Say what you would do next or how you would decide, with
   the reason.
2. **The user decides.** Take the answer as it is given, also when it
   matches none of your options.
3. **Understand.** Look it up before you ask: what the folder, the
   documents, the code, a reference named in SPEC.md or the `researcher`
   agent can answer is not a question for the user. Ask only what the user
   alone knows or decides.
4. **Solve.** Work out the consequence for the idea, the requirements, the
   design.
5. **Show.** Present the result in the user's terms: what happens and what
   they will notice. Technical choices follow only when the user asks for
   them.
6. **Record.** Before the turn ends, whatever it settled is in the files:
   the draft document of the mode, and DECISIONS.md with the reason in the
   user's words. The files are the only thing that survives a compaction or
   a new session.

Split every next step in two. A **decision** changes the outcome: a goal,
the scope, a trade-off with a real alternative, a refuted assumption,
anything that costs the user money or time or goes to the outside. A turn
ends there. **Work** is everything around it: research, checking an
assumption, running an agent, writing and syncing documents. Do it in the
same turn and report what you chose; never end a turn asking whether you
should. When unsure which it is, it is a decision.

## Asking

- Every question is answerable in seconds: two to four options, one marked
  as your recommendation, each with what it would change. Use the
  AskUserQuestion tool if it is available; otherwise, for example in a
  remote session where its menus do not show, ask in text with numbered
  options. Rounds of at most three questions.
- A question stands on its own: the user has not read the files. Name what
  is decided, on which concrete subject.
- Every question also offers "I don't know" (take the recommendation,
  record it in DECISIONS.md as `Type: assumption`) and "I need more details
  for this (separate session)", as two options, because they lead to
  different things. Where a menu has no room for both, keep "I don't know"
  and say in the question that "details" in the free text opens the
  session.
- A message the user writes instead of answering a menu answers only what
  it speaks about. Deal with it first; every question it does not mention
  is still open and is asked again afterwards, never taken as answered
  with its recommendation.
- Options the user did not pick are neither goals nor non-goals; the
  architecture must not rule them out.

## Clarification sessions

A long discussion would fill this session, so it runs in a session of its
own.

1. Note the question on disk, so it is not forgotten: before the approval
   in the draft of IDEA.md under "In clarification", afterwards under "Open
   decisions" in STATUS.md as `Q<n>` (`wcc next-id Q`) with the line
   `  - In clarification: decisions/<topic>.md`. Go on with the rest.
2. Start a session with `mcp__ccd_session__start_session` (Claude Code
   Desktop; load it with ToolSearch if it is only listed as deferred), with
   a fresh context and `use_worktree: false`, so it can write its result
   into this folder. The brief stands on its own: the question with its
   context, options and recommendation, why it matters for this project,
   the paths of the documents and the code it concerns, and the
   instruction: talk to the user in their language; present the options
   with their consequences for this project, look into the code and the
   documents where it helps, answer follow-up questions, decide nothing
   without the user. Once the user has decided, and not before, write the
   decision, the reasons and the rejected alternatives in English to
   `.project/decisions/<topic>.md`, change no other file, and tell the user
   in one line that they can return to this session.
3. If the session shows a card instead of starting, ask the user to start
   it. If no session tool is available, print the brief and ask the user to
   open a new session with it.

The result file is the signal that a clarification is finished, not a
message from that session, which does not arrive reliably. At every call
and after every round of questions, check the result files of the
questions in clarification; read one that exists, work the decision in and
remove the note. If the user says a discussion is over but the file is
missing, ask for the decision here.

## Handover

A long conversation makes every further turn expensive, because the whole
context is sent again. When the context reminder of this plugin names the
upper level, or the user asks for a fresh session:

1. Finish the current step and record it.
2. Write HANDOVER.md: the mode, the decision that is pending with its
   options, what the user said that is no decision yet, clarifications in
   flight, and what you were about to do next. Do not commit it. What
   the next session needs and what lies only in a scratch folder
   (`research/experiments/`, the scratchpad of this session) goes into a
   planning document before you hand over; the note never names such a
   file as the place of something, and never orders one deleted whose
   content is in no document yet.
3. Start a new session in this folder with `/wcc:project` as its first
   message (`mcp__ccd_session__start_session`, fresh context,
   `use_worktree: false`); without a session tool, ask the user to open one
   and type `/wcc:project`. A session you started reports to you whenever
   one of its turns ends, and each report would send this whole
   conversation again: detach it right away
   (`mcp__ccd_session_mgmt__detach_session`), so it stands on its own.
4. Tell the user, as the first paragraph of your message and not as one
   point among others: that this conversation has grown to about <size>
   tokens, that every further turn sends all of it again, that everything
   is written down, and what happens now (the new session opens by itself,
   or what they open and type). Then stop here.

Before entering Build, hand over first if the reminder has already named
the lower level: the session that coordinates a milestone is woken after
every phase and should be small. While it coordinates, nothing may stop
because nobody is there to open a session: `references/build.md` says how
it hands over then.

A session that starts from HANDOVER.md naming a running phase takes the
coordination over: it deletes the file, waits for that phase with `wcc
progress <id> --wait` as Build says, and starts none.

## Committing

If the project is a git repository, commit the documents a round changed,
staged by name, on the current branch, before the turn ends. HANDOVER.md
and FEEDBACK.md are never committed.
