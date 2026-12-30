"""Stopping a phase with everything it started, and removing a phase.

`progress.stop` ends the process of a phase. Its agents leave more
behind: commands that run in a session of their own, long runs, and
containers, which belong to the container service and to no process.
`stop` here ends what belongs to the phase beyond doubt and names the
rest. `drop` takes a phase that is not merged out of the checkout again:
its worktrees, its branches, its folder. `take_over` puts a finished
phase onto its base branch as one commit.
"""

from __future__ import annotations

import os
import re
import shutil
import signal
import subprocess
import time
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from . import docs, progress, runs, terms, worktree
from .docs import WccError

LEFT_FORMAT = ('{{.Names}}\t{{.State}}\t{{.Label "com.docker.compose.project.working_dir"}}'
               '\t{{.Label "com.docker.compose.project"}}')
DOCKER_FORMAT = '{{.ID}}\t{{.Names}}\t{{.Label "com.docker.compose.project.working_dir"}}'


def _children() -> Dict[int, List[int]]:
    try:
        out = subprocess.run(["ps", "-A", "-o", "pid=,ppid="], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    found: Dict[int, List[int]] = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            found.setdefault(int(parts[1]), []).append(int(parts[0]))
    return found


def descendants(pid: Optional[int]) -> List[int]:
    """The processes below `pid`, read before it is stopped: afterwards
    they belong to nobody."""
    if not pid or progress.WINDOWS:
        return []
    children, found, todo = _children(), [], [pid]
    while todo:
        for child in children.get(todo.pop(), []):
            found.append(child)
            todo.append(child)
    return found


def _end(pids: List[int], grace: float) -> int:
    """Ends the processes that still live; returns how many there were."""
    living = [pid for pid in pids if _lives(pid)]
    for pid in living:
        _signal(pid, signal.SIGTERM)
    deadline = time.time() + grace
    while time.time() < deadline and any(_lives(pid) for pid in living):
        time.sleep(0.1)
    for pid in living:
        if _lives(pid):
            _signal(pid, signal.SIGKILL)
    return len(living)


def _signal(pid: int, sig: int) -> None:
    try:
        os.kill(pid, sig)
    except (ProcessLookupError, PermissionError):
        pass


def _lives(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:
        return os.waitpid(pid, os.WNOHANG) == (0, 0)
    except ChildProcessError:
        return True


def _docker(*args: str) -> Optional[str]:
    """The output of a docker command, or None where docker is not there."""
    if not shutil.which("docker"):
        return None
    try:
        out = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout if out.returncode == 0 else None


def _inside(path: str, folder: Path) -> bool:
    try:
        Path(path).resolve().relative_to(folder.resolve())
        return True
    except (ValueError, OSError):
        return False


def containers(root: Path, docker: Callable[..., Optional[str]] = _docker) -> Optional[Tuple[List[Tuple[str, str]], List[str]]]:
    """The running Compose containers started from this project: those of
    the plans' worktrees as (id, name), and the names of those started
    from the main checkout. None where docker cannot be asked."""
    out = docker("ps", "--format", DOCKER_FORMAT)
    if out is None:
        return None
    places = [worktree.folder(root), worktree.old_folder(root)]
    plans: List[Tuple[str, str]] = []
    main: List[str] = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) != 3 or not parts[2]:
            continue
        if any(_inside(parts[2], place) for place in places):
            plans.append((parts[0], parts[1]))
        elif _inside(parts[2], root):
            main.append(parts[1])
    return plans, main


def left_in_docker(root: Path, docker: Callable[..., Optional[str]] = _docker) -> List[str]:
    """What the plans' worktrees left with the container service: their
    Compose containers, running or not, and the images Compose built for
    them. A worktree that is gone still shows by its containers; its
    images show only while a container or its folder names the Compose
    project. Nothing where docker cannot be asked."""
    out = docker("ps", "-a", "--format", LEFT_FORMAT)
    if out is None:
        return []
    places = [worktree.folder(root), worktree.old_folder(root)]
    lines: List[str] = []
    projects: List[str] = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) != 4 or not parts[2] or not any(_inside(parts[2], place) for place in places):
            continue
        lines.append(f"container: {parts[0]} ({parts[1] or 'state unknown'}, started from {parts[2]})")
        if parts[3] and parts[3] not in projects:
            projects.append(parts[3])
    try:
        folders = list(worktree.registered(root)) + worktree.leftovers(root)
    except WccError:
        folders = []
    for path in folders:
        # the name Compose gives a project started in that folder
        name = re.sub(r"[^a-z0-9_-]", "", path.name.lower()).lstrip("_-")
        if name and name not in projects and any(_inside(str(path), place) for place in places):
            projects.append(name)
    for project in projects:
        images = docker("images", "--filter", f"label=com.docker.compose.project={project}", "--format", "{{.Repository}}:{{.Tag}}")
        for image in (images or "").splitlines():
            if image.strip():
                lines.append(f"image: {image.strip()} (built by Compose for {project})")
    return lines


def overlap(pdir: Path, phase: str) -> List[str]:
    """The files more than one plan of the phase changes: those of two plan
    branches not merged yet, and those a plan changes that the phase's
    branch has changed since that plan began. git merges such changes
    without a word where the lines differ, and no review sees both."""
    root = pdir.parent
    low = phase.lower()
    target = next((name for name in (terms.PHASE_BRANCH_PREFIX + low, terms.PHASE_BRANCH_PREFIX + phase)
                   if _branches(root, name)), "HEAD")
    prefix = f"{terms.PLAN_BRANCH_PREFIX}{low}-"
    plans = _branches(root, prefix + "*")
    if not plans:
        return [f"no plan branch of phase {phase}"]

    def names(old: str, new: str) -> List[str]:
        listed = _git(root, "diff", "--name-only", old, new).stdout.splitlines()
        return [name for name in listed if name and not name.startswith(terms.PROJECT_DIR + "/")]

    by_file: Dict[str, List[str]] = {}
    for plan in plans:
        base = _git(root, "merge-base", target, plan).stdout.strip()
        own = names(base, plan) if base else []
        if not own:
            continue  # merged already, or nothing committed yet
        since = set(names(base, target))
        for name in own:
            who = by_file.setdefault(name, [])
            who.append(low + "-" + plan[len(prefix):])
            if name in since and "the phase's branch since then" not in who:
                who.append("the phase's branch since then")
    out = [f"{name}: {', '.join(who)}" for name, who in sorted(by_file.items()) if len(who) > 1]
    return out or ["no file is changed by two plans"]


def stop(pdir: Path, phase: str, docker: Callable[..., Optional[str]] = _docker, grace: float = 3.0) -> List[str]:
    """Stops the process of the phase, what its agents started, its long
    runs and the containers of its plans; says what it did and what is
    left."""
    below = descendants(progress._pid(pdir, phase)) if progress.alive(pdir, phase) else []
    out = [f"phase {phase} stopped" if progress.stop(pdir, phase) else f"phase {phase} is not running"]
    for record in runs.records(pdir, phase):
        if record.running:
            below += [record.pid] + descendants(record.pid)
            runs.stop(record)
            out.append(f"stopped: run {record.plan} {record.name} {record.n}")
    ended = _end(below, grace)
    if ended:
        out.append(f"stopped: {ended} process(es) the phase had started")
    found = containers(pdir.parent, docker)
    if found is None:
        out.append("containers: not looked for (no docker command that answers)")
        return out
    plans, main = found
    if plans:
        docker("stop", *[ident for ident, _ in plans])
        out.append(f"containers stopped: {', '.join(name for _, name in plans)} (started from the plans' worktrees)")
    if main:
        out.append(f"containers left running: {', '.join(main)} - started from the main checkout, they may be the user's own")
    if not main:
        out.append("nothing of the phase is left running")
    return out


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return worktree._git(root, *args)


def _branches(root: Path, pattern: str, remote: bool = False) -> List[str]:
    args = ["branch", "--list", "--format=%(refname:short)"] + (["-r"] if remote else []) + [pattern]
    return [line.strip() for line in _git(root, *args).stdout.splitlines() if line.strip()]


def _remove_tree(path: Path) -> List[str]:
    failed: List[str] = []
    shutil.rmtree(path, onerror=lambda func, name, exc: failed.append(str(name)))
    return failed


def drop(pdir: Path, phase: str, yes: bool = False, docker: Callable[..., Optional[str]] = _docker) -> Tuple[List[str], bool]:
    """Removes what a phase that is not merged has left in this checkout.
    Without `yes` it only says what it would remove. The planning
    documents are not touched: which requirements and phases stay is
    decided in the conversation."""
    root = pdir.parent
    try:
        entry = docs.load_roadmap(pdir).find(phase)
    except WccError:
        entry = None
    if entry is not None and entry.done:
        raise WccError(f"phase {phase} is done and merged: taking it back changes the project, it is no removal")
    branch = terms.PHASE_BRANCH_PREFIX + phase
    has_branch = bool(_branches(root, branch))
    plan_branches = _branches(root, f"{terms.PLAN_BRANCH_PREFIX}{phase}-*")
    trees = {path: name for path, name in worktree.registered(root).items()
             if name in plan_branches or path.name.startswith(f"{phase}-")}
    folder = pdir / "phases" / phase
    files = sorted((pdir / "phases").glob(f"run-{phase}.*"))
    base = docs.status_field(pdir, "Base branch")
    current = _git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    commits = 0
    if has_branch and base:
        counted = _git(root, "rev-list", "--count", f"{base}..{branch}")
        commits = int(counted.stdout.strip() or 0) if counted.returncode == 0 else 0
    pushed = _branches(root, f"*/{branch}", remote=True) + _branches(root, f"*/{terms.PLAN_BRANCH_PREFIX}{phase}-*", remote=True)

    plan = [f"worktree: {path}" for path in trees]
    plan += [f"branch: {name}" for name in plan_branches]
    if has_branch:
        plan.append(f"branch: {branch}" + (f" ({commits} commit(s) that are in no other branch)" if commits else ""))
    if folder.exists():
        plan.append(f"folder: {folder}")
    plan += [f"file: {path}" for path in files]
    if not plan:
        return [f"nothing of phase {phase} is in this checkout"], True
    if not yes:
        out = [f"phase {phase}: this would be removed, with --yes:"] + [f"  {line}" for line in plan]
        return out + [f"  on the host and not touched: {name}" for name in pushed], True

    if current == branch:
        if _git(root, "status", "--porcelain", "--untracked-files=no").stdout.strip():
            raise WccError(f"the checkout is on {branch} with uncommitted changes: commit or discard them first")
        if not base:
            raise WccError(f"the checkout is on {branch} and STATUS.md names no base branch to go back to")
        back = _git(root, "checkout", base)
        if back.returncode != 0:
            raise WccError(f"cannot go back to {base}: {worktree._last_line(back)}")
    out = stop(pdir, phase, docker)
    clean = True
    for path in trees:
        if path.is_dir():
            lines, passed = worktree.run_cleanup(root, path)
            out += lines
            clean = clean and passed
        _git(root, "worktree", "remove", "--force", str(path))
        if path.exists():
            left = _remove_tree(path)
            if path.exists():
                out.append(f"left: {path} - {len(left)} file(s) this user cannot delete")
                clean = False
                continue
        out.append(f"removed: {path}")
    _git(root, "worktree", "prune")
    for name in plan_branches + ([branch] if has_branch else []):
        deleted = _git(root, "branch", "-D", name)
        if deleted.returncode == 0:
            out.append(f"branch deleted: {name}")
        else:
            out.append(f"branch kept: {name} - {worktree._last_line(deleted)}")
            clean = False
    if folder.exists():
        left = _remove_tree(folder)
        if folder.exists():
            out.append(f"left: {folder} - {len(left)} file(s) this user cannot delete")
            clean = False
        else:
            out.append(f"removed: {folder}")
    for path in files:
        path.unlink(missing_ok=True)
    if files:
        out.append(f"removed: {len(files)} file(s) of the run")
    out += [f"on the host and not touched: {name}" for name in pushed]
    out.append("ROADMAP.md, REQUIREMENTS.md and the other planning documents are as they were")
    return out, clean


def take_over(pdir: Path, phase: str) -> List[str]:
    """Puts a finished phase onto its base branch as one commit and deletes
    its branch. The plans and their commits were for building and reviewing;
    the history of the project gets one entry per phase."""
    root = pdir.parent
    # The branch of a phase is written small (wcc/phase-t4), its id in the
    # roadmap and its folder are not: take the id however it is written.
    try:
        ids = [entry.id for entry in docs.load_roadmap(pdir).phases]
    except WccError:
        ids = []
    folders = [path.name for path in (runs.home(pdir) / "phases").glob("*") if path.is_dir()]
    phase = next((known for known in ids + folders if known.lower() == phase.lower()), phase)
    branch = next((name for name in (terms.PHASE_BRANCH_PREFIX + phase.lower(), terms.PHASE_BRANCH_PREFIX + phase)
                   if _branches(root, name)), terms.PHASE_BRANCH_PREFIX + phase.lower())
    base = docs.status_field(pdir, "Base branch")
    if not base:
        raise WccError("STATUS.md names no base branch to take the phase over to")
    if not _branches(root, branch):
        raise WccError(f"there is no branch {branch}")
    count = int(_git(root, "rev-list", "--count", f"{base}..{branch}").stdout.strip() or 0)
    if not count:
        raise WccError(f"{branch} has no commit that {base} lacks")
    if _git(root, "status", "--porcelain", "--untracked-files=no").stdout.strip():
        raise WccError("the checkout has uncommitted changes: commit them on the phase's branch or name them in the result first")
    head = _git(root, "rev-parse", "--short", branch).stdout.strip()
    current = _git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    try:
        entry = docs.load_roadmap(pdir).find(phase)
    except WccError:
        entry = None
    body = []
    if entry is not None and entry.requirements:
        body.append("Requirements: " + ", ".join(entry.requirements))
    plan = runs.home(pdir) / "phases" / phase / "PLAN.md"
    if plan.exists():
        found = [re.match(rf"^- \[[ x!]\] ({re.escape(phase)}-\d+\b.*)$", line) for line in docs.read(plan).splitlines()]
        plans = [match.group(1).strip() for match in found if match]
        if plans:
            body.append("Plans:\n" + "\n".join(f"- {line}" for line in plans))
    body.append(f"One commit for the {count} commit(s) of {branch} (last: {head}).")
    subject = f"Phase {phase}" + (f": {entry.title}" if entry is not None and entry.title else "")

    if current != base:
        there = _git(root, "checkout", base)
        if there.returncode != 0:
            raise WccError(f"cannot switch to {base}: {worktree._last_line(there)}")
    merged = _git(root, "merge", "--squash", branch)
    if merged.returncode != 0:
        _git(root, "reset", "--merge")
        _git(root, "checkout", current)
        raise WccError(f"{base} has changed where the phase changed too: merge {base} into {branch}, resolve it there and try again")
    done = _git(root, "commit", "-m", subject, "-m", "\n\n".join(body))
    if done.returncode != 0:
        _git(root, "reset", "--merge")
        _git(root, "checkout", current)
        raise WccError(f"the commit on {base} failed: {worktree._last_line(done)}")
    new = _git(root, "rev-parse", "--short", "HEAD").stdout.strip()
    same = _git(root, "diff", "--quiet", branch, "HEAD", "--", ".", f":(exclude){terms.PROJECT_DIR}").returncode == 0
    out = [f"phase {phase} is on {base} as one commit {new}, for {count} commit(s) of {branch}"]
    if same:
        out.append(f"outside {terms.PROJECT_DIR}/ it holds what {head} held: a check that ran on {head} stands for {new}")
    else:
        out.append(f"outside {terms.PROJECT_DIR}/ it differs from {head}, because {base} had changed meanwhile: "
                   f"no check that ran on the phase's branch stands for {new}")
    # After the squash git counts the plans' branches as not merged for
    # ever: those the phase holds go here, before its branch does.
    for plan_branch in _branches(root, f"{terms.PLAN_BRANCH_PREFIX}{phase.lower()}-*"):
        if _git(root, "merge-base", "--is-ancestor", plan_branch, branch).returncode != 0:
            out.append(f"branch kept: {plan_branch} - it has work that is not in {branch}")
            continue
        deleted = _git(root, "branch", "-D", plan_branch)
        out.append(f"branch deleted: {plan_branch}" if deleted.returncode == 0 else f"branch kept: {plan_branch} - {worktree._last_line(deleted)}")
    deleted = _git(root, "branch", "-D", branch)
    out.append(f"branch deleted: {branch}" if deleted.returncode == 0 else f"branch kept: {branch} - {worktree._last_line(deleted)}")
    return out
