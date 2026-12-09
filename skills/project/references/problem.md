# Problem: work out the idea and write IDEA.md

IDEA.md is the user's document. It holds the what and the why, never the
how. It is the only source for goals and non-goals; later documents refer
to it.

## Scaffold

If these files do not exist yet, create them from `../assets/`:

- `CLAUDE.md` in the project root from `project-CLAUDE.md`. If the project
  already has a CLAUDE.md, append the template content under a heading
  `## wcc rules`. Set the line `wcc version:` to the output of
  `wcc version`.
- `.project/DECISIONS.md`, `.project/BACKLOG.md`, `.project/STATUS.md` from
  the matching templates, and an empty `.project/decisions/` folder.

STATUS.md starts as `STATUS: IDEA`. If `decisions/prototype-learnings.md`
exists, read it first and do not ask again what it answers.

If STATUS.md already says `IDEA`, an earlier conversation was interrupted:
read the draft of IDEA.md and `decisions/` and continue with what is
missing instead of starting over.

## The conversation

The user is here, so asking is cheap; the limit is on the kind of
question, not the number. Ask only what the user can answer, and decide
technical details yourself later. Ask a further question only if different
answers would lead to a different scope or a different architecture. Before
you ask, look at what the folder already holds (notes, an existing
repository, a reference the user named) and look up what can be looked up.

Do not only collect answers. Say how you understand the problem, where you
see a gap or a contradiction, and what else the idea could be; the user
decides, and what they did not pick goes under "Possible later".

Each of these ends up answered or marked as an assumption:

- Problem: what is missing or annoying today
- Goals
- Scope of the first version
- Target vision: where the project is supposed to grow. Ask this
  explicitly, once.
- Non-goals
- Constraints, including exactly one question about stack or tool
  requirements. If the user wants to discuss the stack, that runs as a
  clarification session.
- What the project has to match or work with: an existing API, a file
  format, client tools that must keep working, the real environment it
  runs and is tested on.
- Who uses it and how: the user alone, a group, the public, other
  programs; ask for one typical use.
- Success criterion: how the user notices that the first version is done.
  It must be checkable.
- Documentation, once for end users and once for developers: who has to
  use or work on the result without asking, and in which form they get
  documentation (README, guide, reference, help inside the program, or
  none). Recommend what fits who uses it. Ask this also for small projects:
  the answer decides whether every phase writes documentation, and
  documentation added later has to describe everything at once.
- Repository and publication: where the code lives (only on this machine,
  a private repository on a host such as GitHub or GitLab, or a public
  open-source project, then with its licence), and whether versions are
  published (release artifacts, a package registry, a deployment, or not
  at all). A host brings a CI from the first phase on, so problems a fresh
  machine shows come up early, not at the end of a milestone.
- Project name: ask last, when the idea is clear. Offer two or three short
  names derived from the idea, each with the slug it would get as folder
  and package name, and mark one as your recommendation; if the folder name
  already looks like a deliberate name, recommend it. Always offer "Keep a
  working title, decide later"; then the heading of IDEA.md becomes
  `# IDEA: <working title> (working title)`, which the setup looks for. Do
  not check domains or package registries unless the user asks.

Write the draft of IDEA.md from `../assets/IDEA.md` after the first round
and keep it current, about one page.

## A prototype for what nobody has seen

Some questions cannot be answered about something the user has never seen,
most often the rules or the feel of a game or an interface. Then offer a
throwaway prototype:

- Build it in the folder `prototype/` in the project root and nowhere
  else, aimed at something the user can try within one to two hours of
  work, on whatever stack gets to a runnable result fastest. No planning
  documents, tests, reviews or architecture; the stack says nothing about
  the real project.
- Tell the user how to start it and what to try. Afterwards ask what must
  stay exactly like this, what felt wrong and what was missing, and write
  the answers to `decisions/prototype-learnings.md`.
- Ask whether `prototype/` can be deleted. Never copy code from it into
  the project, even if it is kept.

## Before leaving Problem

1. Show the user the list of everything you assumed or would decide
   yourself that affects what they will experience: "This is how I would
   decide. Object where needed." End the turn with the list. A correction
   to one item confirms none of the others, and the user may have more:
   work it in, then show the whole list again as it stands now, with the
   changed lines marked, so the user reads one current list instead of
   scrolling back, and end the turn asking whether it fits now. Only an answer that the list fits confirms it.
   Then record the confirmed assumptions in DECISIONS.md with `Type:
   assumption`.
2. IDEA.md is complete when every section of the template has an answer or
   a marked assumption, no question is in clarification any more, and the
   success criterion is checkable.
3. Run the `idea-gap-checker` agent on IDEA.md, once. It returns the
   points it had to guess. Take those that affect scope or architecture
   back to the user as questions and update IDEA.md; the rest is left for
   Design.
4. `wcc set-status IDEA_DONE`, and go on to Design in the same session.

If the user chose a name and the folder name is not its slug, recommend
renaming the folder now, before Design: until the setup nothing depends on
the path, and later a rename drags real work with it. You cannot rename
the folder yourself, because this session runs inside it, so give the
steps: close this session, rename the folder to the slug, open a new
session there and type `/wcc:project`. The history of this session stays
with the old path; the documents do not need it.
