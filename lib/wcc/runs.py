"""The long runs of a phase: a full suite, an end-to-end run, a scan.

`wcc run <plan> <name> -- <command>` starts the command detached, with
its output in `phases/<id>/logs/`, and keeps a record beside the log:
which plan, which run of that name, when it began, when and how it ended.
The caller waits with the same command, so nothing of it lingers as a
background task of an agent. `wcc progress` reads the records: who
follows a phase sees which run of a plan is going and how the earlier
ones ended, and the tool, not the agent, counts the failed ones.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import terms
from .docs import WccError, read, write

LONG_RUN_SECONDS = 600  # from here on a failed run is a repair attempt
ATTEMPTS = 3
WAIT_SECONDS = 540  # below the ten minutes a foreground command may take
WINDOWS = os.name == "nt"


@dataclass
class Record:
    path: Path
    plan: str
    name: str
    n: int
    pid: Optional[int]
    started: float
    ended: Optional[float] = None
    code: Optional[int] = None

    @property
    def log(self) -> Path:
        return self.path.with_name(self.path.name[: -len(".run.json")] + ".log")

    @property
    def running(self) -> bool:
        return self.ended is None and alive(self.pid)

    @property
    def failed(self) -> bool:
        return not self.running and self.code != 0

    @property
    def state(self) -> str:
        if self.running:
            return "running"
        if self.ended is None:
            return "stopped"
        return "ok" if self.code == 0 else f"failed (exit {self.code})"

    def seconds(self, now: Optional[float] = None) -> float:
        if self.ended is not None:
            return self.ended - self.started
        if self.running:
            return (now or time.time()) - self.started
        try:  # stopped from outside: the log says how far it came
            return max(self.log.stat().st_mtime - self.started, 0.0)
        except OSError:
            return 0.0

    @property
    def long_failure(self) -> bool:
        return self.failed and self.seconds() >= LONG_RUN_SECONDS


def alive(pid: Optional[int]) -> bool:
    if not pid:
        return False
    if WINDOWS:
        from .progress import _alive_on_windows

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


def home(pdir: Path) -> Path:
    """The `.project/` of the main checkout. A worktree has the planning
    documents too, but the phase folder exists only there."""
    try:
        out = subprocess.run(["git", "-C", str(pdir.parent), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                             capture_output=True, text=True)
    except OSError:
        return pdir
    common = out.stdout.strip()
    if out.returncode == 0 and common:
        main = Path(common).parent / terms.PROJECT_DIR
        if main.is_dir():
            return main
    return pdir


def phase_of(plan: str) -> str:
    return plan.split("-", 1)[0]


def _check(plan: str, name: str) -> None:
    for value in (plan, name):
        if not value or not all(c.isalnum() or c in "._" or c == "-" for c in value) or value.startswith("-"):
            raise WccError(f"'{value}' is no name for a run: letters, digits, '.', '_' and '-' only")
    if "-" in name:
        raise WccError(f"'{name}': the name of a run has no '-', which separates plan, name and number")


def folder(pdir: Path, phase: str) -> Path:
    return pdir / "phases" / phase / terms.LOGS_DIR


def _load(path: Path) -> Optional[Record]:
    try:
        data = json.loads(read(path))
        return Record(path, data["plan"], data["name"], int(data["n"]), data.get("pid"), float(data["started"]),
                      data.get("ended"), data.get("code"))
    except (OSError, ValueError, KeyError, TypeError):
        return None  # still being written, or not ours


def _save(record: Record, command: Optional[List[str]] = None, cwd: Optional[str] = None) -> None:
    data = {"plan": record.plan, "name": record.name, "n": record.n, "pid": record.pid,
            "started": record.started, "ended": record.ended, "code": record.code}
    try:
        old = json.loads(read(record.path))
    except (OSError, ValueError):
        old = {}
    data["command"] = command if command is not None else old.get("command")
    data["cwd"] = cwd if cwd is not None else old.get("cwd")
    write(record.path, json.dumps(data) + "\n")


def records(pdir: Path, phase: str) -> List[Record]:
    """Every run of the phase, oldest first."""
    try:
        files = sorted(folder(pdir, phase).glob("*.run.json"))
    except OSError:
        return []
    found = [record for record in (_load(path) for path in files) if record]
    return sorted(found, key=lambda r: (r.started, r.n))


def of(pdir: Path, plan: str, name: str) -> List[Record]:
    return [r for r in records(pdir, phase_of(plan)) if r.plan == plan and r.name == name]


def start(pdir: Path, plan: str, name: str, command: List[str], cwd: Optional[str] = None) -> Record:
    """Starts the command detached and returns its record."""
    _check(plan, name)
    if not command:
        raise WccError("no command: wcc run <plan> <name> -- <command>")
    earlier = of(pdir, plan, name)
    if earlier and earlier[-1].running:
        raise WccError(f"run {plan} {name} {earlier[-1].n} is still running: wait with `wcc run {plan} {name}`")
    logs = folder(pdir, phase_of(plan))
    logs.mkdir(parents=True, exist_ok=True)
    n = (earlier[-1].n if earlier else 0) + 1
    record = Record(logs / f"{plan}-{name}-{n}.run.json", plan, name, n, None, time.time())
    _save(record, command, cwd or os.getcwd())
    lib = str(Path(__file__).resolve().parents[1])
    env = {**os.environ, "PYTHONPATH": lib + os.pathsep + os.environ.get("PYTHONPATH", "")}
    detached = {"creationflags": 0x08000000} if WINDOWS else {"start_new_session": True}
    child = subprocess.Popen([sys.executable, "-X", "utf8", "-m", "wcc", "run-child", str(record.path)],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             env=env, **detached)
    record.pid = child.pid
    deadline = time.time() + 10
    while time.time() < deadline:  # the child writes its pid first; do not write over its end
        loaded = _load(record.path)
        if loaded and loaded.pid:
            return loaded
        time.sleep(0.05)
    _save(record)
    return record


def supervise(path: Path) -> int:
    """The detached process: runs the command, keeps its output and notes
    how it ended. The command stays in this process group, so stopping the
    group stops both."""
    data = json.loads(read(path))
    record = _load(path)
    if record is None:
        return 2
    record.pid = os.getpid()
    _save(record)
    command = data.get("command") or []
    with open(record.log, "ab") as log:
        try:
            shell = len(command) == 1 and " " in command[0]
            process = subprocess.Popen(command[0] if shell else command, shell=shell, cwd=data.get("cwd") or None,
                                       stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
            code = process.wait()
        except OSError as exc:
            log.write(f"wcc run: the command cannot be started: {exc}\n".encode("utf-8", "replace"))
            code = 127
    record.ended, record.code = time.time(), code
    _save(record)
    return 0


def wait(record: Record, seconds: float = WAIT_SECONDS, poll: float = 1.0) -> Record:
    deadline = time.time() + seconds
    while True:
        current = _load(record.path) or record
        left = deadline - time.time()
        if not current.running or left <= 0:
            return current
        time.sleep(min(poll, left))


def stop(record: Record) -> bool:
    if not record.running or not record.pid:
        return False
    if WINDOWS:
        subprocess.run(["taskkill", "/PID", str(record.pid), "/T", "/F"], capture_output=True)
        return True
    try:
        os.killpg(record.pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        try:
            os.kill(record.pid, signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            return False
    return True


def tail(path: Path, lines: int) -> List[str]:
    try:
        with open(path, "rb") as handle:
            handle.seek(0, os.SEEK_END)
            handle.seek(max(handle.tell() - 20000, 0))
            text = handle.read().decode("utf-8", "replace")
    except OSError:
        return []
    return [line.rstrip() for line in text.splitlines() if line.strip()][-lines:]


def minutes(seconds: float) -> str:
    whole = int(max(seconds, 0) // 60)
    return f"{whole} min" if whole < 120 else f"{whole // 60} h {whole % 60} min"


def long_failures(pdir: Path, plan: str) -> int:
    return sum(1 for r in records(pdir, phase_of(plan)) if r.plan == plan and r.long_failure)


def report(pdir: Path, record: Record) -> Tuple[List[str], int]:
    """What the caller reads after waiting, and the exit code."""
    head = f"RUN {record.plan} {record.name} {record.n}: "
    if record.running:
        out = [head + f"still running after {minutes(record.seconds())}; wait again with: wcc run {record.plan} {record.name}",
               f"Log: {record.log}", "--"]
        return out + tail(record.log, 5), 0
    out = [head + f"{record.state} after {minutes(record.seconds())}", f"Log: {record.log}"]
    if record.failed:
        count = long_failures(pdir, record.plan)
        if count:
            out.append(f"Failed long runs of {record.plan}: {count}"
                       + (" - the repair attempts are used up: stop and report" if count >= ATTEMPTS else ""))
    return out + ["--"] + tail(record.log, 40), (0 if record.code == 0 else 1)


def groups(pdir: Path, phase: str) -> Dict[Tuple[str, str], List[Record]]:
    found: Dict[Tuple[str, str], List[Record]] = {}
    for record in records(pdir, phase):
        found.setdefault((record.plan, record.name), []).append(record)
    return found


def overview(pdir: Path, phase: str, now: Optional[float] = None, running_only: bool = False) -> List[str]:
    """One line per plan and name: the run that is going with its last
    line of output, and how the earlier ones ended."""
    out = []
    for (plan, name), runs in groups(pdir, phase).items():
        last = runs[-1]
        if running_only and not last.running:
            continue
        parts = []
        if last.running:
            said = tail(last.log, 1)
            text = f"run {last.n} for {minutes(last.seconds(now))}"
            parts.append(text + (f', last line "{said[0][:100]}"' if said else ""))
        ended = [r for r in runs if not r.running]
        failed = [r for r in ended if r.failed]
        if failed:
            parts.append(f"{len(failed)} failed ({', '.join(minutes(r.seconds()) for r in failed)})")
        passed = len(ended) - len(failed)
        if passed:
            parts.append(f"{passed} ok")
        out.append(f"{plan} {name}: " + "; ".join(parts))
    return out


class News:
    """The runs that began or ended since the last look."""

    def __init__(self, pdir: Path, phase: str):
        self.pdir, self.phase = pdir, phase
        self.known = {(r.path, r.running) for r in records(pdir, phase)}

    def lines(self) -> List[str]:
        out = []
        for record in records(self.pdir, self.phase):
            key = (record.path, record.running)
            if key in self.known:
                continue
            self.known.add(key)
            head = f"run {record.plan} {record.name} {record.n}"
            out.append(f"{head}: started" if record.running else f"{head}: {record.state} after {minutes(record.seconds())}")
        return out
