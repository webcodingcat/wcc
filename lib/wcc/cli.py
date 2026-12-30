"""Command line of `wcc`."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import List, Optional

from . import check, docs, entries, hooks, phases, progress, runs, structure, terms, workspace, worktree


def plugin_version() -> Optional[str]:
    manifest = Path(__file__).resolve().parents[2] / ".claude-plugin" / "plugin.json"
    try:
        return json.loads(manifest.read_text(encoding="utf-8")).get("version")
    except (OSError, ValueError):
        return None


def project_version(pdir: Path) -> Optional[str]:
    path = pdir.parent / "CLAUDE.md"
    if not path.exists():
        return None
    m = re.search(rf"{re.escape(terms.VERSION_KEY)}\s*([0-9][0-9.]*)", docs.read(path))
    return m.group(1) if m else None


def _version_tuple(version: str) -> tuple:
    return tuple(int(part) for part in version.split(".") if part.isdigit())


def cmd_status(args: argparse.Namespace) -> int:
    try:
        pdir = docs.project_dir(args.project)
    except docs.WccError:
        folder = workspace.find(args.project)
        if folder:
            print("STATUS: workspace")
            print("\n".join(workspace.overview(folder)))
            if (folder / terms.HANDOVER_FILE).exists():
                print(f"Handover: {terms.HANDOVER_FILE} waits in the workspace folder; read it, work it in and delete it")
            return 0
        print("STATUS: none (no .project/ folder: nothing started yet)")
        below = workspace.projects(workspace._base(args.project))
        if below:
            print(f"Projects in subfolders: {', '.join(p.name for p in below)} (no workspace set up here)")
        return 0
    status = docs.status_value(pdir)
    print(f"{terms.STATUS_PREFIX} {status}")

    installed, written = plugin_version(), project_version(pdir)
    if installed and written and _version_tuple(written) < _version_tuple(installed):
        print(f"Upgrade: project files are from wcc {written}, installed is {installed}")

    # "Next" of STATUS.md is from the last close; the roadmap may have been
    # reordered since, so with a roadmap only its next phase is named.
    has_roadmap = (pdir / "ROADMAP.md").exists()
    for name in ("Milestone", "Base branch", "Last done") + (() if has_roadmap else ("Next",)):
        value = docs.status_field(pdir, name)
        if value:
            print(f"{name}: {value}")

    nxt = None
    if has_roadmap:
        roadmap = docs.load_roadmap(pdir)
        current = roadmap.current_milestone()
        own = [p for p in roadmap.phases if p.milestone == current]
        nxt = roadmap.next_phase()
        left = sum(1 for p in own if not p.done)
        if nxt:
            waits = " (waits for a decision)" if nxt.mark == "!" else ""
            started = " (started)" if (pdir / "phases" / nxt.id / "PLAN.md").exists() else ""
            print(f"Next phase: {nxt.id} {nxt.title}{waits}{started}; {left} of {len(own)} open in milestone {current}")
        elif current is not None:
            print(f"Next phase: none; all phases of milestone {current} are done")

    checks = docs.status_list(pdir, terms.OPEN_CHECKS_HEADING)
    decisions = docs.status_list(pdir, terms.OPEN_DECISIONS_HEADING)
    print(f"Open manual checks: {len(checks)}")
    ids = [m.group(0) for m in (re.match(r"Q\d+", d) for d in decisions) if m]
    print(f"Open decisions: {len(decisions)}" + (f" ({', '.join(ids)})" if ids else ""))
    counts = Counter(item[2] for item in docs.backlog_items(pdir))
    backlog = ", ".join(f"{counts[s]} {s}" for s in terms.SEVERITIES if counts[s])
    print(f"Backlog: {backlog or 'empty'}")
    if worktree.proven(pdir.parent) is False and docs.status_value(pdir) in ("READY", "IN_PROGRESS", "BLOCKED"):
        print("Worktrees: not proven in this checkout (the trial run of the setup)")
    left = worktree.leftovers(pdir.parent)
    if left:
        names = ", ".join(p.name for p in left[:6]) + (", ..." if len(left) > 6 else "")
        print(f"Worktrees left over: {len(left)} in {left[0].parent} ({names}); `wcc worktree list` names them")
    folder = workspace.find(str(pdir.parent))
    if folder:
        others = [p.name for p in workspace.projects(folder) if p.path.resolve() != pdir.parent.resolve()]
        print(f"Workspace: {folder} (with {', '.join(others) or 'no other project'}); `wcc workspace` lists it")
        for line in workspace.flight_lines(folder, pdir.parent.name):
            print(f"In flight: {line}")
        if nxt:
            for what in workspace.waiting(folder, pdir.parent.name, nxt.id, nxt.requirements):
                print(f"Next phase waits: {nxt.id} for {what}, open there")
    gone = entries.tidy_count(pdir)
    if sum(gone) >= entries.WORTH:
        print(f"Tidy: {gone[0]} decisions and {gone[1]} experiments of built phases can go; `wcc tidy` says which")
    layout = structure.summary(pdir)
    if layout:
        print(f"{terms.STRUCTURE_KEY} {layout}")
    big = entries.large(pdir)
    if big:
        print(f"Large: {', '.join(big)}")
    if (pdir / terms.FEEDBACK_FILE).exists():
        print(f"Feedback: {terms.FEEDBACK_FILE} waits for the next phase")
    if (pdir / terms.HANDOVER_FILE).exists():
        print(f"Handover: {terms.HANDOVER_FILE} waits; read it, work it in and delete it")
    return 0


def cmd_set_status(args: argparse.Namespace) -> int:
    pdir = docs.project_dir(args.project)
    old = docs.set_status(pdir, args.value, args.force)
    print(f"{terms.STATUS_PREFIX} {old} -> {args.value}")
    return 0


def cmd_next_id(args: argparse.Namespace) -> int:
    pdir = docs.project_dir(args.project)
    print(entries.next_experiment(pdir) if args.kind == "E" else docs.next_id(pdir, args.kind))
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    for line in entries.listing(docs.project_dir(args.project), args.kind, args.words):
        print(line)
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    pdir = docs.project_dir(args.project)
    print("\n".join(entries.show(pdir, key) for key in args.keys), end="")
    return 0


def cmd_plan_show(args: argparse.Namespace) -> int:
    print(entries.plan(docs.project_dir(args.project), args.plan, args.reads), end="")
    return 0


def cmd_plan_overlap(args: argparse.Namespace) -> int:
    print("\n".join(phases.overlap(docs.project_dir(args.project), args.phase)))
    return 0


def cmd_folders(args: argparse.Namespace) -> int:
    print("\n".join(structure.report(docs.project_dir(args.project), args.phase)))
    return 0


def cmd_phase_show(args: argparse.Namespace) -> int:
    print(entries.phase(docs.project_dir(args.project), args.id), end="")
    return 0


def cmd_tidy(args: argparse.Namespace) -> int:
    for line in entries.tidy(docs.project_dir(args.project), args.yes, args.days, args.names):
        print(line)
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    errors, warnings = check.check_documents(docs.project_dir(args.project))
    for line in errors:
        print(f"ERROR {line}")
    for line in warnings:
        print(f"WARN  {line}")
    print(f"{len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


def cmd_tests(args: argparse.Namespace) -> int:
    pdir = docs.project_dir(args.project)
    home = runs.home(pdir)  # the phase folder lies in the main checkout only
    if args.open:
        waiting = check.open_tests(home, args.phase)
        print("\n".join(waiting) if waiting else f"no test of phase {args.phase} waits for an open plan")
        return 0
    rows, missing = check.check_tests(pdir, args.phase, home)
    for line in missing:
        print(f"MISSING {line}")
    print(f"{rows} rows, {len(missing)} without a test")
    return 1 if missing or not rows else 0


def cmd_phase_done(args: argparse.Namespace) -> int:
    print(docs.phase_done(docs.project_dir(args.project), args.phase, args.text, args.did))
    return 0


def cmd_insert_phase(args: argparse.Namespace) -> int:
    print(docs.insert_phase(docs.project_dir(args.project), args.kind, args.title))
    return 0


def cmd_plan_tick(args: argparse.Namespace) -> int:
    count = docs.plan_tick(docs.project_dir(args.project), args.plan)
    print(f"{args.plan}: {count} boxes checked")
    return 0


def cmd_backlog_drop(args: argparse.Namespace) -> int:
    print("dropped: " + docs.backlog_drop(docs.project_dir(args.project), args.text))
    return 0


def cmd_worktree_add(args: argparse.Namespace) -> int:
    print("\n".join(worktree.add(docs.project_dir(args.project), args.name, args.base)))
    return 0


def cmd_worktree_remove(args: argparse.Namespace) -> int:
    lines, clean = worktree.remove(docs.project_dir(args.project), args.name)
    print("\n".join(lines))
    return 0 if clean else 1


def cmd_worktree_proven(args: argparse.Namespace) -> int:
    worktree.set_proven(docs.project_dir(args.project).parent)
    print("noted: the worktrees are proven in this checkout")
    return 0


def cmd_worktree_list(args: argparse.Namespace) -> int:
    pdir = docs.project_dir(args.project)
    lines = worktree.listing(pdir)
    left = phases.left_in_docker(pdir.parent)
    print("\n".join(left if left and lines == ["no worktrees"] else lines + left))
    return 0


def cmd_checkout_setup(args: argparse.Namespace) -> int:
    root = docs.project_dir(args.project).parent
    count = worktree.run_setup(root, root)
    print(f"checkout setup: {count} command(s) run" if count else "checkout setup: none listed in CLAUDE.md")
    return 0


def cmd_workspace(args: argparse.Namespace) -> int:
    if args.workspace_command == "init":
        print("\n".join(workspace.init(workspace._base(args.project))))
        return 0
    folder = workspace.find(args.project)
    if not folder:
        print("no workspace: neither this folder nor the one above the project holds a WORKSPACE.md")
        return 1
    if args.workspace_command == "tidy":
        print("\n".join(workspace.tidy(folder, args.released)))
        return 0
    print("\n".join(workspace.overview(folder)))
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    """Creates the files every project starts with; keeps what exists."""
    import os

    root = Path(args.project or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    assets = Path(__file__).resolve().parents[2] / "skills" / "project" / "assets"
    pdir = root / terms.PROJECT_DIR
    (pdir / "decisions").mkdir(parents=True, exist_ok=True)
    for name in ("DECISIONS.md", "BACKLOG.md", "STATUS.md"):
        if (pdir / name).exists():
            print(f"kept: {terms.PROJECT_DIR}/{name}")
        else:
            docs.write(pdir / name, docs.read(assets / name))
            print(f"created: {terms.PROJECT_DIR}/{name}")
    rules = re.sub(
        rf"^{re.escape(terms.VERSION_KEY)}.*$",
        f"{terms.VERSION_KEY} {plugin_version() or 'unknown'}",
        docs.read(assets / "project-CLAUDE.md"),
        count=1,
        flags=re.M,
    )
    target = root / "CLAUDE.md"
    if not target.exists():
        docs.write(target, rules)
        print("created: CLAUDE.md")
    elif terms.VERSION_KEY in docs.read(target):
        print("kept: CLAUDE.md")
    else:
        body = rules.split("\n", 1)[1].lstrip("\n")
        docs.write(target, docs.read(target).rstrip("\n") + "\n\n## wcc rules\n\n" + body)
        print("appended: CLAUDE.md (## wcc rules)")
    return 0


def cmd_progress(args: argparse.Namespace) -> int:
    pdir = docs.project_dir(args.project)
    if args.result:
        print("\n".join(progress.result(pdir, args.phase)))
    elif args.wait:
        out = progress.wait(pdir, args.phase, quiet_minutes=args.quiet_minutes, poll=2.0,
                            echo=lambda text: print(text, flush=True), plan_minutes=args.plan_minutes)
        print("\n".join(["--"] + out))
    elif args.follow:
        try:
            progress.follow(pdir, args.phase, args.lines)
        except KeyboardInterrupt:
            pass
    else:
        print("\n".join(progress.show(pdir, args.phase, args.lines)))
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    checkout = docs.project_dir(args.project).parent  # a worktree or the main checkout: where the command works
    pdir = runs.home(checkout / terms.PROJECT_DIR)
    # argparse hands over everything after the name: the options are read here, the command follows "--"
    rest = list(args.command)
    if "--" in rest:
        options, command = rest[: rest.index("--")], rest[rest.index("--") + 1:]
    elif rest and not rest[0].startswith("--"):
        options, command = [], rest  # argparse drops a "--" that follows the name directly
    else:
        options, command = rest, []
    stop, wait_seconds = False, runs.WAIT_SECONDS
    while options:
        option = options.pop(0)
        if option == "--stop":
            stop = True
        elif option == "--wait-seconds" and options:
            try:
                wait_seconds = float(options.pop(0))
            except ValueError:
                raise docs.WccError("--wait-seconds takes a number") from None
        else:
            raise docs.WccError(f"'{option}' is no option of wcc run; the command follows `--`")
    if command:
        record = runs.start(pdir, args.plan, args.name, command, checkout=checkout)
    else:
        earlier = runs.of(pdir, args.plan, args.name)
        if not earlier:
            raise docs.WccError(f"no run {args.plan} {args.name}: start one with `wcc run {args.plan} {args.name} -- <command>`")
        record = earlier[-1]
    if stop:
        stopped = runs.stop(record)
        print(f"run {record.plan} {record.name} {record.n} " + ("stopped" if stopped else "is not running"))
        return 0
    lines, code = runs.report(pdir, runs.wait(record, wait_seconds))
    print("\n".join(lines))
    return code


def cmd_run_child(args: argparse.Namespace) -> int:
    return runs.supervise(Path(args.record))


def cmd_phase_start(args: argparse.Namespace) -> int:
    pdir = docs.project_dir(args.project)
    pid = progress.start(pdir, args.id, args.model, args.permission_mode, args.resume, args.say,
                         language=args.language)
    print(f"phase {args.id} started (pid {pid}); `wcc progress {args.id} --wait` returns when it ends")
    return 0


def cmd_phase_stop(args: argparse.Namespace) -> int:
    print("\n".join(phases.stop(docs.project_dir(args.project), args.id)))
    return 0


def cmd_phase_merge(args: argparse.Namespace) -> int:
    print("\n".join(phases.take_over(docs.project_dir(args.project), args.id)))
    return 0


def cmd_phase_drop(args: argparse.Namespace) -> int:
    lines, clean = phases.drop(docs.project_dir(args.project), args.id, args.yes)
    print("\n".join(lines))
    return 0 if clean else 1


def cmd_version(args: argparse.Namespace) -> int:
    print(plugin_version() or "unknown")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="wcc", description="Read and rewrite the planning documents of a wcc project.")
    parser.add_argument("--project", help="project folder (default: $CLAUDE_PROJECT_DIR or the current folder)")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status", help="where the project stands, in a few lines").set_defaults(func=cmd_status)
    sub.add_parser("version", help="the version of the installed plugin").set_defaults(func=cmd_version)
    sub.add_parser("init", help="create CLAUDE.md and the first files in .project/; keeps what exists").set_defaults(func=cmd_init)

    p = sub.add_parser("set-status", help="set the first line of STATUS.md")
    p.add_argument("value")
    p.add_argument("--force", action="store_true", help="allow a change the table of transitions does not hold")
    p.set_defaults(func=cmd_set_status)

    p = sub.add_parser("next-id", help="the next free number")
    p.add_argument("kind", choices=("phase", *terms.PHASE_KINDS, "Q", "E"))
    p.set_defaults(func=cmd_next_id)

    p = sub.add_parser("list", help="the titles of the decisions, the experiments or the sections of ARCHITECTURE.md, SPEC.md or UI-SPEC.md, one line each")
    p.add_argument("kind", choices=("decisions", "experiments", *entries.SECTIONED))
    p.add_argument("words", nargs="*", help="only entries that hold all of these words")
    p.set_defaults(func=cmd_list)
    p = sub.add_parser("show", help="print one entry: an experiment (E157), a requirement (AUTH-03), or a decision or section of ARCHITECTURE.md by words of its title")
    p.add_argument("keys", nargs="+")
    p.set_defaults(func=cmd_show)
    p = sub.add_parser("tidy", help="say which decisions and experiments of built phases can go; with --yes remove them")
    p.add_argument("--yes", action="store_true", help="remove; without it, only count")
    p.add_argument("--names", action="store_true", help="name each entry that goes")
    p.add_argument("--days", type=int, default=entries.DAYS, help="keep confirmed experiments checked in the last days (default %(default)s; 0 at a release)")
    p.set_defaults(func=cmd_tidy)

    sub.add_parser("check", help="check the planning documents against each other").set_defaults(func=cmd_check)

    p = sub.add_parser("tests", help="look for every test of a phase's TESTS.md in the code")
    p.add_argument("phase")
    p.add_argument("--open", action="store_true", help="instead name the tests that may still fail, because their plan is not ticked")
    p.set_defaults(func=cmd_tests)

    p = sub.add_parser("phase-done", help="shrink a finished phase to one line in ROADMAP.md")
    p.add_argument("phase")
    p.add_argument("text", nargs="?", help="'<title> (<requirement IDs>)'; default: from the entry")
    p.add_argument("--did", help="what the phase built, a sentence or two: sets 'Last done' and 'Next' in STATUS.md")
    p.set_defaults(func=cmd_phase_done)

    p = sub.add_parser("insert-phase", help="insert a feedback, backlog, tooling or need phase into ROADMAP.md")
    p.add_argument("kind", choices=terms.PHASE_KINDS)
    p.add_argument("title")
    p.set_defaults(func=cmd_insert_phase)

    p = sub.add_parser("plan", help="plans of a phase")
    plan = p.add_subparsers(dest="plan_command", required=True)
    t = plan.add_parser("tick", help="check a plan and its tasks in PLAN.md")
    t.add_argument("plan")
    t.set_defaults(func=cmd_plan_tick)
    t = plan.add_parser("show", help="the entry of a plan, the shared interfaces and its rows of the test map")
    t.add_argument("plan")
    t.add_argument("--reads", action="store_true", help="also print in full what the plan's `Reads:` line names")
    t.set_defaults(func=cmd_plan_show)
    t = plan.add_parser("overlap", help="the files more than one plan of a phase changes, before they are merged")
    t.add_argument("phase")
    t.set_defaults(func=cmd_plan_overlap)

    p = sub.add_parser("backlog", help="the backlog")
    backlog = p.add_subparsers(dest="backlog_command", required=True)
    d = backlog.add_parser("drop", help="delete the one open item that contains the text")
    d.add_argument("text")
    d.set_defaults(func=cmd_backlog_drop)

    p = sub.add_parser("workspace", help="the folder above several projects: its projects, their state, what is in flight between them")
    p.add_argument("workspace_command", nargs="?", choices=("init", "tidy"),
                   help="init: mark this folder as workspace; tidy: shorten the lines in flight both sides have built")
    p.add_argument("--released", metavar="PROJECT", help="with tidy: this project is released, drop the lines that wait for that")
    p.set_defaults(func=cmd_workspace)

    p = sub.add_parser("worktree", help="the worktrees the plans of a phase are built in")
    wt = p.add_subparsers(dest="worktree_command", required=True)
    a = wt.add_parser("add", help="create the worktree of a plan on its branch, copy .env into it and run the checkout setup")
    a.add_argument("name", help="the plan ID, or another name for a fix")
    a.add_argument("--base", help="the commit or branch to start from (default: what is checked out)")
    a.set_defaults(func=cmd_worktree_add)
    r = wt.add_parser("remove", help="remove a worktree and its merged branch, never by force; says what is left")
    r.add_argument("name")
    r.set_defaults(func=cmd_worktree_remove)
    wt.add_parser("proven", help="note that the setup's trial run passed in this checkout").set_defaults(func=cmd_worktree_proven)
    wt.add_parser("list", help="the worktrees, the folders left over that git does not list, and the containers and images the worktrees left").set_defaults(func=cmd_worktree_list)

    p = sub.add_parser("folders", help="the folders that hold more files than 'Folder limit:' in CLAUDE.md allows, and the long files; with a phase or a plan the folders it added to, and the large files it made longer")
    p.add_argument("phase", nargs="?", help="a phase (03) or a plan that is not merged yet (03-02)")
    p.set_defaults(func=cmd_folders)

    sub.add_parser("checkout-setup", help="run the commands under 'Checkout setup' of CLAUDE.md in the main checkout").set_defaults(func=cmd_checkout_setup)

    p = sub.add_parser("run", help="start a long run of a plan with its output in the phase's logs/, or wait for it; counts the failed ones")
    p.add_argument("plan", help="the plan ID, or the phase ID for a run of the phase itself")
    p.add_argument("name", help="what runs, one word: unit, e2e, scan")
    p.add_argument("command", nargs=argparse.REMAINDER,
                   help="-- <command> starts it and waits; nothing waits for the run that is going; --stop ends it; "
                        "--wait-seconds <n> before the command sets how long to wait (default 540)")
    p.set_defaults(func=cmd_run)
    p = sub.add_parser("run-child")
    p.add_argument("record")
    p.set_defaults(func=cmd_run_child)

    p = sub.add_parser("phase-start", help="start the process that builds one phase; returns at once")
    p.add_argument("id")
    p.add_argument("--model", required=True)
    p.add_argument("--permission-mode", required=True)
    p.add_argument("--resume", help="session ID of the phase's earlier process, to continue it")
    p.add_argument("--say", help="what to tell the process instead of the standard order (with --resume)")
    p.add_argument("--language", help="the language the user reads the progress lines in, e.g. German")
    p.set_defaults(func=cmd_phase_start)
    p = sub.add_parser("phase-show", help="the roadmap entry of a phase with its requirements and those of category DOC")
    p.add_argument("id")
    p.set_defaults(func=cmd_phase_show)
    p = sub.add_parser("phase-stop", help="stop the process of a phase, what its agents started, its long runs and the containers of its plans; says what is left")
    p.add_argument("id")
    p.set_defaults(func=cmd_phase_stop)
    p = sub.add_parser("phase-merge", help="put a finished phase onto its base branch as one commit and delete its branch")
    p.add_argument("id")
    p.set_defaults(func=cmd_phase_merge)
    p = sub.add_parser("phase-drop", help="remove a phase that is not merged from this checkout: its worktrees, branches and folder; the documents stay")
    p.add_argument("id")
    p.add_argument("--yes", action="store_true", help="remove; without it, only say what would be removed")
    p.set_defaults(func=cmd_phase_drop)

    p = sub.add_parser("progress", help="what the phase that runs in a process of its own is doing")
    p.add_argument("phase", nargs="?", help="phase ID; default: the run written to last")
    p.add_argument("--lines", type=int, default=15, help="how many of the last lines to show")
    p.add_argument("--follow", "-f", action="store_true", help="stay and print new lines until the phase ends")
    p.add_argument("--wait", action="store_true", help="print each line as it happens; return when the phase ended (with its result) or when it went quiet")
    p.add_argument("--quiet-minutes", type=int, help="minutes without any sign of work after which --wait returns (default: 'Quiet limit:' in CLAUDE.md, else 20)")
    p.add_argument("--plan-minutes", type=int, help="minutes one agent may work before --wait returns to have it looked at (default: 'Plan limit:' in CLAUDE.md, else 90)")
    p.add_argument("--result", action="store_true", help="the result of the ended phase and its session ID")
    p.set_defaults(func=cmd_progress)

    p = sub.add_parser("hook", help="run a hook of the plugin (reads the hook input from stdin)")
    p.add_argument("name", choices=sorted(hooks.HOOKS))
    p.set_defaults(func=lambda a: hooks.run(a.name))
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except docs.WccError as exc:
        print(f"wcc: {exc}", file=sys.stderr)
        return 2
