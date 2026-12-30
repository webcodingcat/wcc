# wcc: where to change what

| Wish | Where |
|------|-------|
| Fixed conversation language | Best in your own `~/.claude/CLAUDE.md`. In the plugin: "Language" in `skills/project/SKILL.md` and "Language and documents" in `project-CLAUDE.md` |
| Different document language | The language rule in both skills and in `project-CLAUDE.md`, templates in `assets/`, return language in `agents/*.md`, and every key term (see "Language") |
| The loop, the modes, how questions are asked | `skills/project/SKILL.md` |
| Several projects worked on from one folder | `references/workspace.md`, `lib/wcc/workspace.py`, the templates `workspace-CLAUDE.md` and `workspace-WORKSPACE.md` |
| What happens when a phase needs another project | "Plans that cannot be finished" and `references/needs.md` in `skills/phase/`, "A phase needs another project" in `references/build.md` |
| How an existing repository is taken over | `references/adopt.md` |
| What Problem asks | `references/problem.md`, `assets/IDEA.md` |
| What the draft in Design shows; form of requirements, test levels, phases | `references/design.md`, `assets/REQUIREMENTS.md`, `assets/ROADMAP.md`, `agents/spec-reviewer.md` |
| Checks and approval | `references/elaboration.md`; the mechanical ones in `lib/wcc/check.py` |
| Machine checks | Step 1 of `references/prepare.md` |
| How a phase is started and reported | `references/build.md` |
| Rules while a phase is built (what is allowed, stop conditions) | "During a phase" in `project-CLAUDE.md`; "Plans that cannot be finished" in `skills/phase/SKILL.md` |
| What a phase assumes and what it leaves to the user | "Prepare" in `skills/phase/SKILL.md`, step 1 of `agents/planner.md` |
| Plans, tasks, waves, size limits | Step 2 of `agents/planner.md` |
| What a removed worktree takes along | "Checkout cleanup" in the project CLAUDE.md, written by step 5 of `references/prepare.md`; `run_cleanup` in `lib/wcc/worktree.py` |
| Where plans are built, how a checkout becomes runnable | `WORKTREES_DIR` in `lib/wcc/terms.py`, `lib/wcc/worktree.py`; step 8 of `skills/phase/SKILL.md`; steps 5 and 6 of `references/prepare.md`; per checkout `git config wcc.worktrees <path>` |
| The build of what users get as a check | The bullet on `Delivery build:` in step 5 of `references/prepare.md`; step 10 and "After the phase" of `skills/phase/SKILL.md` |
| The command the CI and the close both run | The bullets on `CI run:` and on the workflow in step 5 of `references/prepare.md`; step 10 and "After the phase" of `skills/phase/SKILL.md` |
| What a phase may change in the project CLAUDE.md | "Shared files and merges" and `Project rules:` in `skills/phase/SKILL.md`; "When a phase ends" in `references/build.md` |
| Which files count as changed by two plans | `overlap` in `lib/wcc/phases.py`; "Shared files and merges" in `skills/phase/SKILL.md`; the paragraph after step 6 of `agents/implementer.md` |
| What counts as left with the container service | `left_in_docker` in `lib/wcc/phases.py`; the bullet on "Checkout cleanup" in step 5 of `references/prepare.md` |
| How many files a folder holds, which file counts as large or long | `Folder limit:` in the project CLAUDE.md, agreed in "Architecture" of `references/design.md`; `LARGE_FILE_LINES`, `LONG_FILE_LINES` and `GENERATED` in `lib/wcc/structure.py`; step 2 of `agents/planner.md`; step 9 of `skills/phase/SKILL.md`; the line `Structure:` in "At the start of every call" of `skills/project/SKILL.md` |
| Which tests may fail while a phase is built | `open_tests` in `lib/wcc/check.py`; step 3 of `agents/implementer.md`; "Blocker" in `agents/code-reviewer.md`; step 9 of `skills/phase/SKILL.md` |
| What runs beside the verifier at the close and what waits for it | step 10 of `skills/phase/SKILL.md` |
| What `wcc run` says about files not committed | `state_of` and `report` in `lib/wcc/runs.py` |
| What a phase reports about its checks, how long it waits for the CI | "After the phase" and step 10 of `skills/phase/SKILL.md`; "When a phase ends" in `references/build.md` |
| When a plan counts as too long, what a long run is | `PLAN_MINUTES` in `lib/wcc/progress.py`, `LONG_RUN_SECONDS` and `ATTEMPTS` in `lib/wcc/runs.py`; per project `Plan limit:` in the project CLAUDE.md; "While a phase runs" in `references/build.md` |
| What a stop ends, what a removed phase takes along | `lib/wcc/phases.py` |
| When a phase counts as quiet | `QUIET_MINUTES`, `REPORT_MINUTES`, `CPU_SHARE` in `lib/wcc/progress.py`; per project `Quiet limit:` in the project CLAUDE.md, written by step 6 of `references/prepare.md` |
| Which decisions and experiments `wcc tidy` removes, from how many on `wcc status` says so, from which size a document counts as large | `decisions_to_go`, `experiments_to_go`, `DAYS`, `WORTH` and `LARGE_KB` in `lib/wcc/entries.py`; what the conversation offers then: step 5 of "At the start of every call" in `skills/project/SKILL.md`; which assumptions a phase records where: "Prepare" in `skills/phase/SKILL.md` |
| Length of "Current state" | `STATE_LINES_MAX` in `lib/wcc/terms.py` |
| Work on the development environment | `skills/phase/references/tooling.md`, "Development environment" in `references/change.md` |
| Number of agents at the same time | "four" in steps 7 and 8 and in "Prepare" of `skills/phase/SKILL.md` |
| How tests are planned and how many | Step 2 of `agents/planner.md` (test map), `agents/test-writer.md`, "Tests" in `project-CLAUDE.md` |
| End-to-end rules, what runs when | `skills/phase/references/e2e.md`, "Tests" in `project-CLAUDE.md` |
| What is asked before a check is planned | "A check" in `references/change.md`; the rule for `none` and for naming no tool in `references/design.md` |
| What may be in the product for the tests, how "every one of a kind" is tested | Step 2 of `agents/planner.md`, rules 7 and 8 of `agents/test-writer.md`, the blockers of `agents/code-reviewer.md`, "Tests" in `project-CLAUDE.md` |
| How a check is proven, what counts as green, who accepts a finding | Step 2 of `agents/planner.md` (rows for planted faults), step 4 of `agents/implementer.md`, the blockers of `agents/code-reviewer.md`, "After the phase" in `skills/phase/SKILL.md` |
| Stricter or looser reviews | `agents/code-reviewer.md`, `agents/verifier.md`, `agents/spec-reviewer.md` |
| What enters the backlog, how it is worked off | `skills/phase/references/backlog.md`, the reviewer and verifier, "Backlog" in `references/change.md`, template `BACKLOG.md` |
| Manual checks and findings | `references/check.md`, `skills/phase/references/feedback.md`, "Manual requirements" in `skills/phase/SKILL.md` |
| Open decisions | "Open decisions" in `skills/phase/SKILL.md` and in `references/change.md`, "Before the first phase" in `references/build.md`, template `STATUS.md` |
| Clarification sessions, handover | `skills/project/SKILL.md`; while a milestone is built, "Handing over while coordinating" in `references/build.md` and `HANDOVER_TEXT` in `lib/wcc/hooks.py`; in a workspace, "Handover" in `references/workspace.md` and the `WORKSPACE_…` texts there |
| When the context reminder speaks | `WARN_TOKENS` and `HANDOVER_TOKENS` in `lib/wcc/hooks.py`, or the environment variables `WCC_CONTEXT_WARN_TOKENS` and `WCC_CONTEXT_HANDOVER_TOKENS` |
| Status values and allowed changes | `lib/wcc/terms.py`, the status table above, `assets/STATUS.md` |
| How plans are implemented | `agents/implementer.md`; its prompt in step 8 of `skills/phase/SKILL.md` |
| Folder for the planning documents | "All planning documents live in …" in both skills, `project-CLAUDE.md`, the agents, `lib/wcc/terms.py`, README |
| Documentation of projects | The topic in `references/problem.md`, "Documentation" in the IDEA and SPEC templates, `DOC` in `REQUIREMENTS.md`, `agents/doc-writer.md`, `agents/verifier.md` |
| How a phase reaches its base branch, what its commit says | `take_over` in `lib/wcc/phases.py`; step 10 of `skills/phase/SKILL.md` |
| Branch and tag names | `skills/phase/SKILL.md`, `references/change.md`, `references/release.md` |
| Model of an agent | `model` in the header of `agents/*.md`; the model of a phase in "Starting a phase" of `references/build.md`; the stronger model for a failed plan in step 8 of `skills/phase/SKILL.md` |

Paths starting with `references/` or `assets/` are in `skills/project/`. A
rule that appears in several places is changed in all of them; the project
CLAUDE.md and the agents must agree.

