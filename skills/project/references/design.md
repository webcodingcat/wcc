# Design: agree on what is built and how it is tested

REQUIREMENTS.md, SPEC.md, ARCHITECTURE.md and ROADMAP.md are Claude's
documents. The user does not read them; they decide on the draft you
present here, and the documents are finished from it in Elaboration. So
the draft holds everything the user would object to, in their terms.

## Before the draft

Read IDEA.md and everything in `decisions/`. A decision recorded there, for
example from a stack discussion, is binding; so are the constraints in
IDEA.md.

Choose the stack yourself otherwise. Weigh, in this order: fits the
problem, the user can maintain it, simplicity, mature tooling for automated
tests. Do not choose from memory. Give the candidates to the `researcher`
agent, by name and without a version, since a version you name is one from
memory: the newest stable version of each, whether they are maintained,
whether the parts work together in these versions, known pitfalls for this
use, and how projects of this kind are usually structured and tested with
them. The version in SPEC.md is the newest stable one the researcher
reports; for a tool with long-term-support lines, the newest such line.
Take an older one only where a part of the stack does not support the
newest yet, and name that part with the version.

Tell the user in one line that the research runs and what it looks up, and
wait for it: the draft the user decides on already holds its result.

## The draft

Present it in one message, short enough to read in two minutes, and end
the turn with it:

- the stack, with one line of reasoning and the alternative you rejected
- the components, one line each, and how the target vision is added later
- the requirements, grouped by category, one line each in the user's
  words, each with how it is checked and what that costs:
  - `e2e`: something about the real environment or the user's browser (a
    machine boots, a firewall blocks, a page shows a result). Minutes per
    run.
  - `unit`: logic, validation, mapping, formats. Seconds.
  - `none`: wiring, registration, configuration or data types that the
    tests of the behaviour around them cover. No test of its own. Never
    for a requirement that promises that something is found, refused or
    made to fail (a check, a gate, a limit): that is behaviour, and with
    `none` only whoever builds it would show that it works. It is `unit`
    or `e2e`, proven by a fault planted for each kind it promises to
    catch.
  - `manual`: only what no test can judge (a look, a feel); the user checks
    it at the end of the milestone.
  Choose the cheapest level that proves the promise. For a large project,
  show the categories with their counts and list in full only the `e2e`,
  `none` and `manual` requirements: there a wrong level costs time or
  safety.
- the phases of the first milestone, each with what the user can observe
  when it is done
- what the user has to provide: accounts, keys, tools, elevated rights
- what the project uses of another project or system that this one does
  not promise to those who build on it (its documentation for them does
  not name it, or names it as internal): each such use in one line, with
  what happens when it changes there, and one question for all of them:
  use it at the project's own risk, or have it promised there, which is a
  change of that project. "Works without a change there" is said only of
  what is promised.
- the decisions with high consequences (data schema, file and save
  formats, public URLs and API shapes, authentication), each as a
  question if a real alternative exists

Then discuss. The user's objections are the point of this mode: a
requirement that is missing, one that is not what they meant, a test level
that is too costly or too weak, a phase order that delivers the wrong thing
first, a way of building that is more complicated than it has to be. Take
each as it is, say what it changes, and update the draft. When an objection
shows that a way you called costly is simple after all, say so. An
objection about what the project is for leads back to Problem.

Keep the draft on disk while you discuss: write REQUIREMENTS.md and
ROADMAP.md in their real form from the first draft on (rules below), and
the stack and components as far as they are settled into SPEC.md and
ARCHITECTURE.md. Record every answer in DECISIONS.md.

An objection says nothing about the rest of the draft, and the user may
have more: after working the objections of a turn in, show the whole
draft again as it stands now, in the same form, with what changed marked,
so the user reads one current draft instead of scrolling back, and end the
turn asking whether it fits now. Only the user's answer that the draft
fits ends the discussion; start no feasibility check or review before it.
Then go on to Elaboration in the same session. The status stays `IDEA_DONE` until the documents are finished and
checked there.

## Rules for the documents

Use the templates in `../assets/`.

**Requirements**

- A requirement is one checkable capability in one line, with the number
  of its goal in IDEA.md: "user can reset the password with a link from an
  email", not a feature with a list of details. A feature with several
  promises becomes several requirements. IDs are a category prefix and a
  number (`AUTH-01`), grouped by category, never changed or reused.
- A requirement says what holds, not which tool shows it: "no address
  answers without a login", not "a scanner attacks the installation". The
  tool is a choice of the stack or of the phase, and a requirement that
  names it is fulfilled by running the tool, whatever the tool looked at.
- Before the first release (ROADMAP.md has no line `Done:`, or the
  project CLAUDE.md says `Installations: none`) no
  requirement promises what an update does with an earlier state: no
  installation holds one. For the same reason none says that something
  the project had before is gone (a page, a switch, a right, a menu
  entry): a requirement says what holds now, and what was dropped is a
  decision in DECISIONS.md. A sentence that something is refused, closed
  or not shown to someone protects something and stays.
- Every requirement of the milestone states its test level.
- Detail the first milestone. What the target vision will need goes under
  "Later" without a level; what is excluded under "Out of scope" with the
  reason.
- Behaviour many parts share (paging, filters, an error format) is one
  requirement, not one per part.

**Roadmap**

- A milestone is a version of the project; a phase is a slice of it that
  runs and can be checked. Plan milestone 1 in phases; list the target
  vision only roughly under "Later".
- Every phase delivers something that runs and can be checked, names the
  requirements it covers and what it depends on, and has two to five
  success criteria: results the user can observe when it is done ("a new
  user can sign up and log in"), not tasks.
- Phase 01 is a walking skeleton including the test harness against the
  real environment (real hypervisor, real browser, real database). The
  bare project scaffold is not part of it; the setup creates that.
- Every requirement of milestone 1 except those of category `DOC` is
  covered by exactly one phase; fill "Coverage" in REQUIREMENTS.md.

**Architecture**

- Design interfaces and structure for the whole target vision. For every
  item of it write one or two sentences on how it will be added later
  without changing the core. If the honest answer is "the core has to be
  rebuilt", the design is wrong: fix it now.
- Do not rule out anything listed under "Possible later".
- Describe the interfaces between components precisely enough that
  components can be built in parallel.
- Lay out the folders under "Folders": the top folders of the code with
  what belongs into each, and how a topic is divided once it grows.
  Propose how many files a folder holds at most, about 12 unless the
  language or the framework suggests another number, and write the
  agreed one as a line `- Folder limit: <n> files` into "During a phase"
  of the project CLAUDE.md. Nobody sees a folder fill up plan by plan, so
  the tool counts at every close.
- Keep what decides and computes apart from what shows and reads input, so
  it can be tested without a screen, a browser or the real environment.
- Settle every decision with high consequences now, with the user. During
  Build nobody is there to take them, and a phase that meets an open one
  has to wait. Record each in DECISIONS.md with `Cost of change: high`.
- If the project has a user interface, also write UI-SPEC.md. Agents that
  build screens in parallel each invent their own look unless the
  decisions are fixed beforehand. Keep it as short as the interface is
  small; decide what the user did not specify and record it as an
  assumption.

**Spec**

- Name the project's identifiers in code under "Stack": module or package
  name. Every phase uses them, so a later change touches every file.
- List under "References" every external description the project must
  match (an API it re-implements, a file format, a protocol), with where
  its copy is read and its version. Planning and research read the part of
  a phase there; field names, codes and limits from memory are often
  wrong.
- List under "Accounts and secrets" every account and credential the
  project needs, each with where it comes from: an environment variable by
  name, or the existing login of a tool the user already uses (the active
  or a named context of a cloud CLI, `gh auth`), which needs no second
  copy of the secret. Such a credential is used by letting the tool make
  the call, also to another endpoint of the same provider; it is read out
  of the tool only for a program that cannot use the tool, and only inside
  that one command. This includes the access agents need to run examples
  or checks against a running instance of the project: agents never create
  accounts or credentials themselves. If the project itself issues that
  access, mark the entry optional until the phase that builds it.
- Fill "Repository" from "Repository and publication" in IDEA.md: host and
  URL, the tool that reaches it, the licence and what the CI runs. A CI on
  a hosted runner runs the fast commands; end-to-end tests that need the
  real environment stay local. A project only on this machine gets `none`.
- Fill "Release" when IDEA.md or the stack says how the project is
  published; otherwise write `none`. What the release needs beyond the CI
  (a release workflow, packaging) is a phase like any other. A requirement
  promises what that phase builds, never that a version is published: the
  release happens only after the milestone is done, so no phase could
  prove it; the line "Done when" under "Release" does.
- Derive "Documentation" from IDEA.md: one entry `D<n>` per document with
  path, audience and content, kept apart from `.project/`. Its
  requirements go into category `DOC`: what a test can check where
  possible (every command, endpoint or setting is described; every example
  runs; every link resolves), `manual` only for readability, phrased
  against what is built, so they hold at the close of every phase. A
  documentation tool is part of the stack. If IDEA.md says "none" for
  both, write "none" and the reason.
- State under "Machine prerequisites" whether build, tests or operation
  need administrator or root rights, and for what. Avoid the need where
  the design allows it: a run with elevated rights gives every agent those
  rights.
