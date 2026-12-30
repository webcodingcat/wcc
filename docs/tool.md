# wcc: the commands of the tool

`wcc` reads and rewrites the planning documents where that is mechanical;
skills and agents call it instead of reading, counting or editing.

| Command | Does |
|---------|------|
| `wcc status` | in a workspace the projects, what is in flight and a waiting handover; in a project status, next phase, open checks and decisions, backlog per severity, how many entries `wcc tidy` could remove (from a hundred on), planning documents of 150 KB and more, waiting handover or feedback, older project version, worktrees not proven or left over, in a workspace what is in flight for this project and whether the next phase waits for another project |
| `wcc init` | creates the project CLAUDE.md and the first files in `.project/`; keeps what exists |
| `wcc set-status <VALUE>` | sets the first line of STATUS.md, only along the transitions in `terms.py`, and `DONE` only with no manual check open (`--force` otherwise) |
| `wcc next-id phase\|F\|B\|T\|N\|Q\|E` | next free number, counting the `Done:` lines; for experiments also the numbers `wcc tidy` removed |
| `wcc list decisions\|experiments\|architecture\|spec\|ui [word …]`, `wcc show <key> …` | the titles of the entries or sections, one line each, with words only those that hold them all; one entry in full: an experiment by its number, a requirement by its ID, a decision or a section of ARCHITECTURE.md, SPEC.md or UI-SPEC.md by words of its title |
| `wcc plan show <plan> [--reads]`, `wcc phase-show <id>` | the entry of a plan with the shared "Interfaces" and its rows of the test map, from a worktree too, with `--reads` also everything its `Reads:` line names, in full, and what was not found; the roadmap entry of a phase with its requirements and those of category `DOC` |
| `wcc tidy [--yes] [--names] [--days <n>]` | counts, and with `--yes` removes, the decisions of built phases with a low cost of change that do not name the user, the notes earlier upgrades left, and the experiments that are superseded, or confirmed, older than three days and named in no other document and no folder of an open phase |
| `wcc check` | every requirement of the milestone in one phase and one Coverage row, unique IDs, test levels, two to five success criteria, placeholders, replaced decisions still present; warns when "Current state" in STATUS.md has more than ten lines |
| `wcc tests <phase>` | looks for every test of TESTS.md in the code; a table whose fourth column is not the test is no part of the map, and a note behind the name of a test (in brackets, after a comma or semicolon) no part of the name |
| `wcc tests <phase> --open` | the tests that may still fail, because their plan is not ticked in PLAN.md: the rows of the map by plan, and what the open plans name under `Adjusts:` |
| `wcc phase-done <id>` | shrinks that roadmap entry to one line, marks Coverage; with `--did` sets "Last done" and "Next" in STATUS.md |
| `wcc insert-phase F\|B\|T\|N "<title>"` | inserts before the first phase not started |
| `wcc plan tick <plan>`, `wcc backlog drop "<text>"` | check marks, deleting an item |
| `wcc plan overlap <phase>` | the files more than one plan of the phase changes: those of two plan branches not merged yet, and those a plan changes that the phase's branch has changed since the plan began |
| `wcc folders [phase\|plan]` | the folders that hold more files than `Folder limit:` of the project CLAUDE.md allows, and the files of more than 1000 lines; with a phase, or a plan that is not merged yet, only the folders it put a file into, and the files of more than 400 lines it made longer. `wcc status` counts what the command without a phase names, in a line `Structure:`, where the project has a limit |
| `wcc phase-start <id>`, `wcc phase-stop <id>` | starts the `claude -p` process of a phase detached, its event stream going to `phases/run-<id>.jsonl`; stops it with what its agents started, its long runs and the containers of its plans' worktrees, and names what is left |
| `wcc phase-merge <id>` | puts a finished phase onto its base branch as one commit with its title, requirements and plans, says whether the content outside `.project/` is what the phase's branch held, and deletes the branch and those of the plans it holds; a plan branch with work the phase lacks stays and is named; on a conflict it leaves everything as it was |
| `wcc phase-drop <id> [--yes]` | says what a phase that is not merged has left in the checkout (worktrees, branches, phase folder, run files) and with `--yes` removes it; refuses a done phase; leaves the documents |
| `wcc run <plan> <name> -- <command>` | starts a long run detached with its output in `phases/<id>/logs/`, waits up to nine minutes and says how it ended or that it still runs; without a command waits again, `--stop` ends it; numbers the runs, names the commit a run began on, says for a run of the phase itself when files were not committed then, says when it was started outside the worktree of its plan, and counts the failed ones of more than ten minutes as repair attempts |
| `wcc worktree add\|remove <plan>`, `list`, `proven` | creates the worktree of a plan in `.claude/worktrees/` on its branch, copies `.env` into it and runs "Checkout setup" of the project CLAUDE.md; runs "Checkout cleanup" in it, removes it and its merged branch without force and says what is left (where the folder was deleted before, it runs no cleanup and says so); lists worktrees, leftover folders, and the Compose containers and images the worktrees left, also of a worktree that is gone; notes that the setup's trial run passed |
| `wcc workspace`, `wcc workspace init`, `wcc workspace tidy [--released <project>]` | the projects next to this one, each with state, next phase and repository, and what is in flight between them, each line with whether the phases it waits for are done in the other roadmap; marks the folder above projects as workspace; shortens the lines both projects have built to one per pair of projects saying what is used and not released, and with `--released` drops those that waited for that project |
| `wcc checkout-setup` | runs the "Checkout setup" commands in the main checkout |
| `wcc progress [id]` | what that process is doing: step, plans done, agents and background commands running with their last step, the long runs of each plan with how they ended, last activity; `--follow` stays and prints, `--wait` prints the same, names every ten minutes what still runs, and returns at the end with the result, stopping a process that lingers after it, when the phase shows no sign of work (stream, `logs/`, processor time) for the quiet limit, or, with the phase going on, when an agent works longer than the plan limit |
| `wcc hook <name>` | the hooks |

Every command reads the files when it runs, so it sees what another
session changed meanwhile.

