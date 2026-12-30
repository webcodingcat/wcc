"""How the files of a project lie: folders that hold more files than the
project allows, and large files a phase has added to.

A reviewer sees the diff of one plan, so nobody sees a folder fill up or
one file grow a part with every phase. The phase looks at each plan with
this before its review, and `wcc status` says what is left.
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Dict, List, Optional, Tuple

from . import docs, terms, worktree
from .docs import WccError, read

# The size from which planner, implementer and reviewer read a file by its parts.
LARGE_FILE_LINES = 400
# The size from which `wcc status` counts a file as one to divide.
LONG_FILE_LINES = 1000
# Written by a tool, not by a phase.
GENERATED = (".lock", "-lock.json", "-lock.yaml", "go.sum", ".min.js", ".min.css", ".map", ".snap", ".svg")


def limit(root: Path) -> Optional[int]:
    """`Folder limit: <n>` in the project CLAUDE.md, or None."""
    m = re.search(rf"{re.escape(terms.FOLDER_LIMIT_KEY)}\s*(\d+)", read(root / "CLAUDE.md")) if (root / "CLAUDE.md").exists() else None
    return int(m.group(1)) if m and int(m.group(1)) > 0 else None


def _counted(name: str) -> bool:
    return not name.startswith(terms.PROJECT_DIR + "/") and "/" in name


def _target(root: Path, phase: str) -> str:
    for name in (terms.PHASE_BRANCH_PREFIX + phase.lower(), terms.PHASE_BRANCH_PREFIX + phase):
        if worktree._git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{name}").returncode == 0:
            return name
    return "HEAD"


def _lines(root: Path, target: str, name: str) -> int:
    shown = worktree._git(root, "show", f"{target}:{name}")
    return len(shown.stdout.splitlines()) if shown.returncode == 0 else 0


def _long_files(root: Path, names: List[str]) -> List[Tuple[str, int]]:
    found = []
    for name in names:
        if name.startswith(terms.PROJECT_DIR + "/") or name.endswith(GENERATED):
            continue
        path = root / name
        try:
            if path.is_symlink() or path.stat().st_size < LONG_FILE_LINES:
                continue
            data = path.read_bytes()
        except OSError:
            continue
        if b"\0" in data[:8000]:
            continue  # a binary file has no lines
        size = len(data.splitlines())
        if size > LONG_FILE_LINES:
            found.append((name, size))
    return sorted(found, key=lambda item: (-item[1], item[0]))


def summary(pdir: Path) -> Optional[str]:
    """What `wcc status` says of the layout, for a project that agreed a
    limit; None where nothing is over it."""
    if limit(pdir.parent) is None:
        return None
    try:
        lines = report(pdir)
    except WccError:
        return None
    folders = sum(1 for line in lines if line.startswith("over the limit:"))
    files = sum(1 for line in lines if line.startswith("long:"))
    parts = ([f"{folders} folder(s) over the limit"] if folders else []) + ([f"{files} file(s) of more than {LONG_FILE_LINES} lines"] if files else [])
    return f"{' and '.join(parts)}; `wcc folders` names them" if parts else None


def report(pdir: Path, phase: Optional[str] = None) -> List[str]:
    """The folders over the limit and the long files. For a phase or a
    plan (`03-02`) only the folders it put a file into, and the large
    files it added to."""
    root = pdir.parent
    plan = phase if phase and "-" in phase else None
    what = "plan" if plan else "phase"
    target = "HEAD"
    if plan:
        target = terms.PLAN_BRANCH_PREFIX + plan.lower()
        if worktree._git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{target}").returncode != 0:
            raise WccError(f"there is no branch {target}")
    listed = worktree._git(root, "ls-tree", "-r", "--name-only", target) if plan else worktree._git(root, "ls-files")
    if listed.returncode != 0:
        raise WccError(f"{root} is no git repository: {worktree._last_line(listed)}")
    per_folder = Counter(str(PurePosixPath(name).parent) for name in listed.stdout.splitlines() if _counted(name))
    added: Dict[str, int] = Counter()
    grown: List[str] = []
    if phase:
        if plan:
            base = _target(root, plan.split("-", 1)[0])
        else:
            base = docs.status_field(pdir, "Base branch")
            target = _target(root, phase)
        if not base:
            raise WccError("STATUS.md names no base branch to compare the phase with")
        stat = worktree._git(root, "diff", "--numstat", "--diff-filter=AM", f"{base}...{target}")
        if stat.returncode != 0:
            raise WccError(f"cannot compare {target} with {base}: {worktree._last_line(stat)}")
        new = set(worktree._git(root, "diff", "--name-only", "--diff-filter=A", f"{base}...{target}").stdout.splitlines())
        for line in stat.stdout.splitlines():
            parts = line.split("\t")
            if len(parts) != 3 or not parts[0].isdigit() or not parts[1].isdigit():
                continue  # a binary file has no lines
            plus, minus, name = int(parts[0]), int(parts[1]), parts[2]
            if name.startswith(terms.PROJECT_DIR + "/"):
                continue
            if name in new and _counted(name):
                added[str(PurePosixPath(name).parent)] += 1
            if name not in new and plus > minus and not name.endswith(GENERATED):
                size = _lines(root, target, name)
                if size > LARGE_FILE_LINES:
                    grown.append(f"grew: {name} has {size} lines, {plus - minus} more than before this {what}")
    most = limit(root)
    out: List[str] = []
    if most is None:
        out.append(f"folders: not counted (no `{terms.FOLDER_LIMIT_KEY} <n>` in the project CLAUDE.md)")
    else:
        for folder, count in sorted(per_folder.items(), key=lambda item: (-item[1], item[0])):
            if count <= most or (phase and not added.get(folder)):
                continue
            by_phase = f", {added[folder]} added by this {what}" if phase else ""
            out.append(f"over the limit: {folder} holds {count} files (limit {most}){by_phase}")
    out += sorted(grown) if phase else [f"long: {name} has {size} lines" for name, size in _long_files(root, listed.stdout.splitlines())]
    if len(out) == (1 if most is None else 0):
        out.append("nothing over the limits" + (f" in what this {what} added" if phase else ""))
    return out
