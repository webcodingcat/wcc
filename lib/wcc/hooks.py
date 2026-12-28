"""The two hooks of the plugin.

A hook must never disturb a session: every failure ends silently with exit
code 0 and no output.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path
from typing import List, Optional

from . import terms

TAIL_BYTES = 256 * 1024
WARN_TOKENS = 200_000
HANDOVER_TOKENS = 300_000

WARN_TEXT = (
    "wcc: this session's context is at about {size}k tokens. Make sure everything "
    "settled so far is in the files under .project/, and keep the rest of the session "
    "lean: read no file again that you have read, and let agents write their results "
    "to files."
)
HANDOVER_TEXT = (
    "wcc: this session's context is at about {size}k tokens. If you are in a "
    "conversation with the user (/wcc:project outside Build): finish the current step, "
    "then hand over as \"Handover\" in the project skill says. If you are building a "
    "phase: go on, keep every result in the files, and read nothing again that the "
    "files already hold. If you are coordinating Build: go on from phase to phase "
    "as long as the user writes nothing; from their next message on, offer a fresh "
    "session as \"Handing over while coordinating\" in references/build.md says."
)
# A session in a workspace has no `.project/` of its own: what it records
# lies in the projects below, and its handover in the workspace folder.
WORKSPACE_WARN_TEXT = (
    "wcc: this session's context is at about {size}k tokens. Make sure everything "
    "settled so far is in the files under .project/ of the project it concerns, and "
    "keep the rest of the session lean: read no file again that you have read, and "
    "let agents write their results to files."
)
WORKSPACE_HANDOVER_TEXT = (
    "wcc: this session's context is at about {size}k tokens. If you are in a "
    "conversation with the user (/wcc:project outside Build): finish the current step, "
    "then hand over as \"Handover\" in references/workspace.md says. If you are "
    "coordinating Build: go on from phase to phase as long as the user writes nothing; "
    "from their next message on, offer a fresh session as \"Handing over while "
    "coordinating\" in references/build.md says, with HANDOVER.md in the workspace "
    "folder."
)
WORKSPACE_COMPACT_TEXT = (
    "wcc: the context was just compacted, and the summary does not hold the state of "
    "the projects. Before you go on, run `wcc status` in the workspace folder and read "
    "HANDOVER.md there if it exists; then run `wcc --project <folder> status` for the "
    "project you were working in and read again what you were working on in its "
    ".project/. Then continue where the files say the work stands."
)
COMPACT_TEXT = (
    "wcc: the context was just compacted, and the summary does not hold the state of "
    "the project. Before you go on, run `wcc status` and read again what you are "
    "working on: in a conversation the draft documents in .project/ and "
    ".project/HANDOVER.md if it exists; in a phase its PLAN.md and TESTS.md in "
    ".project/phases/<id>/. Then continue where the files say the work stands."
)


def context_tokens(transcript: Path) -> Optional[int]:
    """Input tokens of the last assistant turn in a transcript, read from its
    last 256 KB. The transcript format is not documented, so anything
    unexpected yields None."""
    try:
        with open(transcript, "rb") as handle:
            handle.seek(0, os.SEEK_END)
            size = handle.tell()
            handle.seek(max(0, size - TAIL_BYTES))
            tail = handle.read().decode("utf-8", errors="ignore")
    except OSError:
        return None
    for line in reversed(tail.splitlines()):
        if '"usage"' not in line:
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if not isinstance(entry, dict) or entry.get("type") != "assistant":
            continue
        if entry.get("isSidechain"):
            continue
        usage = (entry.get("message") or {}).get("usage") or {}
        total = sum(
            int(usage.get(key) or 0)
            for key in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
        )
        if total:
            return total
    return None


def _place(data: dict) -> Optional[str]:
    """"project", "workspace" or None for the folder the session was opened in."""
    base = Path(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd())
    if (base / terms.PROJECT_DIR / "STATUS.md").is_file():
        return "project"
    if (base / terms.WORKSPACE_FILE).is_file():
        return "workspace"
    return None


def _levels_file(session_id: str) -> Path:
    base = os.environ.get("CLAUDE_PLUGIN_DATA") or os.path.join(tempfile.gettempdir(), "wcc")
    folder = Path(base) / "context-levels"
    folder.mkdir(parents=True, exist_ok=True)
    safe = "".join(c for c in session_id if c.isalnum() or c in "-_") or "unknown"
    return folder / safe


def _threshold(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, "")) or default
    except ValueError:
        return default


def context_budget(data: dict) -> Optional[dict]:
    place = None if data.get("agent_id") else _place(data)
    if not place:
        return None
    transcript = data.get("transcript_path")
    if not transcript:
        return None
    tokens = context_tokens(Path(transcript))
    if tokens is None:
        return None
    marker = _levels_file(str(data.get("session_id") or ""))
    seen: List[str] = marker.read_text().split(",") if marker.exists() else []
    if tokens >= _threshold("WCC_CONTEXT_HANDOVER_TOKENS", HANDOVER_TOKENS):
        level, text = "HANDOVER", WORKSPACE_HANDOVER_TEXT if place == "workspace" else HANDOVER_TEXT
    elif tokens >= _threshold("WCC_CONTEXT_WARN_TOKENS", WARN_TOKENS):
        level, text = "WARN", WORKSPACE_WARN_TEXT if place == "workspace" else WARN_TEXT
    else:
        return None
    if level in seen:
        return None
    # Reaching the upper level also settles the lower one.
    marker.write_text(",".join(sorted(set(seen) | {level, "WARN"})))
    return {
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": text.format(size=round(tokens / 1000)),
        }
    }


def after_compact(data: dict) -> Optional[dict]:
    place = _place(data)
    if not place:
        return None
    marker = _levels_file(str(data.get("session_id") or ""))
    if marker.exists():
        marker.unlink()
    text = WORKSPACE_COMPACT_TEXT if place == "workspace" else COMPACT_TEXT
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}


HOOKS = {"context-budget": context_budget, "after-compact": after_compact}


def run(name: str) -> int:
    try:
        raw = sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
        result = HOOKS[name](data if isinstance(data, dict) else {})
        if result:
            sys.stdout.write(json.dumps(result))
    except Exception:  # noqa: BLE001 - a broken hook must stay silent
        pass
    return 0


if __name__ == "__main__":
    # The starter calls this module directly: it loads less than the whole
    # command line, and the hook runs often.
    sys.exit(run(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] in HOOKS else 0)
