# Tooling phases

A tooling phase (`T<n>`) works on the development environment and not on
the product: the test suite takes too long, a check is flaky, the
containers of the tests leave files behind, the "Checkout setup" of the
project CLAUDE.md fails or is slow, the CI needs a cache. It covers no
requirement and changes nothing a user of the product sees.

1. `phases/T<n>/PLAN.md` already holds what to improve, under "Items",
   each with the value measured before where there is one (a duration, a
   failure rate, a size) and the command that measures it.
2. Plan one plan per item. The proof of an item is that the existing
   tests stay green with the same coverage, plus the same measurement
   afterwards; note both values under "Close" in `PLAN.md`. An item
   without a measurable value names what can be observed instead.
3. `TESTS.md` has rows only for new logic (a limiter, a fixture with
   state, a script the project keeps), which is tested like any code. No
   tests that read the test sources or fix how tests are structured.
   Where tests are restructured, `TESTS.md` lists for every requirement
   its test before and after, so the review sees that none was lost or
   weakened. Without rows, step 7 and `wcc tests` are skipped.
4. Product code is touched only where the environment needs it (a seam
   for a test clock, a configuration value); behaviour stays as it is. An
   item that needs more is a wish: mark its plan `[!]` with ` - wish` and
   write it under "Open decisions".
5. What changes how a checkout is made runnable goes into "Checkout
   setup" of the project CLAUDE.md, what changes a check command into
   "Build and test commands" there, in the same phase.
6. Implement, review and close like any phase. There is no documentation
   plan unless the developer documentation under "Documentation" in
   SPEC.md describes what changed. A milestone tag stays where it is.
