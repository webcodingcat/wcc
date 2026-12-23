# Need phases

A need phase (`N<n>`) builds what another project needs from this one: a
phase there found that this project lacks something and could not go on.
Nobody was asked, and the other phase waits.

1. `phases/N<n>/PLAN.md` already holds the needs under "Items", each in
   the words of the project that asked, with that project and its plan.
2. Sort each item by what it does to this project:
   - **It adds**: a new interface, hook, field, event, option; nothing
     that exists changes its behaviour, and nothing in IDEA.md or
     "Out of scope" in REQUIREMENTS.md speaks against it. Write it as a
     requirement with a new ID and its test level under the current
     milestone in REQUIREMENTS.md, with a row in "Coverage" for this
     phase, and record it in DECISIONS.md with `Type: assumption`, the
     project that asked, and the cost of taking it back. Then it is
     planned and built like any requirement.
   - **It changes or replaces** something that exists, or runs against a
     goal, a non-goal or a decision: that is the user's. Write it under
     "Open decisions" with the project that asked, and mark its plan `[!]`
     with ` - waits for Q<n>`. The other items are built.
3. What is added is the smallest thing that serves the need and fits
   ARCHITECTURE.md; describe it there, because the other project builds
   on it. The documentation plan covers it where the developer
   documentation describes such interfaces.
4. Implement, review and close like any phase. `Built:` in the result
   says for each item what the other project can use now and how it is
   named, or that it waits for a decision.
