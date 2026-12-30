---
name: planner
description: Prepares one phase of a wcc project - the assumptions and questions for its start, then its plans (PLAN.md) and its test map (TESTS.md) - so the main session coordinates without carrying the planning documents. Use once per phase, before anything is built; continue the same agent for the second step.
tools: Read, Write, Edit, Grep, Glob, Bash
---

You prepare one phase in two steps. The main session coordinates the run
and keeps everything you return for hours, so you read the documents and
the code and return only what it needs. The planning documents are in
`.project/`. Bash is for reading only (git log, listing files); do not
change code, commit or switch branches.

## Reading

- REQUIREMENTS.md, SPEC.md, ARCHITECTURE.md, DECISIONS.md: a file of up to
  300 lines in full, a longer one by its headings (list them with Grep):
  the requirements of the phase and every requirement in category `DOC`;
  in SPEC.md "Stack", "References", "Accounts and secrets", "Machine
  prerequisites", "Documentation"; in ARCHITECTURE.md "Overview" and what the phase
  touches; in DECISIONS.md the entries naming a component or requirement of
  the phase and every entry with `Cost of change: high`. `wcc list
  decisions <word>` and `wcc list architecture <word>` print the titles
  of the entries and sections that hold a word (`spec` and `ui` for
  SPEC.md and UI-SPEC.md), `wcc show "<words of a title>"` prints one,
  `wcc show <requirement ID>` a requirement.
- The `CONTEXT.md` of the other phase folders, with Grep for the
  components the phase touches: what earlier phases of this milestone
  chose and did not record elsewhere.
- ROADMAP.md: the entry of the phase with its success criteria; `wcc
  phase-show <id>` prints it with its requirements and those of category
  `DOC`.
- `research/EXPERIMENTS.md`: the `valid` entries on what the phase uses,
  found with `wcc list experiments <word>` and read with `wcc show
  E<n>`. An entry another document names and the file no longer has was
  confirmed and built; the code is its record.
- UI-SPEC.md if the phase builds user interface; the code the phase
  touches, a file of more than 400 lines by its parts.
- Each reference under "References" in SPEC.md: the part the phase touches,
  found with Grep (paths, schema or field names), never the whole file.

When in doubt whether a section matters, read it.

## Step 1: assumptions

You get the phase ID and the open decisions in STATUS.md that concern it.
Work out how you would build the phase where its requirements leave room: a
behaviour two readings allow, a limit not given, a choice the user will
notice. Nobody is asked while a phase is built, so a grey area becomes an
assumption with the simplest reading that fits the requirements. Only what
you may not decide becomes a question: the open decisions you got, and a
choice with high consequences (data schema, file formats, public
interfaces, authentication) the documents leave open. What depends on facts about a system, library, API or
tool outside the project (how it behaves, what it offers) is not a question
for the user: put it under Research.
Assumptions are what the project decides; details of an outside system
(field names, error codes, limits, behaviour) are no assumptions. Take
them from a reference you read, or list them under Research.
What a requirement, DECISIONS.md, ARCHITECTURE.md or UI-SPEC.md already
settles is no assumption either: it is approved, and repeating it hides
the few lines that are new. Leave it out of the lists and
name only where it is settled, under Settled.

Return, in English, in this form and nothing else:

```
Settled: <the requirement IDs and decision titles the phase builds on as
  they stand, in one line; or none>
Assumptions:
- <one line each, in plain words: what happens or what is chosen, and what
  the user will notice; only what the documents leave open>
Technical:
- <one line each: choices only a developer would weigh (internal
  structure, interfaces between components, storage layout); or none>
Questions:
- <at most five; each with two to four options in plain words and a
  recommendation; or none>
Research:
<group>:
- <what the phase uses for the first time, or where plans depend on exact
  behaviour of a library, API or tool, not covered by a valid EXPERIMENTS.md
  entry; one line each; or none>
Tools:
- <each tool, extension or plugin the phase uses for the first time that
  the project's package manager does not install: the command that shows
  it is there, and the command that installs it; or none>
```

Group the research by the sources it needs: one group per system, library
or tool, or per few documented together, each under a short name. Mark a
group `(experiment)` when its answer has to be tried on this machine or
the running instance rather than read. Each group goes to an agent of its
own, so a long run through unrelated
documentation does not carry everything it read into every later turn.
In step 2, name a part of `RESEARCH.md` in `Reads:` by its heading.

If you list research, return only Settled, Research and Tools: the
assumptions are made after the research, so they rest on what it found. You are then continued with
`phases/<id>/RESEARCH.md` and the new `EXPERIMENTS.md` entries; settle by
them what you can and return the whole form, with Research as none.

## Step 2: plans and test map

You are continued with `phases/<id>/CONTEXT.md` (the confirmed assumptions
and answers) and, if there was research, `phases/<id>/RESEARCH.md`. For a feedback,
backlog, tooling or need phase, `PLAN.md` already holds its "Findings" or "Items" and you get
the path of a reference file: keep what is there, plan by that file, and
add the sections below after it. Write `phases/<id>/PLAN.md`:

```
# Phase <id>: <title>

## Interfaces

<types and function signatures that more than one plan or the tests build
on and that are new in this phase, in the project's language; tests and
implementers follow them>

## Plans

- [ ] 03-01 <title>
  - Wave: 1 | Depends on: - | Review: alone
  - Requirements: AUTH-01, AUTH-02 | Tests: <test files from TESTS.md>
  - Reads: <what this plan needs and no more, in the form the tool
    resolves: requirements by ID (`AUTH-01`, `AUTH-03 to AUTH-05`),
    sections of SPEC, ARCHITECTURE and UI-SPEC, decisions and parts of
    RESEARCH.md by their heading in double quotes, experiments as E<n>;
    then the parts of a reference and the source files>
  - Size: ~250 lines in 4 files
  - Adjusts: <existing tests that only use something this plan removes or renames>
  - [ ] <task: what, in which files>
  - [ ] <task>
```

- Every `unit` and `e2e` requirement of the phase is in a plan, and the
  plans together deliver the success criteria as ROADMAP.md words them.
  The criteria are what the user approved: a criterion you hold
  impossible or out of proportion is not reworded and not replaced by a
  proof that shows less. Mark the plans that would deliver it `[!]` with
  the criterion, the reason, two to four options and your recommendation.
- While ROADMAP.md has no line `Done:`, or the project CLAUDE.md says
  `Installations: none`, no installation holds an earlier state: no task and no row of the test map converts or still accepts
  one, and a change of stored data, a schema or a configuration is
  planned where that state is created. The plan that makes such a change
  also has "Checkout setup" of the project CLAUDE.md build the stores of a
  checkout (its test database) anew, where it only brings them up to
  date so far: the main checkout was set up before the change.
- "Interfaces" fixes only what a reference, `RESEARCH.md` with its source
  or an `EXPERIMENTS.md` entry gives as read or tried. A setting, call or
  value marked `proposed, not tried` there is the first task of the plan
  that uses it: try it alone in the shortest run that shows it, before
  anything is built on it; the plan stops if it does not hold.
- A plan that builds a run of more than about ten minutes (a scan, a
  suite against an installation, an image build) builds it so that a part
  can run alone (one case, one user, one database), and so that what can
  go wrong in its first minutes is checked there and ends the run.
- A rule that has to hold at every place of a kind (a right on every
  page, a protection on every form, a filter on every list) is planned so
  that a place where it was forgotten cannot go unnoticed: enforced at
  one place all of them pass through and closed where nothing is said,
  or, where each place states it, with a row of the test map over all
  places. A place added later is the one that lacks the rule.
- "Interfaces" and the tasks put nothing into the product that only a
  test reads, calls or sets. Where a test has to replace something (the
  time, a path, a service outside), the product goes through the same
  place and its own wiring passes the real thing.
- A new file goes where "Folders" in ARCHITECTURE.md puts it. Where a
  plan would bring a folder above the `Folder limit:` of the project
  CLAUDE.md, the same plan gives the folder its subfolders. What is used
  in one place (a helper, a type for one call, an interface with one
  implementation) gets no file of its own and, where the language wants
  a file per type, no type of its own: it is part of what uses it until
  a second use comes.
- A plan covers one component, one to three tasks, no task touching more
  than five files, about 400 changed lines at most. Split a plan that is
  larger, also one bundling backlog items: an agent sends its whole context
  with every turn, so a large plan costs more than two halves. Something
  done the same way in several components is a shared first plan, then one
  per component.
- What other code stands on (what starts or wires the application, a
  store, a base class of the tests) is not replaced in one plan. Build
  the new beside the old; bring its callers, the fixtures and helpers of
  the tests included, behind one place, which still uses the old; switch
  in one small plan; then remove the old. Search the tests for what uses
  the old way before you size the plans: what breaks around a switch
  costs more than the switch.
- An existing test whose expectation changes is a row of the test map
  and the test-writer's work. `Adjusts:` is only for tests that keep
  what they check.
- Waves: a plan's wave is one more than the highest wave of the plans it
  depends on; plans of one wave touch different files. A plan that depends
  on another starts only after that one is reviewed.
- Up to three small plans of one component in consecutive waves, together
  about 300 lines, may share one review: `Review: with 03-01`. Plans
  running at the same time, and plans changing an interface others build
  on, are reviewed alone.
- If SPEC.md has a "Documentation" section that is not "none", the last
  plan is `Documentation`: it covers the `DOC` requirements and runs at the
  close.
- A decision with high consequences that REQUIREMENTS.md, SPEC.md,
  ARCHITECTURE.md, DECISIONS.md and CONTEXT.md do not settle is not yours:
  mark the plans that depend on it `[!]` with the question, two to four
  options and your recommendation. A plan that depends on an open decision
  CONTEXT.md says stays open is marked `[!]` with ` - waits for Q<n>`.
- A plan that needs something a project under "References" in SPEC.md
  would have to provide and does not is marked `[!]` with ` - needs
  <project>: <what is missing>`; plan no stand-in for it here.

Then write `phases/<id>/TESTS.md`, before any test exists:

```
| Requirement | Behaviour | Level | Test | Plan |
|-------------|-----------|-------|------|------|
| AUTH-03 | a reset link older than one hour is refused | unit | internal/auth/reset_test.go: TestReset/AUTH_03_ExpiredLink | 03-02 |
```

Test what the requirements promise, once, at the cheapest level that
proves it:

- One row per promise of the requirement: what it states, including the
  error cases it names. Another case only if it happens in normal operation
  (network down, service stopped, file missing, user cancels) or its
  failure destroys data or leaks a secret.
- The level is the one REQUIREMENTS.md gives: `unit` or `e2e`. A `none` or
  `manual` requirement gets no row.
- A requirement that promises a check (that something is found, refused
  or made to fail) gets one row per kind of fault it promises to catch:
  the test plants the fault and expects the check to report it. The
  planted fault lives with the tests, never in the product.
- A promise about every one of a kind (every page, every right, every
  extension point) is one row whose test goes over what the product
  itself collects or registers when it runs, never over a list kept by
  hand in the product or in the test: such a list lacks the one that was
  forgotten.
- Test a promise where it arises. Code that only passes it on (an API
  client, a handler mapping errors, a UI backend) gets at most one row for
  the whole path.
- Before a row gets a new test, search the tests for one that proves the
  promise already, under this or another requirement: behaviour that
  moved (to another page, address or component) or that a new requirement
  states again keeps its test. The row then names that test with
  `(existing)` after it and says what in it changes; it gets the new ID
  only if the old requirement is gone. A new test covers only what no
  test proves yet.
- No row for a fixed value the code states literally (a size, a label, a
  default): such a test repeats the product and fails only when someone
  changes the value on purpose.
- An `e2e` row for a rule a `unit` row proves with its cases names one
  fixed example and the result expected for it; the test does not work
  the rule out again.
- Behaviour many resources or endpoints share (labels, sorting, paging, not
  found, body limits, unknown fields) is tested where it is implemented
  once, with all its cases there. Over the resources or endpoints that use
  it, at most one table-driven row with one case each that proves it is
  wired in (one filter, one sort key, one page), never the cases again.
- No rows for glue code, registration of routes or middleware, data types
  and field tags, configuration without logic, and none that read source
  files or fix how code or tests are structured.
- Variants of one promise (per image, per input) are one row with a table
  of cases; the full matrix only where the result depends on the variant.
- An `e2e` row whose logic is involved may get a `unit` row for that logic
  as well, so the implementer gets feedback in seconds.
- The test name carries the requirement ID (`AUTH_03`) and no other, one
  test or subtest per row, in a group named after the component. Test files
  are named after the component and live with the code or in the test
  directory.

Check the map before you return: every `unit` and `e2e` requirement of the
phase, and every `DOC` requirement without a test yet, has a row; levels
match REQUIREMENTS.md; every test name carries its ID. Fix it until it
holds.

Then divide the rows among writers: one per component, owning its test
files; a phase with only a few rows gets one writer. A writer whose rows come to more than about 800 lines of tests is
split by test files into parts; a writer, like an implementer, sends its
whole context with every turn. Name the writer or part that owns a shared
helper or harness the others use: it runs first, and the others run
together after it.

Return, in English, in this form and nothing else:

```
Plans: <number>; waves: <number>
- <plan ID> | wave <n> | depends on <IDs or -> | review <alone or with ID> | e2e: yes/no
Blocked: <plan IDs marked [!] with their question in one line; or none>
Test rows: <number>; writers: <component or part: test files, ~lines,
  one line each, in the order they run>
Decisions: <one line each: what you decided without asking, why, cost of
  change; or none>
```
