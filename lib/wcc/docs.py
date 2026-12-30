"""Parsers and rewriters for the planning documents in `.project/`.

Every function reads the file from disk when it is called: another session
may have changed it since the caller last looked.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import terms

REQ_ID = r"[A-Z][A-Z0-9]*-\d+"
ENTRY_RE = re.compile(r"^- \[(?P<mark>[ x!])\] (?P<id>\d{2,}|[FBTN]\d+)\b ?(?P<rest>.*)$")
HEADING_RE = re.compile(r"^(#{1,6}) +(.*?)\s*$")
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)


class WccError(Exception):
    """A problem to show the caller in one line."""


def project_dir(start: Optional[str] = None) -> Path:
    """The `.project/` folder of the project the call is made in."""
    base = Path(start or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()
    for folder in (base, *base.parents):
        candidate = folder / terms.PROJECT_DIR
        if candidate.is_dir():
            return candidate
    raise WccError(f"no {terms.PROJECT_DIR}/ folder in {base} or above it")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write(path: Path, text: str) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def strip_comments(text: str) -> str:
    """Remove HTML comments, keeping the line count."""
    return COMMENT_RE.sub(lambda m: "\n" * m.group(0).count("\n"), text)


def section(lines: List[str], heading: str) -> Tuple[int, int]:
    """Line range (start, end) of the body under a heading that starts with
    `heading`, up to the next heading of the same or a higher level.
    Returns (-1, -1) when the heading is missing."""
    level = len(heading) - len(heading.lstrip("#"))
    for i, line in enumerate(lines):
        if line.startswith(heading):
            end = len(lines)
            for j in range(i + 1, len(lines)):
                m = HEADING_RE.match(lines[j])
                if m and len(m.group(1)) <= level:
                    end = j
                    break
            return i + 1, end
    return -1, -1


# --- STATUS.md ---------------------------------------------------------------


def status_value(pdir: Path) -> Optional[str]:
    path = pdir / "STATUS.md"
    if not path.exists():
        return None
    for line in read(path).splitlines():
        if line.startswith(terms.STATUS_PREFIX):
            return line[len(terms.STATUS_PREFIX):].strip()
        if line.strip():
            break
    raise WccError(f"STATUS.md does not start with '{terms.STATUS_PREFIX} <value>'")


def set_status(pdir: Path, value: str, force: bool = False) -> Optional[str]:
    """Set the first line of STATUS.md. Returns the earlier value."""
    if value not in terms.STATUS_VALUES:
        raise WccError(f"unknown status {value}; allowed: {', '.join(terms.STATUS_VALUES)}")
    path = pdir / "STATUS.md"
    old = status_value(pdir)
    if old == value:
        return old
    allowed = terms.TRANSITIONS.get(old, ())
    if value not in allowed and not force:
        raise WccError(
            f"{old} -> {value} is no allowed change (from {old}: {', '.join(allowed) or 'none'}); "
            "pass --force if it is meant"
        )
    if value == "DONE" and not force:
        waiting = status_list(pdir, terms.OPEN_CHECKS_HEADING)
        if waiting:
            raise WccError(
                f"{len(waiting)} manual check(s) are open: {'; '.join(w[:60] for w in waiting)}. "
                "A milestone is done when the user has answered them; pass --force only on the user's word"
            )
    lines = read(path).splitlines()
    for i, line in enumerate(lines):
        if line.startswith(terms.STATUS_PREFIX):
            lines[i] = f"{terms.STATUS_PREFIX} {value}"
            break
    write(path, "\n".join(lines) + "\n")
    return old


def status_field(pdir: Path, name: str) -> Optional[str]:
    """A `- <name>: <value>` line of "Current state"."""
    path = pdir / "STATUS.md"
    if not path.exists():
        return None
    lines = strip_comments(read(path)).splitlines()
    start, end = section(lines, terms.CURRENT_STATE_HEADING)
    for line in lines[start:end] if start >= 0 else []:
        m = re.match(rf"^- {re.escape(name)}:\s*(.*)$", line)
        if m:
            value = m.group(1).strip()
            return None if value in ("", "-") else value
    return None


def state_lines(pdir: Path) -> int:
    """How many lines "Current state" holds, its fields included."""
    path = pdir / "STATUS.md"
    if not path.exists():
        return 0
    lines = strip_comments(read(path)).splitlines()
    start, end = section(lines, terms.CURRENT_STATE_HEADING)
    return sum(1 for line in lines[start:end] if line.startswith("- ")) if start >= 0 else 0


def status_list(pdir: Path, heading: str) -> List[str]:
    """Top-level list items under a heading of STATUS.md, without `- none`."""
    path = pdir / "STATUS.md"
    if not path.exists():
        return []
    lines = strip_comments(read(path)).splitlines()
    start, end = section(lines, heading)
    if start < 0:
        return []
    items = [line[2:].strip() for line in lines[start:end] if line.startswith("- ")]
    return [item for item in items if item and item != "none"]


# --- ROADMAP.md --------------------------------------------------------------


@dataclass
class Phase:
    id: str
    mark: str  # " ", "x" or "!"
    title: str
    start: int  # first line of the entry
    end: int  # line after the entry
    milestone: Optional[int]
    requirements: List[str] = field(default_factory=list)
    criteria: int = 0

    @property
    def done(self) -> bool:
        return self.mark == "x"


@dataclass
class Roadmap:
    lines: List[str]
    phases: List[Phase]
    milestones: Dict[int, Tuple[int, int]]  # number -> body line range
    done_lines: Dict[int, str]  # number -> text of its `Done:` line

    def current_milestone(self) -> Optional[int]:
        for phase in self.phases:
            if not phase.done and phase.milestone is not None:
                return phase.milestone
        return max(self.milestones) if self.milestones else None

    def next_phase(self) -> Optional[Phase]:
        current = self.current_milestone()
        for phase in self.phases:
            if phase.milestone == current and not phase.done:
                return phase
        return None

    def find(self, phase_id: str) -> Phase:
        for phase in self.phases:
            if phase.id == phase_id:
                return phase
        raise WccError(f"no phase {phase_id} in ROADMAP.md")


def load_roadmap(pdir: Path) -> Roadmap:
    path = pdir / "ROADMAP.md"
    if not path.exists():
        raise WccError("ROADMAP.md is missing")
    lines = read(path).splitlines()
    visible = strip_comments("\n".join(lines)).splitlines()
    visible += [""] * (len(lines) - len(visible))
    milestones: Dict[int, Tuple[int, int]] = {}
    done_lines: Dict[int, str] = {}
    phases: List[Phase] = []
    current: Optional[int] = None
    i = 0
    while i < len(visible):
        line = visible[i]
        heading = HEADING_RE.match(line)
        if heading:
            m = re.match(r"Milestone (\d+)", heading.group(2)) if len(heading.group(1)) == 2 else None
            current = int(m.group(1)) if m else None
            if current is not None:
                _, end = section(visible, line)
                milestones[current] = (i + 1, end)
            i += 1
            continue
        if current is not None and line.strip().startswith(terms.DONE_KEY):
            done_lines[current] = line.strip()
        entry = ENTRY_RE.match(line)
        if entry and current is not None:
            end = i + 1
            while end < len(visible) and not visible[end].startswith("- [") and not HEADING_RE.match(visible[end]):
                end += 1
            while end > i + 1 and not visible[end - 1].strip():
                end -= 1
            body = " ".join(part.strip() for part in visible[i:end])
            rest = entry.group("rest")
            # The title of a phase with a letter begins with its kind and a
            # colon ("Tooling: fast tests"); what follows is the title.
            ends = r"\. |\s\(|:?\s" + re.escape(terms.REQUIREMENTS_KEY) if entry.group("id")[0].isalpha() else r"[.:] |\s\("
            title = re.split(ends, rest, maxsplit=1)[0].strip().rstrip(".:")
            if entry.group("mark") == "x":
                tail = re.search(r"\(([^()]*)\)\s*$", body)
                reqs = re.findall(REQ_ID, tail.group(1)) if tail else []
            else:
                m = re.search(rf"{re.escape(terms.REQUIREMENTS_KEY)}(.*?)(?:\.\s|\.$|$)", body)
                reqs = re.findall(REQ_ID, m.group(1)) if m else []
            criteria = sum(1 for part in visible[i:end] if re.match(r"^\s+\d+\.\s+\S", part))
            phases.append(Phase(entry.group("id"), entry.group("mark"), title, i, end, current, reqs, criteria))
            i = end
            continue
        i += 1
    return Roadmap(lines, phases, milestones, done_lines)


def next_id(pdir: Path, kind: str) -> str:
    """The next free phase number (`phase`), or the next F, B, T, N or Q number."""
    if kind == "Q":
        text = read(pdir / "STATUS.md") if (pdir / "STATUS.md").exists() else ""
        text += read(pdir / "DECISIONS.md") if (pdir / "DECISIONS.md").exists() else ""
        numbers = [int(n) for n in re.findall(r"\bQ(\d+)\b", text)]
        return f"Q{max(numbers, default=0) + 1}"
    roadmap = load_roadmap(pdir)
    done_text = " ".join(roadmap.done_lines.values())
    if kind == "phase":
        numbers = [int(p.id) for p in roadmap.phases if p.id.isdigit()]
        numbers += [int(n) for n in re.findall(r"(?<![\w.-])(\d{2,})(?![\w.])", done_text.split(";")[0])]
        return f"{max(numbers, default=0) + 1:02d}"
    if kind in terms.PHASE_KINDS:
        numbers = [int(p.id[1:]) for p in roadmap.phases if p.id.startswith(kind)]
        numbers += [int(n) for n in re.findall(rf"\b{kind}(\d+)\b", done_text)]
        return f"{kind}{max(numbers, default=0) + 1}"
    raise WccError("next-id takes phase, F, B, T, N or Q")


def _status_lines(pdir: Path, values: dict) -> None:
    """Set `- <name>: <value>` lines of STATUS.md that exist."""
    path = pdir / "STATUS.md"
    lines = read(path).splitlines()
    for i, raw in enumerate(lines):
        for name, value in values.items():
            if raw.startswith(f"- {name}:"):
                lines[i] = f"- {name}: {value}"
    write(path, "\n".join(lines) + "\n")


def phase_done(pdir: Path, phase_id: str, text: Optional[str] = None, did: Optional[str] = None) -> str:
    """Replace the full entry of one phase with one checked line and mark its
    requirements done in "Coverage". With `did`, what the phase built in a
    sentence or two, also set "Last done" and "Next" in STATUS.md. Returns
    the new line."""
    roadmap = load_roadmap(pdir)
    phase = roadmap.find(phase_id)
    milestone = phase.milestone
    if text is None:
        ids = f" ({', '.join(phase.requirements)})" if phase.requirements else ""
        text = f"{phase.title}{ids}"
    line = f"- [x] {phase.id} {text.strip()}"
    lines = roadmap.lines[: phase.start] + [line] + roadmap.lines[phase.end :]
    write(pdir / "ROADMAP.md", "\n".join(lines) + "\n")
    _coverage_done(pdir, phase_id)
    if did:
        after = next((p for p in load_roadmap(pdir).phases if p.milestone == milestone and not p.done), None)
        following = f"{after.id} {after.title}" if after else f"all phases of milestone {milestone} are built"
        _status_lines(pdir, {"Last done": f"{phase.id} {did.strip()}", "Next": following})
    return line


def insert_phase(pdir: Path, kind: str, title: str) -> str:
    """Insert an F, B, T or N phase before the first phase of the current
    milestone that has not started, or after the last one. Returns its ID."""
    if kind not in terms.PHASE_KINDS:
        raise WccError("insert-phase takes F, B, T or N")
    new_id = next_id(pdir, kind)
    roadmap = load_roadmap(pdir)
    current = roadmap.current_milestone()
    if current is None:
        raise WccError("ROADMAP.md has no milestone")
    own = [p for p in roadmap.phases if p.milestone == current]
    at = None
    for phase in own:
        if not phase.done and not (pdir / "phases" / phase.id / "PLAN.md").exists():
            at = phase.start
            break
    if at is None:
        at = own[-1].end if own else roadmap.milestones[current][1]
    lines = roadmap.lines[:at] + [f"- [ ] {new_id} {title.strip()}"] + roadmap.lines[at:]
    write(pdir / "ROADMAP.md", "\n".join(lines) + "\n")
    return new_id


# --- REQUIREMENTS.md ---------------------------------------------------------


@dataclass
class Requirement:
    id: str
    text: str
    level: Optional[str]
    milestone: Optional[int]  # None under "Later"
    line: int


@dataclass
class CoverageRow:
    id: str
    phase: str
    done: str
    line: int


def load_requirements(pdir: Path) -> Tuple[List[Requirement], List[CoverageRow]]:
    path = pdir / "REQUIREMENTS.md"
    if not path.exists():
        raise WccError("REQUIREMENTS.md is missing")
    lines = strip_comments(read(path)).splitlines()
    reqs: List[Requirement] = []
    rows: List[CoverageRow] = []
    area: object = None  # int milestone, "later", "coverage" or None
    i = 0
    while i < len(lines):
        line = lines[i]
        heading = HEADING_RE.match(line)
        if heading and len(heading.group(1)) == 2:
            name = heading.group(2)
            m = re.match(r"Milestone (\d+)", name)
            if m:
                area = int(m.group(1))
            elif line.startswith(terms.LATER_HEADING):
                area = "later"
            elif line.startswith(terms.COVERAGE_HEADING):
                area = "coverage"
            else:
                area = None
        elif area == "coverage" and line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if cells and re.fullmatch(REQ_ID, cells[0]):
                cells += ["", ""]
                rows.append(CoverageRow(cells[0], cells[1], cells[2], i))
        elif area in ("later",) or isinstance(area, int):
            m = re.match(rf"^- ({REQ_ID})\b\s*(.*)$", line)
            if m:
                text = m.group(2)
                j = i + 1
                while j < len(lines) and lines[j].startswith("  ") and lines[j].strip():
                    text += " " + lines[j].strip()
                    j += 1
                # the level ends the line; a note may follow it
                level = re.search(r"\[([a-z0-9 |]+)\]\s*$", text) or re.search(
                    r"\[(" + "|".join(terms.TEST_LEVELS) + r")\]", text
                )
                reqs.append(
                    Requirement(
                        m.group(1),
                        text,
                        level.group(1).strip() if level else None,
                        area if isinstance(area, int) else None,
                        i,
                    )
                )
                i = j
                continue
        i += 1
    return reqs, rows


def _coverage_done(pdir: Path, phase_id: str) -> None:
    path = pdir / "REQUIREMENTS.md"
    if not path.exists():
        return
    lines = read(path).splitlines()
    start, end = section(lines, terms.COVERAGE_HEADING)
    if start < 0:
        return
    changed = False
    for i in range(start, end):
        if not lines[i].startswith("|"):
            continue
        cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
        if len(cells) >= 2 and re.fullmatch(REQ_ID, cells[0]) and cells[1] == phase_id:
            cells = (cells + [""])[:3]
            cells[2] = "x"
            lines[i] = "| " + " | ".join(cells) + " |"
            changed = True
    if changed:
        write(path, "\n".join(lines) + "\n")


# --- BACKLOG.md --------------------------------------------------------------


def backlog_items(pdir: Path) -> List[Tuple[int, int, str, str]]:
    """Open items as (start, end, severity, text)."""
    path = pdir / "BACKLOG.md"
    if not path.exists():
        return []
    lines = strip_comments(read(path)).splitlines()
    items = []
    i = 0
    while i < len(lines):
        m = re.match(r"^- \[ \] (\w+): (.*)$", lines[i])
        if m and m.group(1) in terms.SEVERITIES:
            j = i + 1
            while j < len(lines) and lines[j].startswith("  ") and lines[j].strip():
                j += 1
            items.append((i, j, m.group(1), " ".join(l.strip() for l in lines[i:j])[6:]))
            i = j
            continue
        i += 1
    return items


def backlog_drop(pdir: Path, needle: str) -> str:
    """Delete the one open item whose text contains `needle`."""
    hits = [item for item in backlog_items(pdir) if needle.lower() in item[3].lower()]
    if len(hits) != 1:
        raise WccError(f"'{needle}' matches {len(hits)} backlog items; it must match exactly one")
    start, end, _, text = hits[0]
    path = pdir / "BACKLOG.md"
    lines = read(path).splitlines()
    write(path, "\n".join(lines[:start] + lines[end:]) + "\n")
    return text


# --- phases/<id>/PLAN.md -----------------------------------------------------


def plan_tick(pdir: Path, plan_id: str) -> int:
    """Check a plan (`03-02`) and its tasks. Returns the number of boxes set."""
    phase_id = plan_id.rsplit("-", 1)[0]
    path = pdir / "phases" / phase_id / "PLAN.md"
    if not path.exists():
        raise WccError(f"{path} is missing")
    lines = read(path).splitlines()
    head = re.compile(rf"^- \[[ !]\] {re.escape(plan_id)}\b")
    for i, line in enumerate(lines):
        if head.match(line):
            lines[i] = re.sub(r"^- \[[ !]\]", "- [x]", line)
            count = 1
            j = i + 1
            while j < len(lines) and (lines[j].startswith("  ") or not lines[j].strip()):
                if re.match(r"^\s+- \[ \]", lines[j]):
                    lines[j] = lines[j].replace("- [ ]", "- [x]", 1)
                    count += 1
                j += 1
            write(path, "\n".join(lines) + "\n")
            return count
    if any(re.match(rf"^- \[x\] {re.escape(plan_id)}\b", line) for line in lines):
        return 0
    raise WccError(f"no plan {plan_id} in {path}")
