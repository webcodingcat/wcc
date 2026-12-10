"""What a phase that runs in a process of its own is doing.

Build starts a phase with `claude -p --output-format stream-json --verbose`
and writes that stream to `phases/run-<id>.jsonl`. This module reads it:
the lines the phase says, the agents it starts and their ends, and the
result. Nothing here asks the running phase anything.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import signal
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from .docs import WccError, read, write

STEP_MARK = "STEP:"
QUIET_MINUTES = 20


@dataclass
class Event:
    at: Optional[float]
    kind: str  # say | step | agent | done
    text: str


@dataclass
class Run:
    phase: str
    path: Path
    events: List[Event] = field(default_factory=list)
    running: Dict[str, Event] = field(default_factory=dict)
    started: Optional[float] = None
    result: Optional[str] = None
    is_error: bool = False
    session_id: Optional[str] = None

    @property
    def steps(self) -> List[Event]:
        return [e for e in self.events if e.kind == "step"]

    @property
    def last_activity(self) -> float:
        return self.path.stat().st_mtime


def _when(row: dict) -> Optional[float]:
    stamp = row.get("timestamp") or row.get("written_at")
    if not isinstance(stamp, str):
        return None
    try:
        return datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _one_line(text: str, limit: int = 200) -> str:
    line = " ".join(text.split())
    return line if len(line) <= limit else line[: limit - 1] + "…"


def run_file(pdir: Path, phase: Optional[str] = None) -> Path:
    folder = pdir / "phases"
    if phase:
        path = folder / f"run-{phase}.jsonl"
        if not path.exists():
            raise WccError(f"{path} is missing: phase {phase} was not started in a process of its own")
        return path
    files = sorted(folder.glob("run-*.jsonl"), key=lambda p: p.stat().st_mtime)
    if not files and list(folder.glob("run-*.json")):
        raise WccError("the running phase was started without an event stream (run-<id>.json); "
                       "phases started from now on write run-<id>.jsonl")
    if not files:
        raise WccError(f"no run-<id>.jsonl in {folder}: no phase was started in a process of its own")
    return files[-1]


def load(path: Path) -> Run:
    run = Run(phase=path.stem[len("run-") :], path=path)
    seen = set()
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(raw)
        except ValueError:
            continue  # a line still being written
        if not isinstance(row, dict):
            continue
        at = _when(row)
        if at and run.started is None:
            run.started = at
        run.session_id = row.get("session_id") or run.session_id
        kind, sub = row.get("type"), row.get("subtype")
        if run.result is not None and (kind == "assistant" or sub == "task_started"):
            # a result in the middle: a background task woke the process again
            run.result, run.is_error = None, False
            run.events = [e for e in run.events if e.kind != "done"]
        if kind == "assistant" and not row.get("parent_tool_use_id"):
            for block in (row.get("message") or {}).get("content") or []:
                if isinstance(block, dict) and block.get("type") == "text" and block.get("text", "").strip():
                    _say(run, at, block["text"])
        elif kind == "system" and sub == "task_started" and row.get("subagent_type"):
            task, what = row.get("task_id") or "", row.get("description") or ""
            if task in seen:
                # an agent that is continued keeps its first description: show what it was sent
                what = "continued - " + (row.get("prompt") or "").split(". ")[0].strip().rstrip(".")
            seen.add(task)
            event = Event(at, "agent", f"{row['subagent_type']}: {_one_line(what, 80)}")
            run.running[task] = event
            run.events.append(Event(at, "agent", "> " + event.text))
        elif kind == "system" and sub == "task_notification":
            event = run.running.pop(row.get("task_id") or "", None)
            if event:
                run.events.append(Event(at, "agent", f"< {event.text} ({row.get('status') or 'ended'})"))
        elif kind == "result":
            run.result = row.get("result") if isinstance(row.get("result"), str) else ""
            run.is_error = bool(row.get("is_error"))
            run.events = [e for e in run.events if e.kind != "done"]
            run.events.append(Event(at, "done", "the process ended" + (" with an error" if run.is_error else "")))
    return run


def _say(run: Run, at: Optional[float], text: str) -> None:
    for line in text.splitlines():
        if line.strip().startswith(STEP_MARK):
            run.events.append(Event(at, "step", _one_line(line.strip()[len(STEP_MARK) :])))
            return
    run.events.append(Event(at, "say", _one_line(text.strip().splitlines()[0])))


def plans(pdir: Path, phase: str) -> Optional[str]:
    path = pdir / "phases" / phase / "PLAN.md"
    if not path.exists():
        return None
    heads = re.findall(rf"^- \[([ x!])\] {re.escape(phase)}-\d+\b", read(path), flags=re.M)
    if not heads:
        return None
    text = f"{heads.count('x')} of {len(heads)} done"
    return text + (f", {heads.count('!')} blocked" if "!" in heads else "")


def _clock(at: Optional[float]) -> str:
    return datetime.fromtimestamp(at).strftime("%H:%M") if at else "--:--"


def _minutes(seconds: float) -> str:
    minutes = int(max(seconds, 0) // 60)
    return f"{minutes} min" if minutes < 120 else f"{minutes // 60} h {minutes % 60} min"


def line(event: Event) -> str:
    mark = {"step": "== ", "done": "== "}.get(event.kind, "")
    return f"{_clock(event.at)} {mark}{event.text}"


def summary(pdir: Path, run: Run, now: Optional[float] = None) -> List[str]:
    now = now or time.time()
    out = []
    if run.result is None:
        head = f"Phase {run.phase}: running"
        if run.started:
            head += f" since {_clock(run.started)} ({_minutes(now - run.started)})"
        out.append(f"{head}, last activity {_minutes(now - run.last_activity)} ago")
    else:
        out.append(f"Phase {run.phase}: the process ended" + (" with an error" if run.is_error else ""))
    done = plans(pdir, run.phase)
    if done:
        out.append(f"Plans: {done}")
    if run.result is None and run.running:
        agents = [f"{e.text} ({_minutes(now - e.at)})" if e.at else e.text for e in run.running.values()]
        out.append("Agents running: " + "; ".join(agents))
    return out


def show(pdir: Path, phase: Optional[str], lines: int) -> List[str]:
    run = load(run_file(pdir, phase))
    return summary(pdir, run) + [line(e) for e in run.events[-lines:]]


def result(pdir: Path, phase: Optional[str]) -> List[str]:
    run = load(run_file(pdir, phase))
    if run.result is None:
        return [f"Phase {run.phase}: still running, no result yet"]
    return [run.result.strip() or "(empty result)", f"Session: {run.session_id or 'unknown'}"]


def follow(pdir: Path, phase: Optional[str], lines: int, poll: float = 2.0) -> None:
    path = run_file(pdir, phase)
    run = load(path)
    for text in summary(pdir, run) + [line(e) for e in run.events[-lines:]]:
        print(text, flush=True)
    shown, quiet_said = len(run.events), 0.0
    while run.result is None:
        time.sleep(poll)
        run = load(path)
        for event in run.events[shown:]:
            print(line(event), flush=True)
        shown = len(run.events)
        quiet = time.time() - max(run.last_activity, quiet_said)
        if quiet >= QUIET_MINUTES * 60:
            quiet_said = time.time()
            print(f"{_clock(quiet_said)} .. no activity for {_minutes(quiet_said - run.last_activity)}", flush=True)


def start(pdir: Path, phase: str, model: str, permission_mode: str, resume: Optional[str] = None,
          say: Optional[str] = None, command: Optional[List[str]] = None, language: Optional[str] = None) -> int:
    """Starts the process that builds one phase, detached, and returns its pid."""
    folder = pdir / "phases"
    folder.mkdir(exist_ok=True)
    if alive(pdir, phase):
        raise WccError(f"phase {phase} is already running (pid {_pid(pdir, phase)})")
    if command is None:
        claude = shutil.which("claude")
        if not claude:
            raise WccError("no `claude` command on the PATH: build the phase in this session")
        plugin = Path(__file__).resolve().parents[2]
        prompt = say or f"Build phase {phase} of this project with the wcc phase skill."
        if language:
            prompt += f" The user reads the lines you say while you work: write them in {language}."
        command = [claude, "-p", prompt, "--name", f"wcc-phase-{phase}", "--model", model,
                   "--permission-mode", permission_mode, "--plugin-dir", str(plugin),
                   "--output-format", "stream-json", "--verbose"]
        if resume:
            command += ["--resume", resume]
    mode = "ab" if resume else "wb"
    with open(folder / f"run-{phase}.jsonl", mode) as out, open(folder / f"run-{phase}.err", mode) as err:
        process = subprocess.Popen(command, cwd=pdir.parent, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                   start_new_session=True)
    write(folder / f"run-{phase}.pid", f"{process.pid}\n")
    (folder / f"run-{phase}.seen").unlink(missing_ok=True)
    return process.pid


def _pid(pdir: Path, phase: str) -> Optional[int]:
    try:
        return int(read(pdir / "phases" / f"run-{phase}.pid").strip())
    except (OSError, ValueError):
        return None


def alive(pdir: Path, phase: str) -> bool:
    pid = _pid(pdir, phase)
    if not pid:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:  # our own child that has ended stays a zombie until it is collected
        return os.waitpid(pid, os.WNOHANG) == (0, 0)
    except ChildProcessError:
        return True


def stop(pdir: Path, phase: str) -> bool:
    pid = _pid(pdir, phase)
    if not pid or not alive(pdir, phase):
        return False
    try:
        os.killpg(pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        os.kill(pid, signal.SIGTERM)
    return True


def wait(pdir: Path, phase: Optional[str], quiet_minutes: int = QUIET_MINUTES, poll: float = 5.0,
         echo=None, settle: float = 60.0) -> List[str]:
    """Returns when the phase's process ended, or when it went quiet.

    A process that has given its fixed result and says nothing for `settle`
    seconds is only waiting for something it left behind (a wake-up it
    scheduled); it is stopped, so the result stands and nobody waits for it.

    `echo` gets every new line as it happens: the app shows the output of a
    running background command, so the user reads along without a turn."""
    path = run_file(pdir, phase)
    seen_path = path.with_suffix(".seen")
    try:
        seen = json.loads(read(seen_path))
        shown, quiet_said = int(seen.get("shown", 0)), float(seen.get("quiet", 0))
    except (OSError, ValueError, AttributeError, TypeError):
        shown, quiet_said = 0, 0.0
    while True:
        run = load(path)
        if echo:
            for event in run.events[shown:]:
                done = plans(pdir, run.phase) if event.kind == "step" else None
                echo(line(event) + (f" [plans: {done}]" if done else ""))
        shown = len(run.events)
        has_pid = _pid(pdir, run.phase) is not None
        ended = not alive(pdir, run.phase) if has_pid else run.result is not None
        if (not ended and run.result is not None and re.search(r"^PHASE \S+:", run.result, re.M)
                and time.time() - run.last_activity >= settle):
            stop(pdir, run.phase)
            ended = True
        if ended:
            if run.result is None:
                return [f"Phase {run.phase}: the process ended without a result"] + [line(e) for e in run.events[-5:]]
            return [f"Phase {run.phase}: the process ended" + (" with an error" if run.is_error else ""),
                    run.result.strip() or "(empty result)", f"Session: {run.session_id or 'unknown'}"]
        if time.time() - max(run.last_activity, quiet_said) >= quiet_minutes * 60:
            write(seen_path, json.dumps({"quiet": time.time(), "shown": shown}) + "\n")
            out = summary(pdir, run)
            out[0] += " - it may hang"
            return out + [line(e) for e in run.events[-3:]]
        time.sleep(poll)
