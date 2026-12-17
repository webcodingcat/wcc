"""What a phase that runs in a process of its own is doing.

Build starts a phase with `claude -p --output-format stream-json --verbose`
and writes that stream to `phases/run-<id>.jsonl`. This module reads it:
the lines the phase says, the agents it starts and their ends, and the
result. Nothing here asks the running phase anything.

A row of type "result" ends an answer, not the process: one that waits for
an agent or a test run writes many of them and works on. The process ended
when its pid is gone; only without a pid file does a result count as the end.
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
WINDOWS = os.name == "nt"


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
    result_at: Optional[float] = None
    is_error: bool = False
    waiting: bool = False  # answered, and nothing new begun since
    ended: bool = False
    session_id: Optional[str] = None

    @property
    def steps(self) -> List[Event]:
        return [e for e in self.events if e.kind == "step"]

    @property
    def ending(self) -> str:
        if self.result is None:
            return "the process ended without a result"
        return "the process ended" + (" with an error" if self.is_error else "")

    @property
    def history(self) -> List[Event]:
        """The events, with the end of the process as the last one once it ended."""
        return self.events + ([Event(self.result_at, "done", self.ending)] if self.ended else [])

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
    """Reads the stream. `events` only ever grows with the file, so a reader
    may keep its length as the place to go on from."""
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
            run.result, run.result_at, run.is_error = None, None, False
        if sub == "init" or (kind == "assistant" and not row.get("parent_tool_use_id")):
            run.waiting = False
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
            run.result_at, run.is_error, run.waiting = at, bool(row.get("is_error")), True
    return run


def look(pdir: Path, path: Path) -> Run:
    """Reads the stream and whether the process ended."""
    phase = path.stem[len("run-") :]
    # asked before reading: what a process wrote before it ended is then in the file
    running = alive(pdir, phase) if _pid(pdir, phase) is not None else None
    run = load(path)
    run.ended = run.result is not None if running is None else not running
    return run


def _final(run: Run) -> bool:
    """Whether the last answer is the fixed result of the phase skill."""
    return run.result is not None and re.search(r"^PHASE \S+:", run.result, re.M) is not None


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
    if not run.ended:
        head = f"Phase {run.phase}: running"
        if run.started:
            head += f" since {_clock(run.started)} ({_minutes(now - run.started)})"
        head += f", last activity {_minutes(now - run.last_activity)} ago"
        out.append(head + (", waiting for background work" if run.waiting else ""))
    else:
        out.append(f"Phase {run.phase}: {run.ending}")
    done = plans(pdir, run.phase)
    if done:
        out.append(f"Plans: {done}")
    if not run.ended and run.running:
        agents = [f"{e.text} ({_minutes(now - e.at)})" if e.at else e.text for e in run.running.values()]
        out.append("Agents running: " + "; ".join(agents))
    return out


def show(pdir: Path, phase: Optional[str], lines: int) -> List[str]:
    run = look(pdir, run_file(pdir, phase))
    return summary(pdir, run) + [line(e) for e in run.history[-lines:]]


def result(pdir: Path, phase: Optional[str]) -> List[str]:
    run = look(pdir, run_file(pdir, phase))
    if run.ended and run.result is None:
        return [f"Phase {run.phase}: {run.ending}"]
    if not run.ended and not _final(run):
        return [f"Phase {run.phase}: still running, no result yet"]
    return [run.result.strip() or "(empty result)", f"Session: {run.session_id or 'unknown'}"]


def follow(pdir: Path, phase: Optional[str], lines: int, poll: float = 2.0) -> None:
    path = run_file(pdir, phase)
    run = look(pdir, path)
    for text in summary(pdir, run) + [line(e) for e in run.history[-lines:]]:
        print(text, flush=True)
    shown, quiet_said = len(run.events), 0.0
    while not run.ended:
        time.sleep(poll)
        run = look(pdir, path)
        for event in run.history[shown:]:
            print(line(event), flush=True)
        shown = len(run.events)
        quiet = time.time() - max(run.last_activity, quiet_said)
        if not run.ended and quiet >= QUIET_MINUTES * 60:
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
    # `claude -p` stops agents and test runs ten minutes after its last turn; `wait` reports a phase that hangs
    env = {"CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS": "0", **os.environ}
    mode = "ab" if resume else "wb"
    if resume and (folder / f"run-{phase}.jsonl").exists():
        # the old result is still the last line: without this, `wait` takes the new process for a lingering one
        os.utime(folder / f"run-{phase}.jsonl")
    # a console of its own on Windows, where start_new_session does nothing: closing the terminal leaves it alone
    detached = {"creationflags": 0x08000000} if WINDOWS else {"start_new_session": True}  # CREATE_NO_WINDOW
    with open(folder / f"run-{phase}.jsonl", mode) as out, open(folder / f"run-{phase}.err", mode) as err:
        process = subprocess.Popen(command, cwd=pdir.parent, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                   env=env, **detached)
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
    if WINDOWS:
        return _alive_on_windows(pid)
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


def _alive_on_windows(pid: int) -> bool:
    """os.kill(pid, 0) sends Ctrl+C there instead of asking."""
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel32.WaitForSingleObject.restype = wintypes.DWORD
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = kernel32.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
    if not handle:
        return ctypes.get_last_error() == 5  # ERROR_ACCESS_DENIED: it exists
    try:
        return kernel32.WaitForSingleObject(handle, 0) == 0x102  # WAIT_TIMEOUT: it has not ended
    finally:
        kernel32.CloseHandle(handle)


def stop(pdir: Path, phase: str) -> bool:
    pid = _pid(pdir, phase)
    if not pid or not alive(pdir, phase):
        return False
    if WINDOWS:  # a process without a window only ends by force
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
        return True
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
        run = look(pdir, path)
        if not run.ended and run.waiting and _final(run) and time.time() - run.last_activity >= settle:
            stop(pdir, run.phase)
            run.ended = True
        if echo:
            for event in run.history[shown:]:
                done = plans(pdir, run.phase) if event.kind == "step" else None
                echo(line(event) + (f" [plans: {done}]" if done else ""))
        shown = len(run.events)
        if run.ended:
            if run.result is None:
                return [f"Phase {run.phase}: {run.ending}"] + [line(e) for e in run.events[-5:]]
            return [f"Phase {run.phase}: {run.ending}",
                    run.result.strip() or "(empty result)", f"Session: {run.session_id or 'unknown'}"]
        if time.time() - max(run.last_activity, quiet_said) >= quiet_minutes * 60:
            write(seen_path, json.dumps({"quiet": time.time(), "shown": shown}) + "\n")
            out = summary(pdir, run)
            out[0] += " - it may hang"
            return out + [line(e) for e in run.events[-3:]]
        time.sleep(poll)
