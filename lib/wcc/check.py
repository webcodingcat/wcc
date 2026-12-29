"""Mechanical checks of the planning documents and of a phase's test map.

What a rule can decide is decided here; the spec-reviewer and the verifier
judge only what needs reading.
"""

from __future__ import annotations

import os
import re
from collections import Counter
from pathlib import Path
from typing import List, Tuple

from . import docs, entries, terms

PLACEHOLDER_RE = re.compile(r"<(?:[a-z][^<>\n|]*|\.\.\.)>")
FENCE_RE = re.compile(r"^[ \t]*```.*?^[ \t]*```[ \t]*$", re.S | re.M)
SPAN_RE = re.compile(r"`[^`]{0,400}`")
QUOTE_RE = re.compile(r'"[^"\n]*"')


def _without_code(text: str) -> str:
    """Drop fenced blocks, code spans and quoted texts, keeping the line
    count: what stands there is an example or a text of the product, not a
    gap in the document."""
    blank = lambda m: "\n" * m.group(0).count("\n")
    return QUOTE_RE.sub("", SPAN_RE.sub(blank, FENCE_RE.sub(blank, text)))


SKIP_DIRS = {".git", "node_modules", ".project", "vendor", "dist", "build", "target", ".venv", "__pycache__"}

# Documents that must exist once the project has reached a status.
REQUIRED = {
    "IDEA_DONE": ("IDEA.md", "DECISIONS.md", "BACKLOG.md"),
    "SPEC_REVIEW": ("REQUIREMENTS.md", "SPEC.md", "ARCHITECTURE.md", "ROADMAP.md"),
}


def check_documents(pdir: Path) -> Tuple[List[str], List[str]]:
    """Returns (errors, warnings), one line each."""
    errors: List[str] = []
    warnings: List[str] = []
    try:
        status = docs.status_value(pdir)
    except docs.WccError as exc:
        return [str(exc)], warnings
    if status is None:
        return ["STATUS.md is missing"], warnings
    if status not in terms.STATUS_VALUES:
        errors.append(f"STATUS.md: unknown status {status}")
        return errors, warnings

    reached = terms.STATUS_VALUES.index(status)
    for since, names in REQUIRED.items():
        if reached >= terms.STATUS_VALUES.index(since):
            errors += [f"{name} is missing" for name in names if not (pdir / name).exists()]

    for name in ("IDEA.md", "REQUIREMENTS.md", "SPEC.md", "ARCHITECTURE.md", "ROADMAP.md", "UI-SPEC.md"):
        path = pdir / name
        if path.exists():
            text = _without_code(docs.strip_comments(docs.read(path)))
            for number, line in enumerate(text.splitlines(), 1):
                found = PLACEHOLDER_RE.findall(line)
                if found:
                    warnings.append(f"{name}:{number}: placeholder {found[0]}")

    count = docs.state_lines(pdir)
    if count > terms.STATE_LINES_MAX:
        warnings.append(
            f'STATUS.md: "Current state" has {count} lines, at most {terms.STATE_LINES_MAX}: '
            "it holds where the project stands, not what happened"
        )

    if (pdir / "DECISIONS.md").exists():
        _check_decisions(pdir, errors)
        inside = entries.in_format_block(pdir / "DECISIONS.md", entries.DECISION_RE)
        if inside:
            warnings.append(
                f"DECISIONS.md: {inside} entries stand inside the code block that shows the format; "
                "move them below it"
            )
    if (pdir / "REQUIREMENTS.md").exists() and (pdir / "ROADMAP.md").exists():
        _check_coverage(pdir, errors, warnings)
    return errors, warnings


def _check_decisions(pdir: Path, errors: List[str]) -> None:
    lines = docs.strip_comments(docs.read(pdir / "DECISIONS.md")).splitlines()
    titles = [line[3:].strip() for line in lines if line.startswith("## ")]
    for line in lines:
        m = re.match(rf"^- {re.escape(terms.REPLACES_KEY)}\s*(.+)$", line)
        if m:
            target = m.group(1).split("(")[0].strip()
            if target and not target.startswith("<") and target in titles:
                errors.append(f"DECISIONS.md: replaced entry '{target}' is still there; delete it")


def _check_coverage(pdir: Path, errors: List[str], warnings: List[str]) -> None:
    reqs, rows = docs.load_requirements(pdir)
    roadmap = docs.load_roadmap(pdir)

    for req_id, count in Counter(r.id for r in reqs).items():
        if count > 1:
            errors.append(f"REQUIREMENTS.md: {req_id} appears {count} times")
    for req in reqs:
        if req.milestone is None:
            continue
        if req.level is None:
            errors.append(f"REQUIREMENTS.md: {req.id} has no test level")
        elif req.level not in terms.TEST_LEVELS:
            errors.append(f"REQUIREMENTS.md: {req.id} has test level [{req.level}]; allowed: {', '.join(terms.TEST_LEVELS)}")

    known = {r.id for r in reqs}
    planned = {r.id for r in reqs if r.milestone is not None and not r.id.startswith(terms.DOC_CATEGORY + "-")}
    by_row = Counter(row.id for row in rows)
    in_phases = Counter(req_id for phase in roadmap.phases for req_id in phase.requirements)
    finished = set(roadmap.done_lines)

    for req in reqs:
        if req.id not in planned or req.milestone in finished:
            continue
        if by_row[req.id] != 1:
            errors.append(f"REQUIREMENTS.md: {req.id} has {by_row[req.id]} rows in Coverage, expected 1")
        if in_phases[req.id] != 1:
            errors.append(f"ROADMAP.md: {req.id} is named by {in_phases[req.id]} phases, expected 1")
    for row in rows:
        if row.id not in known:
            errors.append(f"REQUIREMENTS.md: Coverage names {row.id}, which is no requirement")
    for phase in roadmap.phases:
        for req_id in phase.requirements:
            if req_id not in known:
                errors.append(f"ROADMAP.md: phase {phase.id} names {req_id}, which is no requirement")
        for row in rows:
            if row.id in phase.requirements and row.phase and row.phase != phase.id:
                errors.append(f"Coverage puts {row.id} in phase {row.phase}, ROADMAP.md in {phase.id}")
        if phase.done or not phase.id.isdigit():
            continue
        if not phase.requirements:
            warnings.append(f"ROADMAP.md: phase {phase.id} names no requirements")
        if not 2 <= phase.criteria <= 5:
            errors.append(f"ROADMAP.md: phase {phase.id} has {phase.criteria} success criteria, expected 2 to 5")


def check_tests(pdir: Path, phase_id: str) -> Tuple[int, List[str]]:
    """Look for every test of a phase's TESTS.md in the code. Returns the
    number of rows and one line per row whose test was not found."""
    path = pdir / "phases" / phase_id / "TESTS.md"
    if not path.exists():
        raise docs.WccError(f"{path} is missing")
    root = pdir.parent
    rows = []
    in_table = is_map = False
    for line in docs.strip_comments(docs.read(path)).splitlines():
        if not line.startswith("|"):
            in_table = False
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not in_table:
            # A table with a head is the test map only when its fourth
            # column is the test; a phase may add tables of its own.
            in_table = True
            is_map = len(cells) < 4 or bool(re.fullmatch(docs.REQ_ID, cells[0])) or cells[3].lower() in ("test", "tests")
        if is_map and len(cells) >= 4 and re.fullmatch(docs.REQ_ID, cells[0]):
            rows.append((cells[0], cells[3].strip("`")))
    missing = []
    cache: dict = {}
    for req_id, test in rows:
        file_part, _, name = test.partition(":")
        if not name:
            file_part, name = "", test
        # A note in brackets after the name, such as its cases, is no name.
        name = re.sub(r"\s*\([^)]*\)", "", name)
        parts = [p for p in re.split(r"[/\s>]+|::", name.strip()) if p]
        if not parts:
            missing.append(f"{req_id}: the row names no test")
            continue
        if file_part.strip():
            target = root / file_part.strip()
            if not target.is_file():
                missing.append(f"{req_id}: {file_part.strip()} does not exist")
                continue
            text = _read(target, cache)
            lost = [p for p in parts if p not in text]
            if lost:
                missing.append(f"{req_id}: {', '.join(lost)} not found in {file_part.strip()}")
        elif not _anywhere(root, parts, cache):
            missing.append(f"{req_id}: {name.strip()} not found in the code")
    return len(rows), missing


def _read(path: Path, cache: dict) -> str:
    if path not in cache:
        try:
            cache[path] = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            cache[path] = ""
    return cache[path]


def _anywhere(root: Path, parts: List[str], cache: dict) -> bool:
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            path = Path(folder) / name
            try:
                if path.stat().st_size > 2_000_000:
                    continue
            except OSError:
                continue
            text = _read(path, cache)
            if all(p in text for p in parts):
                return True
    return False
