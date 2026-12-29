"""How the files of a project lie: folders that hold more files than the
project allows, and large files a phase has added to.

A reviewer sees the diff of one plan, so nobody sees a folder fill up or
one file grow a part with every phase. The phase writes this report into
`PHASE.md` at its close, where the verifier reads it.
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Dict, List, Optional

from . import docs, terms, worktree
from .docs import WccError, read

# The size from which planner, implementer and reviewer read a file by its parts.
LARGE_FILE_LINES = 400
# Written by a tool, not by a phase.
GENERATED = (".lock", ".min.js", ".min.css", ".map", ".snap")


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


def report(pdir: Path, phase: Optional[str] = None) -> List[str]:
    """The folders over the limit and, for a phase, the large files it
    added to. With a phase only the folders it put a file into."""
    root = pdir.parent
    listed = worktree._git(root, "ls-files")
    if listed.returncode != 0:
        raise WccError(f"{root} is no git repository: {worktree._last_line(listed)}")
    per_folder = Counter(str(PurePosixPath(name).parent) for name in listed.stdout.splitlines() if _counted(name))
    added: Dict[str, int] = Counter()
    grown: List[str] = []
    if phase:
        base = docs.status_field(pdir, "Base branch")
        if not base:
            raise WccError("STATUS.md names no base branch to compare the phase with")
        target = _target(root, phase)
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
                    grown.append(f"grew: {name} has {size} lines, {plus - minus} more than before this phase")
    most = limit(root)
    out: List[str] = []
    if most is None:
        out.append(f"folders: not counted (no `{terms.FOLDER_LIMIT_KEY} <n>` in the project CLAUDE.md)")
    else:
        for folder, count in sorted(per_folder.items(), key=lambda item: (-item[1], item[0])):
            if count <= most or (phase and not added.get(folder)):
                continue
            by_phase = f", {added[folder]} added by this phase" if phase else ""
            out.append(f"over the limit: {folder} holds {count} files (limit {most}){by_phase}")
    out += sorted(grown)
    if len(out) == (1 if most is None else 0):
        out.append("nothing over the limits" + (" in what this phase added" if phase else ""))
    return out
