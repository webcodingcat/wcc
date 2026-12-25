"""A workspace: a plain folder whose subfolders are wcc projects.

The planning stays in each project. The workspace holds two files:
`CLAUDE.md` with the rules for a session opened there, and `WORKSPACE.md`,
whose presence marks the folder and which lists what is in flight between
the projects. A session in one project finds its neighbours through it.
"""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from . import docs, terms
from .docs import WccError, read, section, strip_comments, write


@dataclass
class Project:
    path: Path
    status: Optional[str]
    origin: str

    @property
    def name(self) -> str:
        return self.path.name


def _base(start: Optional[str]) -> Path:
    return Path(start or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()


def find(start: Optional[str] = None) -> Optional[Path]:
    """The workspace the call is made in: the folder itself, or the folder
    above the project it is in."""
    base = _base(start)
    candidates = [base]
    try:
        candidates.append(docs.project_dir(str(base)).parent.parent)
    except WccError:
        candidates.append(base.parent)
    for folder in candidates:
        if (folder / terms.WORKSPACE_FILE).is_file():
            return folder
    return None


def _origin(path: Path) -> str:
    try:
        result = subprocess.run(["git", "-C", str(path), "config", "--get", "remote.origin.url"],
                                capture_output=True, text=True, encoding="utf-8", errors="replace")
    except OSError:
        return ""
    return result.stdout.strip()


def projects(folder: Path) -> List[Project]:
    found = []
    try:
        entries = sorted(p for p in folder.iterdir() if p.is_dir())
    except OSError:
        return []
    for path in entries:
        pdir = path / terms.PROJECT_DIR
        if (pdir / "STATUS.md").is_file():
            found.append(Project(path, docs.status_value(pdir), _origin(path)))
    return found


def in_flight(folder: Path) -> List[str]:
    path = folder / terms.WORKSPACE_FILE
    if not path.is_file():
        return []
    lines = strip_comments(read(path)).splitlines()
    start, end = section(lines, terms.IN_FLIGHT_HEADING)
    if start < 0:
        return []
    return [line[2:].strip() for line in lines[start:end] if line.startswith("- ") and line.strip() != "- none"]


FLIGHT_RE = re.compile(r"\bfrom\s+(\S+)\s+\(phases?\s+([^)]*?)\s+there\)")
FLIGHT_ID_RE = re.compile(r"\b(?:[FBTN]\d+|\d{2,})\b")
FLIGHT_RANGE_RE = re.compile(r"\b(\d{2,})\s*(?:to|-|\u2013)\s*(\d{2,})\b")


def _flight_ids(text: str) -> List[str]:
    """The phases a line names; "46 to 49" stands for every number between."""
    def spell(m):
        first, last = int(m.group(1)), int(m.group(2))
        if not first < last <= first + 50:
            return m.group(0)
        return ", ".join(f"{n:0{len(m.group(1))}d}" for n in range(first, last + 1))
    return FLIGHT_ID_RE.findall(FLIGHT_RANGE_RE.sub(spell, text))


def flight_state(folder: Path, line: str) -> str:
    """What the roadmap of the other project says about the phases a line
    of "In flight" waits for; empty where the line names none."""
    m = FLIGHT_RE.search(line)
    if not m:
        return ""
    name, ids = m.group(1), _flight_ids(m.group(2))
    if not ids:
        return ""
    try:
        roadmap = docs.load_roadmap(folder / name / terms.PROJECT_DIR)
    except (WccError, OSError):
        return f"no roadmap of {name} to look it up in"
    done, open_, gone = [], [], []
    for phase_id in ids:
        try:
            (done if roadmap.find(phase_id).done else open_).append(phase_id)
        except WccError:
            gone.append(phase_id)
    parts = []
    if open_:
        parts.append(f"waits: phase {', '.join(open_)} of {name} is open")
    if done:
        parts.append(f"phase {', '.join(done)} of {name} is done" + ("" if open_ or gone else ": what waited for it can be built"))
    if gone:
        parts.append(f"phase {', '.join(gone)} is not in the roadmap of {name}")
    return "; ".join(parts)


def flight_lines(folder: Path, project: Optional[str] = None) -> List[str]:
    """The lines of "In flight", each with what the other roadmap says;
    with a project, only the lines that name it."""
    out = []
    for line in in_flight(folder):
        if project and not re.search(rf"(?<![\w-]){re.escape(project)}(?![\w-])", line):
            continue
        state = flight_state(folder, line)
        out.append(f"{line} -> {state}" if state else line)
    return out


def waiting(folder: Path, project: str, phase_id: str, requirements: List[str]) -> List[str]:
    """What a phase of a project still waits for in other projects: the
    lines of "In flight" that begin with the project and the phase or one
    of its requirements, and name phases that are open there."""
    out = []
    for line in in_flight(folder):
        m = re.match(rf"{re.escape(project)}\s+([^\s:]+):", line)
        if not m or m.group(1) not in [phase_id, *requirements]:
            continue
        state = flight_state(folder, line)
        if state.startswith("waits: "):
            out.append(state[len("waits: "):].split(";")[0].replace(" is open", ""))
    return out


def init(folder: Path) -> List[str]:
    """Marks a folder as workspace; keeps the files it has."""
    if (folder / terms.PROJECT_DIR).is_dir():
        raise WccError(f"{folder} is a wcc project itself; a workspace is the folder above projects")
    if not projects(folder):
        raise WccError(f"no wcc project in a subfolder of {folder}")
    assets = Path(__file__).resolve().parents[2] / "skills" / "project" / "assets"
    out = []
    for name, source in ((terms.WORKSPACE_FILE, "workspace-WORKSPACE.md"), ("CLAUDE.md", "workspace-CLAUDE.md")):
        target = folder / name
        if target.exists() and (name != "CLAUDE.md" or terms.WORKSPACE_MARK in read(target)):
            out.append(f"kept: {name}")
        elif target.exists():
            write(target, read(target).rstrip("\n") + "\n\n" + read(assets / source).split("\n", 1)[1].lstrip("\n"))
            out.append(f"appended: {name}")
        else:
            write(target, read(assets / source))
            out.append(f"created: {name}")
    return out


def _project_line(project: Project) -> str:
    pdir = project.path / terms.PROJECT_DIR
    parts = [f"{project.name}: {project.status or 'no status'}"]
    try:
        roadmap = docs.load_roadmap(pdir)
        nxt = roadmap.next_phase()
        if nxt:
            parts.append(f"next phase {nxt.id} {nxt.title}"[:90])
    except WccError:
        pass
    checks = len(docs.status_list(pdir, terms.OPEN_CHECKS_HEADING))
    decisions = len(docs.status_list(pdir, terms.OPEN_DECISIONS_HEADING))
    if checks:
        parts.append(f"{checks} manual check(s) open")
    if decisions:
        parts.append(f"{decisions} decision(s) open")
    if (pdir / "phases").is_dir() and any(p.suffix == ".pid" for p in (pdir / "phases").iterdir()):
        from . import progress

        running = [p.stem[len("run-"):] for p in (pdir / "phases").glob("run-*.pid") if progress.alive(pdir, p.stem[len("run-"):])]
        if running:
            parts.append(f"phase {', '.join(running)} is running")
    if project.origin:
        parts.append(project.origin)
    return "; ".join(parts)


def overview(folder: Path) -> List[str]:
    out = [f"Workspace: {folder}"]
    out += [f"- {_project_line(p)}" for p in projects(folder)] or ["- no wcc project in a subfolder"]
    waiting = flight_lines(folder)
    if waiting:
        out.append("In flight:")
        out += [f"- {line}" for line in waiting]
    return out
