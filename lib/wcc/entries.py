"""The entries of DECISIONS.md and research/EXPERIMENTS.md: list them, print
one, and remove those a built phase no longer needs.

A decision of a built phase with a low cost of change stands in the code
and its tests; so does an experiment that confirmed what was then built.
What the user decided, what costs more to change, what was refuted and
what an open phase may still use stays.
"""

from __future__ import annotations

import datetime
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

from . import docs
from .docs import WccError

DECISIONS = "DECISIONS.md"
EXPERIMENTS = "research/EXPERIMENTS.md"
ARCHITECTURE = "ARCHITECTURE.md"
DECISION_RE = re.compile(r"^## (\d{4}-\d{2}-\d{2}) +(.*?)\s*$")
EXPERIMENT_RE = re.compile(r"^## (E\d+)\b *(.*?)\s*$")
FIELD_RE = re.compile(r"^- ([A-Z][\w ]*?):\s*(.*)$")
EXPERIMENT_ID = re.compile(r"\bE(\d+)\b")
HIGHEST = "Numbers up to E{n} are used."
HIGHEST_RE = re.compile(r"^Numbers up to E\d+ are used\.\n", re.M)
DAYS = 3
WORTH = 100  # from this many entries on, `wcc status` says that tidying is worth it
# Where an experiment is still named, it is still built on.
CITING = ("ARCHITECTURE.md", "SPEC.md", "ROADMAP.md", "STATUS.md", "REQUIREMENTS.md")


@dataclass
class Entry:
    key: str  # the date of a decision, the number of an experiment
    title: str
    text: str

    def field(self, name: str) -> str:
        for line in self.text.splitlines():
            m = FIELD_RE.match(line)
            if m and m.group(1).lower() == name.lower():
                return m.group(2).strip()
        return ""


def load(path: Path, pattern: re.Pattern) -> Tuple[str, List[Entry]]:
    """The text before the first entry, and the entries."""
    if not path.exists():
        return "", []
    head: List[str] = []
    entries: List[Entry] = []
    fenced = False
    for line in docs.read(path).splitlines(keepends=True):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        m = None if fenced else pattern.match(line.rstrip("\n"))
        if m:
            entries.append(Entry(m.group(1), m.group(2), line))
        elif entries:
            entries[-1].text += line
        else:
            head.append(line)
    return "".join(head), entries


def decisions(pdir: Path) -> List[Entry]:
    return load(pdir / DECISIONS, DECISION_RE)[1]


def experiments(pdir: Path) -> List[Entry]:
    return load(pdir / EXPERIMENTS, EXPERIMENT_RE)[1]


def _has(entry: Entry, words: List[str]) -> bool:
    text = entry.text.lower()
    return all(word.lower() in text for word in words)


def listing(pdir: Path, kind: str, words: List[str]) -> List[str]:
    """One line per entry or section; with words, only those that hold all of them."""
    if kind == "decisions":
        return [f"{e.key} {e.title} [{e.field('Type') or '?'}, {e.field('Cost of change') or '?'}, {e.field('Phase') or '?'}]"
                for e in decisions(pdir) if _has(e, words)]
    if kind == "experiments":
        return [f"{e.key} {e.title} [{e.field('Result') or '?'}; {e.field('Status') or '?'}]"
                for e in experiments(pdir) if _has(e, words)]
    return [f"{'  ' * (level - 2)}{title}" for level, title, text in _sections(pdir)
            if all(w.lower() in text.lower() for w in words)]


def _sections(pdir: Path) -> List[Tuple[int, str, str]]:
    """The sections of ARCHITECTURE.md of the second and third level, each with its text."""
    path = pdir / ARCHITECTURE
    if not path.exists():
        return []
    out: List[List] = []
    fenced = False
    for line in docs.read(path).splitlines(keepends=True):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        m = None if fenced else docs.HEADING_RE.match(line.rstrip("\n"))
        if m and len(m.group(1)) in (2, 3):
            out.append([len(m.group(1)), m.group(2), line])
        elif out:
            out[-1][2] += line
    for i, (level, _title, _text) in enumerate(out):
        if level == 2:  # a chapter holds its sections
            for sub_level, _t, sub_text in out[i + 1:]:
                if sub_level == 2:
                    break
                out[i][2] += sub_text
    return [(level, title, text) for level, title, text in out]


def show(pdir: Path, key: str) -> str:
    """One entry: an experiment by its number, a requirement by its ID,
    a decision or a section of ARCHITECTURE.md by words of its title."""
    if re.fullmatch(r"E\d+", key):
        for entry in experiments(pdir):
            if entry.key == key:
                return entry.text.rstrip() + "\n"
        raise WccError(f"no entry {key} in {EXPERIMENTS}; it may have been tidied away, the git history has it")
    if re.fullmatch(docs.REQ_ID, key):
        path = pdir / "REQUIREMENTS.md"
        for line in (docs.read(path).splitlines() if path.exists() else []):
            if re.match(rf"- {re.escape(key)}\b", line):
                return line + "\n"
        raise WccError(f"no requirement {key} in REQUIREMENTS.md")
    words = key.lower().split()
    found = [e.text for e in decisions(pdir) if all(w in f"{e.key} {e.title}".lower() for w in words)]
    found += [text for _level, title, text in _sections(pdir) if all(w in title.lower() for w in words)]
    if not found:
        raise WccError(f"no decision and no section of {ARCHITECTURE} has '{key}' in its title; `wcc list decisions <word>` searches the entries")
    if len(found) > 5:
        raise WccError(f"{len(found)} titles have '{key}'; name more of the title")
    return "\n".join(text.rstrip() + "\n" for text in found)


def next_experiment(pdir: Path) -> str:
    path = pdir / EXPERIMENTS
    text = docs.read(path) if path.exists() else ""
    return f"E{max((int(n) for n in EXPERIMENT_ID.findall(text)), default=0) + 1}"


def _built(pdir: Path):
    roadmap = docs.load_roadmap(pdir) if (pdir / "ROADMAP.md").exists() else None

    def built(phase_id: str) -> bool:
        if roadmap is None:
            return False
        try:
            return roadmap.find(phase_id).done
        except WccError:
            return True  # no entry any more: a released milestone
    return built


def _open_phase_text(pdir: Path) -> str:
    """What the folders of phases not done yet say: their plans may name an experiment."""
    built = _built(pdir)
    text = ""
    for folder in sorted((pdir / "phases").glob("*")) if (pdir / "phases").is_dir() else []:
        if folder.is_dir() and not built(folder.name):
            for path in folder.glob("*.md"):
                text += docs.read(path)
    return text


def decisions_to_go(pdir: Path) -> Tuple[List[Entry], List[Entry]]:
    """Decisions and assumptions of built phases with a low cost of change
    that do not name the user; and the rest."""
    built = _built(pdir)
    go, stay = [], []
    for entry in decisions(pdir):
        phase = re.fullmatch(r"phase (\S+)", entry.field("Phase"))
        low = entry.field("Cost of change").lower().startswith("low")
        kind = entry.field("Type") in ("decision", "assumption")
        named = re.search(r"\buser\b", entry.text, re.I)
        (go if phase and low and kind and not named and built(phase.group(1)) else stay).append(entry)
    return go, stay


def experiments_to_go(pdir: Path, days: int, today: Optional[datetime.date] = None) -> Tuple[List[Entry], List[Entry]]:
    """Superseded experiments, and confirmed ones nothing names any more
    that were checked more than `days` days ago; and the rest."""
    today = today or datetime.date.today()
    cited = _open_phase_text(pdir)
    for name in CITING:
        if (pdir / name).exists():
            cited += docs.read(pdir / name)
    cited_ids = {f"E{n}" for n in EXPERIMENT_ID.findall(cited)}
    go, stay = [], []
    for entry in experiments(pdir):
        status, result = entry.field("Status").lower(), entry.field("Result").lower()
        if status.startswith("superseded"):
            go.append(entry)
            continue
        date = re.search(r"\d{4}-\d{2}-\d{2}", entry.field("Checked on"))
        try:
            age = (today - datetime.date.fromisoformat(date.group(0))).days if date else None
        except ValueError:
            age = None
        old = days <= 0 or (age is not None and age >= days)
        plain = status.strip() == "valid" and result.startswith("confirmed")
        (go if plain and old and entry.key not in cited_ids else stay).append(entry)
    return go, stay


def _rewrite(path: Path, pattern: re.Pattern, keep: List[Entry], note: str = "") -> None:
    head, _ = load(path, pattern)
    if note:
        head = HIGHEST_RE.sub("", head).rstrip("\n") + f"\n\n{note}\n\n"
    docs.write(path, head + "".join(e.text for e in keep))


def tidy(pdir: Path, yes: bool, days: int = DAYS, names: bool = False) -> List[str]:
    """Says what can go, and with `yes` removes it."""
    d_go, d_stay = decisions_to_go(pdir)
    e_go, e_stay = experiments_to_go(pdir, days)
    verb = "removed" if yes else "can go"
    out = []
    for label, go, stay in (("decisions of built phases with a low cost of change", d_go, d_stay),
                            ("experiments that are superseded, or confirmed and named nowhere any more", e_go, e_stay)):
        size = sum(len(e.text.encode()) for e in go) // 1024
        out.append(f"{verb}: {len(go)} {label} ({size} KB); {len(stay)} stay")
        if names:
            out += [f"  {e.key} {e.title}" for e in go]
    if yes:
        if d_go:
            _rewrite(pdir / DECISIONS, DECISION_RE, d_stay)
        if e_go:
            highest = max(int(n) for n in EXPERIMENT_ID.findall(docs.read(pdir / EXPERIMENTS)))
            _rewrite(pdir / EXPERIMENTS, EXPERIMENT_RE, e_stay, HIGHEST.format(n=highest))
    elif d_go or e_go:
        out.append("`wcc tidy --yes` removes them; the git history keeps them")
    return out


def tidy_count(pdir: Path) -> Tuple[int, int]:
    return len(decisions_to_go(pdir)[0]), len(experiments_to_go(pdir, DAYS)[0])
