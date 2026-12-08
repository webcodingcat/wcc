# Idea: one planning skill as an event loop

Status: noted on 2026-12-08, not decided, not built. If it is built, it
goes on a branch of its own.

## Origin

A colleague builds spec-based work with Claude through a single skill
instead of several skills run from top to bottom. wcc today separates
`/wcc:idea`, `/wcc:spec`, `/wcc:change` and the "Discuss" step of
`/wcc:phase`; going back to an earlier step means switching skills.

## How the colleague's skill works

- **Research first.** Claude looks up everything it can find out itself
  before it asks the user anything it could answer on its own, and records
  what the user says.
- **Three modes**, with open transitions; Claude may jump between them as
  the conversation needs:
  - **Problem**: work out the idea together, throw in ideas, examine
    points, suggest creative solutions.
  - **Design**: present a high-level design and discuss it. In spec-based
    work this is mostly what goes into the specs and what the test for each
    spec element looks like; sometimes also the technical implementation,
    when Claude finds a way cumbersome and the user proposes a simpler one.
  - **Elaboration**: Claude writes the finished plan from what was
    discussed and, in spec-based work, presents the specs it will
    implement.
- **Jumping back.** A typical move: in Design the user says "this is far
  too complicated, can't we do X instead and be done in two lines?", and
  Claude goes back to Problem to talk about what the feature is really for.

## Where it helps

The colleague rarely loops at work, because the problem is usually settled
with the customer in the ticket. For their own projects the free loop is
what makes it valuable.

## Open questions for wcc

- Which of today's skills the loop would replace: `/wcc:idea` and
  `/wcc:spec` only, or also `/wcc:change` and "Discuss" in `/wcc:phase`.
- How the fixed stop before anything is built (the approval after the
  spec) fits into open transitions.
- How state is kept in files when the modes have no fixed order, so a
  session can be interrupted and resumed.
