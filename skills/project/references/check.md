# Check: manual checks and what the user noticed

The user is here now; the run that fixes a finding later is not watched. So
ask what you need, and record each finding so completely that the run can
act on it without asking.

## 1. Read

Read STATUS.md, ROADMAP.md, UI-SPEC.md if it exists, and the folder of the
current phase in `phases/`. Read REQUIREMENTS.md, SPEC.md and ARCHITECTURE.md by
their headings if they have more than 300 lines.

If the status is earlier than `READY`, nothing is built yet: what the user
says is about the idea or the design, so go to Problem, Design or
Elaboration.

If a phase is being built right now (this session started it in Build, or
the status is `IN_PROGRESS` and the user says a run is going), findings go
to the queue (step 5).

## 2. Guided checks

Walk through the open manual checks one at a time: those of a phase
waiting in `MANUAL_CHECK` first, then the others under "Open manual checks"
in STATUS.md, each with its guide from `phases/<id>/CHECKS.md`. If no
check is open, say so and that the user can say what they noticed at any
time.

For each check:

1. Prepare what you can, so the user only judges what needs a human: start
   the program with the command of the project CLAUDE.md, create the data
   or state the setup names, open the page. Say what you prepared. Do what
   needs no decision and changes nothing outside the project; leave the
   rest to the user with the exact step.
2. Show the steps and what should happen, briefly: "This is what should
   happen. Does it?" If the next check shares the setup, say so in one line.
3. Take the answer in the user's words:
   - "fits", "yes", "ok" or nothing: fits.
   - a description of what is different: a finding (step 3).
   - "skip": stays open.
   - "not now, because ...": stays open, with the reason as a note in
     `CHECKS.md`.
   - "would be nice if ...": a wish (step 3).
4. Record the result right away (step 5), so a session that ends early
   loses nothing, and go on to the next check.

A phase that changed start-up, migration or seed code gets one extra
check first: stop everything, start from scratch, see that it comes up and
shows real data.

After the last check, sort the findings collected on the way (step 4).

## 3. Understand a finding

Split a report into findings, one per problem. For each:

- what the user did, what happened, what they expected
- which requirement it concerns (`AUTH-03`), if any; a check that does
  not fit is a finding on its requirement
- screenshots and other images: the run cannot see them, so describe in
  words everything that matters (the screen, the element, what is wrong,
  any text shown). An image file on disk is also copied to
  `phases/F<n>/feedback/<short-name>.<ext>` once the `F` phase is known.

Look at the code and REQUIREMENTS.md to locate the cause; run the program or a test
if that settles it quickly. Fix nothing here: fixes are built test-first by
the run. If the description is not enough to reproduce the problem, ask, all
missing points in one question.

## 4. Sort and confirm

- **check ok**: an open check fits.
- **bug**: the project does not do what REQUIREMENTS.md or UI-SPEC.md says, or is
  plainly broken (a crash, lost data, an error the user cannot get past).
- **minor**: within the requirements, cosmetic or nice to have.
- **wish**: something about what is built that the requirements or
  UI-SPEC.md do not say or say differently. A new feature that does not
  concern what is built is no finding: it is a change
  (`change.md`); go on with it there.

Present all findings as one question, one line each with class, reason and
destination, and let the user correct them. A finding about what a phase
waiting in `MANUAL_CHECK` built goes into that phase, whatever its class;
offer the feedback phase or the backlog for its minor findings as
alternatives. Otherwise a minor finding is parked in the backlog; offer
once, for all of them, to fix chosen ones **soon** in the feedback phase
instead.

## 5. Record

If a run is going, write the confirmed findings to FEEDBACK.md (step 6) and
touch nothing else; the next phase records them at its start. A wish then
waits there too; the next phase puts it under "Open decisions", and the
user answers it as `change.md` says.
Otherwise record directly:

- **check ok**: `Result: fits` in its `CHECKS.md`, and remove its line from
  "Open manual checks".
- **finding about what a phase waiting in `MANUAL_CHECK` built**: add it
  to `phases/<id>/PLAN.md` under "Findings from manual testing" as
  `- <bug|minor|change> (<date>, check): <the finding>`, with the
  details named for an `F` phase below; a wish is worked into the documents
  first (below) and entered as `change`, naming the sections it changed. If
  it concerns a check, set `Result: does not fit, see plan` in `CHECKS.md`.
  Build then builds it on that branch, and the check is asked again.
- **other bugs, and minor findings wanted soon**: an `F` entry in
  ROADMAP.md. Add to an unchecked `F` phase whose `PLAN.md` has no plans yet;
  otherwise `wcc insert-phase F "Feedback fixes"` inserts one before the
  first phase of the current milestone that has not started and prints its
  ID. Write each finding into
  `phases/F<n>/PLAN.md` under "Findings", marked `bug` or `minor`, with
  what the user did, what happened, what the requirement expects, its ID,
  the description of any image and the path of any copied file. If the status
  is `DONE`, `wcc set-status READY`.
- **other minor findings**: BACKLOG.md, `- [ ] minor: <component>: <what
  is wrong> (source: feedback)`. The backlog is a parking lot; the
  user takes items in as `change.md` says.
- **wish**: work it into the documents by steps 2 to 5 of `change.md`, asking what the user has to decide,
  then record where it is built: in the waiting phase as above, otherwise
  as step 4 there schedules it. If the user wants to decide later, add it
  to "Open decisions" in STATUS.md in the form the phase skill gives, with
  source `feedback`.

## 6. The queue

FEEDBACK.md exists only while findings wait for a running phase.
Create it if it is missing:

```
# FEEDBACK

Findings from manual testing, already sorted with the user while a
phase was running. The next phase records them at its start and then deletes this file.

- <class>: <the finding, written as in section 5>
```

One line per finding (with indented details), in English, with its class
(`check ok`, `bug`, `minor`, `minor, soon`, `wish`) and, for a check, its ID.
Do not commit it.

## 7. Report

In at most five lines: which checks fit and which stay open, where each
finding went, and what comes next: Build if something waits to be
built (offer to go on with it); nothing if a phase is running, which picks
the findings up by itself.
