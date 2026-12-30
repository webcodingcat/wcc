"""Tests of the `wcc` tool. Run with: python3 -m unittest discover tests"""

import io
import time
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))

from wcc import check, cli, docs, hooks, phases, progress, runs, structure, workspace, worktree  # noqa: E402

STATUS = """STATUS: IN_PROGRESS

<!-- Allowed values: IDEA, IDEA_DONE -->

## Current state

- Milestone: 1
- Phase: 02
- Base branch: wcc/milestone-1
- Last done: 01 Skeleton
- Next: 02 Login

## Open manual checks

<!-- one line each: "- UI-04 (03): <requirement>" -->

- UI-01 (01): the start page looks tidy

## Open decisions

- Q3 Which hash for passwords?
  - Context: two libraries fit
  - Options: argon2 | bcrypt
  - Recommendation: argon2

## If BLOCKED

- Reason: -
"""

ROADMAP = """# ROADMAP: demo

<!-- - [ ] 99 a commented entry that must not count -->

## Milestone 1: first version

- [x] 01 Skeleton (CORE-01)
- [ ] 02 Login. Requirements: AUTH-01, AUTH-02. Depends on: 01.
      Success criteria:
      1. a user can sign up
      2. a user can log in
- [ ] 03 Profile: the user's own page.
      Requirements: UI-01.
      Success criteria:
      1. the profile shows the name
      2. the name can be changed

## Later

- teams
"""

REQUIREMENTS = """# REQUIREMENTS: demo

## Milestone 1

### Core (`CORE`)

- CORE-01 the program starts (goal 1) [none]

### Authentication (`AUTH`)

- AUTH-01 user can sign up with email and password
  and gets a confirmation (goal 1) [unit]
- AUTH-02 user can log in (goal 1) [e2e]

### Interface (`UI`)

- UI-01 the start page looks tidy (goal 2) [manual]

### Documentation (`DOC`)

- DOC-01 every command is described [unit]; that the text reads well is checked by hand

## Later

- TEAM-01 users can form teams

## Coverage

| Requirement | Phase | Done |
|-------------|-------|------|
| CORE-01 | 01 | x |
| AUTH-01 | 02 | |
| AUTH-02 | 02 | |
| UI-01 | 03 | |
"""

BACKLOG = """# BACKLOG

- [ ] bug: api: a long name breaks the list for every user (source: 01 01-02 review)
- [ ] minor: ui: the button is two pixels off
  (source: feedback)
- [ ] security: auth: tokens are logged in debug mode (source: 01 verifier)
"""

DECISIONS = """# DECISIONS

## 2026-12-01 Sessions in a cookie

- Type: decision
- What: sessions live in a signed cookie
"""

PLAN = """# PLAN 02

- [ ] 02-01 Sign up
  - Wave: 1 | Depends on: - | Review: alone
  - [ ] store the user
  - [ ] send the mail
- [!] 02-02 Log in - waits for Q3
  - [ ] check the password
"""

TESTS = """| Requirement | Behaviour | Level | Test | Plan |
|-------------|-----------|-------|------|------|
| AUTH-01 | sign up stores the user | unit | src/auth_test.go: TestSignup/AUTH_01_Stores | 02-01 |
| AUTH-02 | log in works | e2e | TestLogin_AUTH_02 | 02-02 |
"""


class ProjectCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.pdir = self.root / ".project"
        (self.pdir / "phases" / "02").mkdir(parents=True)
        files = {
            "STATUS.md": STATUS,
            "ROADMAP.md": ROADMAP,
            "REQUIREMENTS.md": REQUIREMENTS,
            "BACKLOG.md": BACKLOG,
            "DECISIONS.md": DECISIONS,
            "IDEA.md": "# IDEA: demo\n",
            "SPEC.md": "# SPEC\n",
            "ARCHITECTURE.md": "# ARCHITECTURE\n",
            "phases/02/PLAN.md": PLAN,
            "phases/02/TESTS.md": TESTS,
        }
        for name, text in files.items():
            (self.pdir / name).write_text(text, encoding="utf-8")
        (self.root / "CLAUDE.md").write_text("# demo\n\nwcc version: 0.1.0\n", encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["--project", str(self.root), *argv])
        return code, out.getvalue(), err.getvalue()

    def edit(self, name, old, new):
        path = self.pdir / name
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new), encoding="utf-8")


class InitTests(unittest.TestCase):
    def run_init(self, root):
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.main(["--project", str(root), "init"])
        return code, out.getvalue()

    def test_init_creates_the_scaffold(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            code, out = self.run_init(root)
            self.assertEqual(code, 0)
            self.assertTrue((root / ".project" / "decisions").is_dir())
            self.assertTrue((root / ".project" / "STATUS.md").read_text().startswith("STATUS: IDEA"))
            self.assertIn(f"wcc version: {cli.plugin_version()}", (root / "CLAUDE.md").read_text())
            self.assertEqual(cli.project_version(root / ".project"), cli.plugin_version())

    def test_init_keeps_what_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "CLAUDE.md").write_text("# mine\n\nown rule\n", encoding="utf-8")
            self.run_init(root)
            text = (root / "CLAUDE.md").read_text()
            self.assertTrue(text.startswith("# mine"))
            self.assertIn("## wcc rules", text)
            (root / ".project" / "STATUS.md").write_text("STATUS: READY\n", encoding="utf-8")
            code, out = self.run_init(root)
            self.assertIn("kept: CLAUDE.md", out)
            self.assertEqual((root / ".project" / "STATUS.md").read_text(), "STATUS: READY\n")
            self.assertEqual((root / "CLAUDE.md").read_text(), text)


def _stream(*rows):
    return "".join(json.dumps(r) + "\n" for r in rows)


class ProgressTests(ProjectCase):
    RUNNING = [
        {"type": "system", "subtype": "init", "session_id": "s1", "written_at": "2026-12-09T23:19:00.000Z"},
        {"type": "assistant", "parent_tool_use_id": None, "timestamp": "2026-12-09T23:19:05.000Z",
         "message": {"content": [{"type": "text", "text": "I start the planner.\nmore"}]}},
        {"type": "system", "subtype": "task_started", "task_id": "t1", "subagent_type": "wcc:planner",
         "description": "Plan phase 02", "written_at": "2026-12-09T23:19:10.000Z"},
        {"type": "assistant", "parent_tool_use_id": "toolu_1", "timestamp": "2026-12-09T23:19:20.000Z",
         "message": {"content": [{"type": "text", "text": "inside the agent"}]}},
        {"type": "system", "subtype": "task_notification", "task_id": "t1", "status": "completed",
         "written_at": "2026-12-09T23:21:00.000Z"},
        {"type": "assistant", "parent_tool_use_id": None, "timestamp": "2026-12-09T23:21:05.000Z",
         "message": {"content": [{"type": "text", "text": "STEP: planned, 2 plans in 1 wave"}]}},
        {"type": "system", "subtype": "task_started", "task_id": "t2", "subagent_type": "wcc:implementer",
         "description": "Plan 02-01", "written_at": "2026-12-09T23:22:00.000Z"},
    ]
    ENDED = RUNNING + [
        {"type": "result", "subtype": "success", "is_error": False, "session_id": "s1",
         "result": "PHASE 02: done\nStatus: STATUS: IN_PROGRESS", "written_at": "2026-12-09T23:40:00.000Z"},
    ]

    def write_run(self, rows, tail=""):
        path = self.pdir / "phases" / "run-02.jsonl"
        path.write_text(_stream(*rows) + tail, encoding="utf-8")
        return path

    def test_running_phase(self):
        self.write_run(self.RUNNING, tail='{"type": "assis')
        code, out, _ = self.run_cli("progress")
        self.assertEqual(code, 0)
        self.assertIn("Phase 02: running since", out)
        self.assertIn("Plans: 0 of 2 done, 1 blocked", out)
        self.assertIn("Running: wcc:implementer: Plan 02-01", out)
        self.assertIn("I start the planner.", out)
        self.assertIn("== planned, 2 plans in 1 wave", out)
        self.assertIn("< wcc:planner: Plan phase 02 (completed)", out)
        self.assertNotIn("inside the agent", out)
        self.assertNotIn("more", out)

    def test_result_of_an_ended_phase(self):
        self.write_run(self.ENDED)
        code, out, _ = self.run_cli("progress", "02", "--result")
        self.assertIn("PHASE 02: done", out)
        self.assertIn("Session: s1", out)
        code, out, _ = self.run_cli("progress")
        self.assertIn("Phase 02: the process ended", out)
        self.assertNotIn("Running:", out)

    def test_a_continued_agent_shows_what_it_was_sent(self):
        rows = [
            {"type": "system", "subtype": "task_started", "task_id": "t1", "subagent_type": "wcc:planner",
             "description": "Prepare phase 02 (step 1)", "prompt": "Step 1 for phase 02 of the project."},
            {"type": "system", "subtype": "task_notification", "task_id": "t1", "status": "completed"},
            {"type": "system", "subtype": "task_started", "task_id": "t1", "subagent_type": "wcc:planner",
             "description": "Prepare phase 02 (step 1)", "prompt": "Step 2 for phase 02. Write PLAN.md and TESTS.md."},
        ]
        self.write_run(rows)
        code, out, _ = self.run_cli("progress")
        self.assertIn("> wcc:planner: Prepare phase 02 (step 1)", out)
        self.assertIn("> wcc:planner: continued - Step 2 for phase 02", out)
        self.assertEqual(out.count("> wcc:planner: Prepare phase 02 (step 1)"), 1)

    def test_result_while_running(self):
        self.write_run(self.RUNNING)
        code, out, _ = self.run_cli("progress", "--result")
        self.assertIn("still running", out)

    def test_wait_returns_the_result(self):
        self.write_run(self.ENDED)
        code, out, _ = self.run_cli("progress", "--wait")
        self.assertIn("the process ended", out)
        self.assertIn("PHASE 02: done", out)
        self.assertIn("Session: s1", out)

    def test_wait_names_a_quiet_phase(self):
        path = self.write_run(self.RUNNING)
        old = time.time() - 30 * 60
        os.utime(path, (old, old))
        code, out, _ = self.run_cli("progress", "--wait")
        self.assertIn("it may hang", out)
        self.assertIn("planned, 2 plans in 1 wave", out)

    def test_start_wait_and_stop(self):
        script = "import json,time;print(json.dumps({'type':'result','result':'PHASE 02: done','session_id':'s9'}),flush=True);time.sleep(%s)"
        pid = progress.start(self.pdir, "02", "opus", "auto", command=[sys.executable, "-c", script % 0])
        self.assertGreater(pid, 0)
        code, out, _ = self.run_cli("progress", "02", "--wait")
        self.assertIn("PHASE 02: done", out)
        self.assertIn("Session: s9", out)
        progress.start(self.pdir, "02", "opus", "auto", command=[sys.executable, "-c", script % 60])
        with self.assertRaises(docs.WccError):
            progress.start(self.pdir, "02", "opus", "auto", command=[sys.executable, "-c", script % 0])
        code, out, _ = self.run_cli("phase-stop", "02")
        self.assertIn("stopped", out)
        deadline = time.time() + 5
        while progress.alive(self.pdir, "02") and time.time() < deadline:
            time.sleep(0.1)
        self.assertFalse(progress.alive(self.pdir, "02"))

    def test_wait_stops_a_process_that_lingers_after_its_result(self):
        script = "import json,time;print(json.dumps({'type':'result','result':'STEP: closed.\\n\\nPHASE 02: done','session_id':'s9'}),flush=True);time.sleep(60)"
        progress.start(self.pdir, "02", "opus", "auto", command=[sys.executable, "-c", script])
        began = time.time()
        out = progress.wait(self.pdir, "02", poll=0.1, settle=0.5)
        self.assertLess(time.time() - began, 10)
        self.assertIn("PHASE 02: done", out[1])
        self.assertIn("STEP: closed.", out[1])
        deadline = time.time() + 5
        while progress.alive(self.pdir, "02") and time.time() < deadline:
            time.sleep(0.1)
        self.assertFalse(progress.alive(self.pdir, "02"))

    def resume_blocked_phase(self, script):
        """Resumes a phase that blocked ten minutes ago with a process that runs the script."""
        path = self.write_run([{"type": "result", "result": "PHASE 02: blocked", "session_id": "s1"}])
        old = time.time() - 10 * 60
        os.utime(path, (old, old))
        progress.start(self.pdir, "02", "opus", "auto", resume="s1", command=[sys.executable, "-c", script])

    def test_wait_leaves_a_resumed_process_that_has_not_written_yet(self):
        done = json.dumps({"type": "result", "result": "PHASE 02: done", "session_id": "s1"})
        self.resume_blocked_phase(f"import time; time.sleep(1); print({done!r})")
        out = progress.wait(self.pdir, "02", poll=0.1)
        self.assertEqual(out[1], "PHASE 02: done")

    def test_wait_leaves_a_resumed_process_that_thinks_before_its_first_line(self):
        init = json.dumps({"type": "system", "subtype": "init", "session_id": "s1"})
        done = json.dumps({"type": "result", "result": "PHASE 02: done", "session_id": "s1"})
        self.resume_blocked_phase(f"import time; print({init!r}, flush=True); time.sleep(2); print({done!r})")
        deadline = time.time() + 5
        while "init" not in (self.pdir / "phases" / "run-02.jsonl").read_text() and time.time() < deadline:
            time.sleep(0.02)
        out = progress.wait(self.pdir, "02", poll=0.1, settle=0.5)
        self.assertEqual(out[1], "PHASE 02: done")

    def test_background_work_of_a_phase_has_no_time_limit(self):
        name = "CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS"
        script = f"import json,os; print(json.dumps({{'type': 'result', 'result': os.environ.get('{name}')}}))"
        for own, expected in ((None, "0"), ("900000", "900000")):  # what the user has set stays
            with mock.patch.dict(os.environ, {name: own} if own else {}):
                if not own:
                    os.environ.pop(name, None)
                progress.start(self.pdir, "02", "opus", "auto", command=[sys.executable, "-c", script])
            self.assertEqual(progress.wait(self.pdir, "02", poll=0.1)[1], expected)

    def test_process_that_dies_without_a_result(self):
        progress.start(self.pdir, "02", "opus", "auto", command=[sys.executable, "-c", "print('{}')"])
        code, out, _ = self.run_cli("progress", "02", "--wait")
        self.assertIn("ended without a result", out)

    # the process answers while a test run goes on in the background, and works on afterwards
    WAITING = RUNNING + [
        {"type": "system", "subtype": "task_notification", "task_id": "t2", "status": "completed",
         "written_at": "2026-12-09T23:29:00.000Z"},
        {"type": "result", "subtype": "success", "is_error": False, "session_id": "s1",
         "result": "The plan is merged.", "written_at": "2026-12-09T23:30:00.000Z"},
        {"type": "result", "subtype": "success", "is_error": False, "session_id": "s1",
         "result": "The test suite runs.", "written_at": "2026-12-09T23:30:00.000Z"},
    ]
    RESUMED = [
        {"type": "system", "subtype": "init", "session_id": "s1", "written_at": "2026-12-09T23:35:00.000Z"},
        {"type": "assistant", "parent_tool_use_id": None, "timestamp": "2026-12-09T23:35:05.000Z",
         "message": {"content": [{"type": "text", "text": "STEP: the suite is green"}]}},
        {"type": "assistant", "parent_tool_use_id": None, "timestamp": "2026-12-09T23:36:00.000Z",
         "message": {"content": [{"type": "text", "text": "I close the phase."}]}},
    ]

    def live_process(self):
        """A process that lives until the test ends, under the phase's pid file."""
        process = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True)
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        (self.pdir / "phases" / "run-02.pid").write_text(f"{process.pid}\n", encoding="utf-8")
        return process

    def start_stages(self, *stages, pause=0.6):
        """Starts a process that writes the rows of each stage and pauses after it."""
        script = ("import json,sys,time\n"
                  "for text in json.loads(sys.argv[1]):\n"
                  "    sys.stdout.write(text); sys.stdout.flush(); time.sleep(float(sys.argv[2]))\n")
        texts = json.dumps([_stream(*rows) for rows in stages])
        progress.start(self.pdir, "02", "opus", "auto", command=[sys.executable, "-c", script, texts, str(pause)])

    def assert_live_lines(self, lines):
        """Every event of WAITING + RESUMED once and in order, the end once and last."""
        expected = ["I start the planner.", "> wcc:planner", "< wcc:planner", "== planned, 2 plans",
                    "> wcc:implementer", "< wcc:implementer", "== the suite is green", "I close the phase.",
                    "== the process ended"]
        found = [next((e for e in expected if e in text), text) for text in lines]
        self.assertEqual(found, expected)

    def test_a_result_of_a_live_process_is_not_the_end(self):
        self.write_run(self.WAITING)
        self.live_process()
        code, out, _ = self.run_cli("progress", "02")
        self.assertEqual(code, 0)
        self.assertNotIn("the process ended", out)
        self.assertRegex(out, r"Phase 02: running since \S+ \(.*\), last activity 0 min ago, waiting for background work")
        self.assertIn("Plans: 0 of 2 done, 1 blocked", out)
        code, out, _ = self.run_cli("progress", "02", "--result")
        self.assertIn("still running", out)

    def test_a_live_process_shows_its_agents_after_a_result(self):
        self.write_run(self.RUNNING + self.WAITING[-1:])
        self.live_process()
        code, out, _ = self.run_cli("progress", "02")
        self.assertIn("Running: wcc:implementer: Plan 02-01", out)

    def test_a_live_process_that_works_again_is_not_waiting(self):
        self.write_run(self.WAITING + self.RESUMED[:1])
        self.live_process()
        code, out, _ = self.run_cli("progress", "02")
        self.assertIn("Phase 02: running since", out)
        self.assertNotIn("waiting for background work", out)

    def test_the_same_result_of_an_ended_process_is_the_end(self):
        self.write_run(self.WAITING)
        process = self.live_process()
        process.kill()
        process.wait()
        code, out, _ = self.run_cli("progress", "02")
        self.assertIn("Phase 02: the process ended", out)
        self.assertEqual(out.count("== the process ended"), 1)
        self.assertNotIn("waiting for background work", out)
        code, out, _ = self.run_cli("progress", "02", "--result")
        self.assertIn("The test suite runs.", out)

    def test_a_process_that_died_without_a_result_is_not_running(self):
        self.write_run(self.RUNNING)
        process = self.live_process()
        process.kill()
        process.wait()
        code, out, _ = self.run_cli("progress", "02")
        self.assertIn("Phase 02: the process ended without a result", out)

    def test_wait_shows_every_event_once_and_the_end_at_the_end(self):
        self.start_stages(self.WAITING, self.RESUMED, self.ENDED[-1:])
        lines = []
        out = progress.wait(self.pdir, "02", poll=0.1, echo=lines.append)
        self.assert_live_lines(lines)
        self.assertEqual(out, ["Phase 02: the process ended",
                               "PHASE 02: done\nStatus: STATUS: IN_PROGRESS", "Session: s1"])

    def test_wait_continues_after_a_quiet_return(self):
        path = self.write_run(self.WAITING)
        process = self.live_process()
        old = time.time() - 30 * 60
        os.utime(path, (old, old))
        lines = []
        out = progress.wait(self.pdir, "02", poll=0.1, echo=lines.append)
        self.assertIn("running since", out[0])
        self.assertTrue(out[0].endswith(": it may hang"), out[0])
        self.write_run(self.WAITING + self.RESUMED + self.ENDED[-1:])
        process.kill()
        process.wait()
        progress.wait(self.pdir, "02", poll=0.1, echo=lines.append)
        self.assert_live_lines(lines)

    def test_follow_goes_on_after_a_result_in_the_middle(self):
        self.start_stages(self.WAITING, self.RESUMED, self.ENDED[-1:])
        deadline = time.time() + 5
        while "test suite runs" not in (self.pdir / "phases" / "run-02.jsonl").read_text() and time.time() < deadline:
            time.sleep(0.02)
        out = io.StringIO()
        with redirect_stdout(out):
            progress.follow(self.pdir, "02", 20, poll=0.1)
        head, lines = out.getvalue().splitlines()[:2], out.getvalue().splitlines()[2:]
        self.assertIn("Phase 02: running since", head[0])
        self.assertTrue(head[1].startswith("Plans:"), head[1])
        self.assert_live_lines(lines)

    def test_without_a_pid_file_a_result_is_the_end(self):
        self.write_run(self.WAITING)
        lines = []
        out = progress.wait(self.pdir, "02", poll=0.1, echo=lines.append)
        self.assertEqual(out[:2], ["Phase 02: the process ended", "The test suite runs."])
        self.assertEqual(sum("the process ended" in text for text in lines), 1)

    def test_no_run(self):
        code, _, err = self.run_cli("progress")
        self.assertEqual(code, 2)
        self.assertIn("no phase was started", err)


class WindowsProcessTests(ProjectCase):
    """The calls made on Windows, checked on any system with the system's part replaced."""

    def setUp(self):
        super().setUp()
        (self.pdir / "phases" / "run-02.pid").write_text("4711\n", encoding="utf-8")
        patch = mock.patch.object(progress, "WINDOWS", True)
        patch.start()
        self.addCleanup(patch.stop)

    def alive_with(self, handle, waited=None, error=0):
        kernel32 = mock.Mock()
        kernel32.OpenProcess.return_value = handle
        kernel32.WaitForSingleObject.return_value = waited
        with mock.patch("ctypes.WinDLL", return_value=kernel32, create=True), \
                mock.patch("ctypes.get_last_error", return_value=error, create=True), \
                mock.patch.object(progress.os, "kill") as kill:
            found = progress.alive(self.pdir, "02")
        kill.assert_not_called()  # os.kill(pid, 0) sends Ctrl+C there
        self.assertEqual(kernel32.CloseHandle.called, bool(handle))
        return found

    def test_alive(self):
        self.assertTrue(self.alive_with(handle=8, waited=258))  # WAIT_TIMEOUT: not ended
        self.assertFalse(self.alive_with(handle=8, waited=0))  # ended, a handle is still open somewhere
        self.assertFalse(self.alive_with(handle=None, error=87))  # no such process
        self.assertTrue(self.alive_with(handle=None, error=5))  # access denied: it exists

    def test_stop_ends_the_whole_process_tree(self):
        with mock.patch.object(progress, "alive", return_value=True), \
                mock.patch.object(progress.subprocess, "run") as run:
            self.assertTrue(progress.stop(self.pdir, "02"))
        self.assertEqual(run.call_args[0][0], ["taskkill", "/PID", "4711", "/T", "/F"])

    def test_start_gives_the_phase_a_console_of_its_own(self):
        with mock.patch.object(progress, "alive", return_value=False), \
                mock.patch.object(progress.subprocess, "Popen", return_value=mock.Mock(pid=4712)) as popen:
            progress.start(self.pdir, "02", "opus", "auto", command=["claude"])
        self.assertEqual(popen.call_args[1]["creationflags"], 0x08000000)  # CREATE_NO_WINDOW


class StarterTests(ProjectCase):
    @unittest.skipUnless(shutil.which("sh"), "needs sh")
    def test_output_is_utf8_whatever_the_system_encoding(self):
        text = "Prüfung fertig → weiter"
        rows = [{"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}]
        (self.pdir / "phases" / "run-02.jsonl").write_text(_stream(*rows), encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k != "PYTHONIOENCODING"}
        env.update(LC_ALL="C", PYTHONUTF8="0", PYTHONCOERCECLOCALE="0")
        starter = Path(__file__).resolve().parents[1] / "bin" / "wcc"
        out = subprocess.run(["sh", str(starter), "--project", str(self.root), "progress"], env=env,
                             capture_output=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn(text, out.stdout.decode("utf-8"))


class StatusTests(ProjectCase):
    def test_status_lists_the_state(self):
        code, out, _ = self.run_cli("status")
        self.assertEqual(code, 0)
        self.assertIn("STATUS: IN_PROGRESS", out)
        self.assertIn("Upgrade: project files are from wcc 0.1.0", out)
        self.assertIn("Base branch: wcc/milestone-1", out)
        self.assertIn("Next phase: 02 Login (started); 2 of 3 open in milestone 1", out)
        self.assertNotIn("\nNext: ", out)
        self.assertIn("Open manual checks: 1", out)
        self.assertIn("Open decisions: 1 (Q3)", out)
        self.assertIn("Backlog: 1 security, 1 bug, 1 minor", out)
        self.assertNotIn("Handover", out)

    def test_status_names_handover_and_feedback(self):
        (self.pdir / "HANDOVER.md").write_text("x")
        (self.pdir / "FEEDBACK.md").write_text("x")
        _, out, _ = self.run_cli("status")
        self.assertIn("Handover: HANDOVER.md waits", out)
        self.assertIn("Feedback: FEEDBACK.md waits", out)

    def test_status_without_project(self):
        with tempfile.TemporaryDirectory() as empty:
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli.main(["--project", empty, "status"])
        self.assertEqual(code, 0)
        self.assertIn("STATUS: none", out.getvalue())

    def test_set_status_allowed(self):
        code, out, _ = self.run_cli("set-status", "MANUAL_CHECK")
        self.assertEqual(code, 0)
        self.assertEqual(docs.status_value(self.pdir), "MANUAL_CHECK")
        self.assertTrue((self.pdir / "STATUS.md").read_text().startswith("STATUS: MANUAL_CHECK\n"))
        self.assertIn("## Open decisions", (self.pdir / "STATUS.md").read_text())

    def test_done_waits_for_the_manual_checks(self):
        code, _, err = self.run_cli("set-status", "DONE")
        self.assertEqual(code, 2)
        self.assertIn("manual check(s) are open", err)
        self.assertEqual(docs.status_value(self.pdir), "IN_PROGRESS")
        path = self.pdir / "STATUS.md"
        lines = path.read_text().splitlines()
        start, end = docs.section(lines, "## Open manual checks")
        kept = [l for i, l in enumerate(lines) if not (start <= i < end and l.startswith("- "))]
        path.write_text("\n".join(kept) + "\n")
        code, _, _ = self.run_cli("set-status", "DONE")
        self.assertEqual(code, 0)
        self.assertEqual(docs.status_value(self.pdir), "DONE")

    def test_done_with_open_checks_on_the_users_word(self):
        code, _, _ = self.run_cli("set-status", "DONE", "--force")
        self.assertEqual(code, 0)

    def test_set_status_refuses_a_jump(self):
        code, _, err = self.run_cli("set-status", "IDEA")
        self.assertEqual(code, 2)
        self.assertIn("no allowed change", err)
        self.assertEqual(docs.status_value(self.pdir), "IN_PROGRESS")
        code, _, _ = self.run_cli("set-status", "IDEA", "--force")
        self.assertEqual(code, 0)

    def test_set_status_unknown_value(self):
        code, _, err = self.run_cli("set-status", "FINISHED")
        self.assertEqual(code, 2)
        self.assertIn("unknown status", err)


class RoadmapTests(ProjectCase):
    def test_parse(self):
        roadmap = docs.load_roadmap(self.pdir)
        self.assertEqual([p.id for p in roadmap.phases], ["01", "02", "03"])
        self.assertEqual(roadmap.phases[0].requirements, ["CORE-01"])
        self.assertEqual(roadmap.phases[1].requirements, ["AUTH-01", "AUTH-02"])
        self.assertEqual(roadmap.phases[1].title, "Login")
        self.assertEqual(roadmap.phases[2].title, "Profile")
        self.assertEqual(roadmap.phases[2].criteria, 2)
        self.assertEqual(roadmap.next_phase().id, "02")

    def test_next_ids(self):
        self.assertEqual(docs.next_id(self.pdir, "phase"), "04")
        self.assertEqual(docs.next_id(self.pdir, "F"), "F1")
        self.assertEqual(docs.next_id(self.pdir, "Q"), "Q4")

    def test_next_ids_count_done_lines(self):
        self.edit(
            "ROADMAP.md",
            "## Milestone 1: first version\n",
            "## Milestone 1: first version\n\nDone: phases 01–33, B1–B2, F1–F4; tag wcc-milestone-1, version 1.2.0\n\n## Milestone 2: next\n",
        )
        self.assertEqual(docs.next_id(self.pdir, "phase"), "34")
        self.assertEqual(docs.next_id(self.pdir, "F"), "F5")
        self.assertEqual(docs.next_id(self.pdir, "B"), "B3")

    def test_phase_done_cuts_only_its_entry(self):
        code, out, _ = self.run_cli("phase-done", "02")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "- [x] 02 Login (AUTH-01, AUTH-02)")
        text = (self.pdir / "ROADMAP.md").read_text()
        self.assertNotIn("a user can sign up", text)
        self.assertIn("- [ ] 03 Profile: the user's own page.", text)
        self.assertIn("2. the name can be changed", text)
        self.assertIn("## Later", text)
        reqs = (self.pdir / "REQUIREMENTS.md").read_text()
        self.assertIn("| AUTH-01 | 02 | x |", reqs)
        self.assertIn("| AUTH-02 | 02 | x |", reqs)
        self.assertIn("| UI-01 | 03 | |", reqs)

    def test_phase_done_sets_the_status_lines(self):
        self.run_cli("phase-done", "02", "--did", "Users can sign up and log in.")
        text = (self.pdir / "STATUS.md").read_text()
        self.assertIn("- Last done: 02 Users can sign up and log in.", text)
        self.assertIn("- Next: 03 Profile", text)
        self.assertNotIn("- Next: 02 Login", text)
        self.assertTrue(text.startswith("STATUS: "))

    def test_phase_done_sees_a_phase_inserted_meanwhile(self):
        # Another session inserts a phase after this one was read.
        self.edit("ROADMAP.md", "- [ ] 03 Profile", "- [ ] 23 Inserted. Requirements: UI-01.\n- [ ] 03 Profile")
        self.run_cli("phase-done", "02")
        text = (self.pdir / "ROADMAP.md").read_text()
        self.assertIn("- [ ] 23 Inserted", text)
        self.assertEqual(docs.load_roadmap(self.pdir).next_phase().id, "23")

    def test_insert_phase_goes_before_the_first_not_started(self):
        code, out, _ = self.run_cli("insert-phase", "F", "Feedback fixes")
        self.assertEqual((code, out.strip()), (0, "F1"))
        ids = [p.id for p in docs.load_roadmap(self.pdir).phases]
        self.assertEqual(ids, ["01", "02", "F1", "03"])  # 02 has a PLAN.md, so it has started

    def test_insert_phase_after_the_last_when_all_are_done(self):
        self.run_cli("phase-done", "02")
        self.run_cli("phase-done", "03")
        self.run_cli("insert-phase", "B", "Backlog: tokens")
        roadmap = docs.load_roadmap(self.pdir)
        self.assertEqual([p.id for p in roadmap.phases], ["01", "02", "03", "B1"])
        self.assertIn("## Later", (self.pdir / "ROADMAP.md").read_text().split("B1")[1])

    def test_unknown_phase(self):
        code, _, err = self.run_cli("phase-done", "77")
        self.assertEqual(code, 2)
        self.assertIn("no phase 77", err)


class PlanAndBacklogTests(ProjectCase):
    def test_plan_tick(self):
        code, out, _ = self.run_cli("plan", "tick", "02-01")
        self.assertEqual(code, 0)
        self.assertIn("3 boxes", out)
        text = (self.pdir / "phases/02/PLAN.md").read_text()
        self.assertIn("- [x] 02-01 Sign up", text)
        self.assertIn("  - [x] send the mail", text)
        self.assertIn("- [!] 02-02 Log in", text)
        self.assertIn("  - [ ] check the password", text)
        code, out, _ = self.run_cli("plan", "tick", "02-01")
        self.assertIn("0 boxes", out)

    def test_plan_tick_unknown(self):
        code, _, err = self.run_cli("plan", "tick", "02-09")
        self.assertEqual(code, 2)

    def test_backlog_drop(self):
        code, _, _ = self.run_cli("backlog", "drop", "two pixels")
        self.assertEqual(code, 0)
        text = (self.pdir / "BACKLOG.md").read_text()
        self.assertNotIn("two pixels", text)
        self.assertNotIn("(source: feedback)", text)
        self.assertIn("tokens are logged", text)

    def test_backlog_drop_needs_one_match(self):
        code, _, err = self.run_cli("backlog", "drop", "source")
        self.assertEqual(code, 2)
        self.assertIn("matches 3", err)


class CheckTests(ProjectCase):
    def test_clean_project(self):
        errors, warnings = check.check_documents(self.pdir)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_requirement_parsing(self):
        reqs, rows = docs.load_requirements(self.pdir)
        by_id = {r.id: r for r in reqs}
        self.assertEqual(by_id["AUTH-01"].level, "unit")  # level on the continuation line
        self.assertIsNone(by_id["TEAM-01"].milestone)
        self.assertEqual(len(rows), 4)

    def test_finds_what_is_wrong(self):
        self.edit("REQUIREMENTS.md", "- AUTH-02 user can log in (goal 1) [e2e]", "- AUTH-02 user can log in (goal 1)\n- AUTH-03 reset [fast]\n- CORE-01 again [unit]")
        self.edit("REQUIREMENTS.md", "| AUTH-02 | 02 | |\n", "| AUTH-02 | 03 | |\n| GONE-01 | 02 | |\n")
        self.edit("ROADMAP.md", "      2. the name can be changed\n", "")
        self.edit("DECISIONS.md", "- What: sessions", "- Replaces: 2026-12-01 Sessions in a cookie\n- What: sessions")
        (self.pdir / "SPEC.md").write_text(
            "# SPEC\n\n- Language: <language and version>\n- path `phases/<id>/` is fine\n"
            "- a span over two lines `tool --range\n  <public range>` is fine\n- a window titled \"Console: <server>\"\n\n```\ntool create <name>\n```\n"
        )
        code, out, _ = self.run_cli("check")
        self.assertEqual(code, 1)
        for expected in (
            "CORE-01 appears 2 times",
            "AUTH-02 has no test level",
            "AUTH-03 has test level [fast]",
            "AUTH-03 has 0 rows in Coverage",
            "AUTH-03 is named by 0 phases",
            "Coverage names GONE-01",
            "Coverage puts AUTH-02 in phase 03, ROADMAP.md in 02",
            "phase 03 has 1 success criteria",
            "replaced entry '2026-12-01 Sessions in a cookie' is still there",
            "SPEC.md:3: placeholder <language and version>",
        ):
            self.assertIn(expected, out)
        self.assertNotIn("SPEC.md:4", out)
        self.assertNotIn("<public range>", out)
        self.assertNotIn("placeholder <name>", out)
        self.assertNotIn("<server>", out)
        self.assertNotIn("DOC-01 has 0 rows", out)

    def test_missing_documents(self):
        (self.pdir / "ARCHITECTURE.md").unlink()
        errors, _ = check.check_documents(self.pdir)
        self.assertIn("ARCHITECTURE.md is missing", errors)

    def test_tests_found_and_missing(self):
        (self.root / "src").mkdir()
        (self.root / "src/auth_test.go").write_text("func TestSignup(t){ t.Run(\"AUTH_01_Stores\") }")
        code, out, _ = self.run_cli("tests", "02")
        self.assertEqual(code, 1)
        self.assertNotIn("AUTH-01", out)
        self.assertIn("MISSING AUTH-02: TestLogin_AUTH_02 not found in the code", out)
        (self.root / "e2e_test.go").write_text("func TestLogin_AUTH_02(t){}")
        code, out, _ = self.run_cli("tests", "02")
        self.assertEqual(code, 0)
        self.assertIn("2 rows, 0 without a test", out)

    def test_a_note_in_brackets_after_the_test_name_is_not_searched(self):
        (self.root / "src").mkdir()
        (self.root / "src/auth_test.go").write_text("func TestSignup(t){ t.Run(\"AUTH_01_Stores\") }")
        (self.root / "e2e_test.go").write_text("func TestLogin_AUTH_02(t){}")
        path = self.pdir / "phases/02/TESTS.md"
        text = path.read_text()
        self.assertIn("AUTH_01_Stores", text)
        path.write_text(text.replace("AUTH_01_Stores", "AUTH_01_Stores (cases German, English)", 1))
        code, out, _ = self.run_cli("tests", "02")
        self.assertEqual(code, 0, out)
        self.assertIn("2 rows, 0 without a test", out)

    def test_a_note_behind_the_test_is_no_part_of_its_name(self):
        for cell in ("a.py: AUTH_01_X", "`a.py: AUTH_01_X` (existing)", "`a.py`: `AUTH_01_X` (existing)",
                     "a.py: AUTH_01_X (existing; calls `set(.a.)` and `reset()`; the case that refuses goes)",
                     "a.py: AUTH_01_X; nothing changes", "a.py: AUTH_01_X, existing, one more case (broken)"):
            with self.subTest(cell=cell):
                self.assertEqual(check._named_test(cell), ("a.py", "AUTH_01_X"))
        self.assertEqual(check._named_test("TestLogin (cases) > AUTH_01_X"), ("", "TestLogin > AUTH_01_X"))
        self.assertEqual(check._named_test("t/a.py::TestA::test_b"), ("t/a.py", "TestA::test_b"))
        path = self.pdir / "phases/02/TESTS.md"
        path.write_text(path.read_text().replace("AUTH_01_Stores", "AUTH_01_Stores (existing; calls `reset()`)", 1))
        (self.root / "src").mkdir()
        (self.root / "src/auth_test.go").write_text("func TestSignup(t){}")
        self.assertIn("MISSING AUTH-01: AUTH_01_Stores not found in src/auth_test.go", self.run_cli("tests", "02")[1])

    def test_the_tests_that_wait_for_an_open_plan_are_named(self):
        folder = self.pdir / "phases/02"
        (folder / "TESTS.md").write_text(
            "| Requirement | Behaviour | Level | Test | Plan |\n|---|---|---|---|---|\n"
            "| AUTH-01 | a | unit | a.py: AUTH_01_X | 02-01 |\n| AUTH-02 | b | unit | a.py: AUTH_02_X (existing) | 02-02 |\n"
            "| AUTH-02 | c | unit | a.py: AUTH_02_Y | 02-01, 02-03 |\n")
        (folder / "PLAN.md").write_text(
            "- [x] 02-01 One\n  - Adjusts: old_test.py\n  - [x] task\n- [ ] 02-02 Two\n  - Adjusts: b_test.py,\n"
            "    c_test.py\n  - [ ] task\n- [!] 02-03 Three\n  - Adjusts: none\n")
        code, out, err = self.run_cli("tests", "02", "--open")
        self.assertEqual(code, 0, err)
        self.assertEqual(out.splitlines(), ["02-02: AUTH-02 a.py: AUTH_02_X (existing)", "02-03: AUTH-02 a.py: AUTH_02_Y",
                                            "02-02: adjusts b_test.py, c_test.py"])
        text = (folder / "PLAN.md").read_text()
        (folder / "PLAN.md").write_text(text.replace("[ ]", "[x]").replace("[!]", "[x]"))
        self.assertIn("no test of phase 02 waits", self.run_cli("tests", "02", "--open")[1])

    def test_a_second_table_of_the_test_map_is_no_row(self):
        (self.root / "src").mkdir()
        (self.root / "src/auth_test.go").write_text("func TestSignup(t){ t.Run(\"AUTH_01_Stores\") }")
        (self.root / "e2e_test.go").write_text("func TestLogin_AUTH_02(t){}")
        path = self.pdir / "phases/02/TESTS.md"
        path.write_text(path.read_text() + "\n## Moved tests\n\n| Requirements | Before | After | Plan |\n"
                        "|---|---|---|---|\n| AUTH-01 | tests/a_test.go | tests/auth/a_test.go | 02-09 |\n")
        code, out, _ = self.run_cli("tests", "02")
        self.assertEqual(code, 0, out)
        self.assertIn("2 rows, 0 without a test", out)

    def test_tests_missing_file(self):
        code, out, _ = self.run_cli("tests", "02")
        self.assertIn("AUTH-01: src/auth_test.go does not exist", out)


class HookTests(ProjectCase):
    def setUp(self):
        super().setUp()
        self.data_dir = tempfile.TemporaryDirectory()
        self._env = {k: os.environ.get(k) for k in ("CLAUDE_PROJECT_DIR", "CLAUDE_PLUGIN_DATA", "WCC_CONTEXT_WARN_TOKENS", "WCC_CONTEXT_HANDOVER_TOKENS")}
        os.environ["CLAUDE_PROJECT_DIR"] = str(self.root)
        os.environ["CLAUDE_PLUGIN_DATA"] = self.data_dir.name
        os.environ.pop("WCC_CONTEXT_WARN_TOKENS", None)
        os.environ.pop("WCC_CONTEXT_HANDOVER_TOKENS", None)
        self.transcript = self.root / "transcript.jsonl"

    def tearDown(self):
        for key, value in self._env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        self.data_dir.cleanup()
        super().tearDown()

    def write_transcript(self, tokens):
        lines = [
            json.dumps({"type": "user", "message": {"content": "hi"}}),
            json.dumps({"type": "assistant", "message": {"usage": {"input_tokens": 10, "cache_creation_input_tokens": 1000, "cache_read_input_tokens": tokens - 1010, "output_tokens": 5}}}),
            json.dumps({"type": "assistant", "isSidechain": True, "message": {"usage": {"input_tokens": 999_999}}}),
            json.dumps({"type": "user", "message": {"content": "tool result"}}),
            "{broken json",
        ]
        self.transcript.write_text("\n".join(lines) + "\n")

    def call(self, **extra):
        data = {"session_id": "s-1", "transcript_path": str(self.transcript), "cwd": str(self.root), **extra}
        return hooks.context_budget(data)

    def test_reads_the_last_main_turn(self):
        self.write_transcript(210_000)
        self.assertEqual(hooks.context_tokens(self.transcript), 210_000)

    def test_below_the_threshold_says_nothing(self):
        self.write_transcript(90_000)
        self.assertIsNone(self.call())

    def test_warns_once_then_hands_over_once(self):
        self.write_transcript(210_000)
        first = self.call()
        self.assertIn("about 210k tokens", first["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(first["hookSpecificOutput"]["hookEventName"], "PostToolUse")
        self.assertIsNone(self.call())
        self.write_transcript(310_000)
        second = self.call()
        self.assertIn("hand over", second["hookSpecificOutput"]["additionalContext"])
        self.assertIsNone(self.call())

    def test_handover_level_also_settles_the_warning(self):
        self.write_transcript(310_000)
        self.assertIsNotNone(self.call())
        self.write_transcript(210_000)
        self.assertIsNone(self.call())

    def test_compaction_resets_the_levels(self):
        self.write_transcript(210_000)
        self.assertIsNotNone(self.call())
        result = hooks.after_compact({"session_id": "s-1", "cwd": str(self.root)})
        self.assertEqual(result["hookSpecificOutput"]["hookEventName"], "SessionStart")
        self.assertIn("wcc status", result["hookSpecificOutput"]["additionalContext"])
        self.assertIsNotNone(self.call())

    def test_subagents_and_other_projects_are_skipped(self):
        self.write_transcript(310_000)
        self.assertIsNone(self.call(agent_id="a-1"))
        with tempfile.TemporaryDirectory() as other:
            os.environ["CLAUDE_PROJECT_DIR"] = other
            self.assertIsNone(self.call())
            self.assertIsNone(hooks.after_compact({"session_id": "s-1"}))

    def test_a_workspace_gets_the_reminder_with_its_own_handover(self):
        with tempfile.TemporaryDirectory() as top:
            (Path(top) / "WORKSPACE.md").write_text("# WORKSPACE\n")
            os.environ["CLAUDE_PROJECT_DIR"] = top
            self.write_transcript(210_000)
            self.assertIn("of the project it concerns", self.call()["hookSpecificOutput"]["additionalContext"])
            self.write_transcript(310_000)
            self.assertIn("references/workspace.md", self.call()["hookSpecificOutput"]["additionalContext"])
            result = hooks.after_compact({"session_id": "s-1"})
            self.assertIn("workspace folder", result["hookSpecificOutput"]["additionalContext"])

    @unittest.skipUnless(shutil.which("sh"), "needs sh")
    def test_the_starter_lets_the_hook_through_in_a_workspace_only(self):
        starter = Path(__file__).resolve().parents[1] / "bin" / "wcc"
        self.write_transcript(310_000)
        hook_input = json.dumps({"session_id": "s-2", "transcript_path": str(self.transcript)})
        with tempfile.TemporaryDirectory() as top:
            env = {**os.environ, "CLAUDE_PROJECT_DIR": top}
            run = lambda: subprocess.run(["sh", str(starter), "hook", "after-compact"], env=env, input=hook_input,
                                         capture_output=True, text=True).stdout
            self.assertEqual(run(), "")
            (Path(top) / "WORKSPACE.md").write_text("# WORKSPACE\n")
            self.assertIn("workspace folder", run())

    def test_thresholds_from_the_environment(self):
        os.environ["WCC_CONTEXT_WARN_TOKENS"] = "50000"
        self.write_transcript(60_000)
        self.assertIsNotNone(self.call())

    def test_a_missing_transcript_is_silent(self):
        self.assertIsNone(self.call())


class SignsOfWorkTests(ProjectCase):
    STEPS = ProgressTests.RUNNING + [
        {"type": "system", "subtype": "task_progress", "task_id": "t2", "description": "Running the plan's tests",
         "last_tool_name": "Bash", "written_at": "2026-12-09T23:30:00.000Z"},
        {"type": "system", "subtype": "task_progress", "task_id": "t1", "description": "of an agent that ended",
         "written_at": "2026-12-09T23:30:01.000Z"},
        {"type": "system", "subtype": "task_started", "task_id": "b1", "task_type": "local_bash",
         "is_backgrounded": True, "description": "Run full unit suite and linter",
         "written_at": "2026-12-09T23:31:00.000Z"},
        {"type": "system", "subtype": "task_started", "task_id": "b0", "task_type": "local_bash",
         "is_backgrounded": False, "description": "a short command", "written_at": "2026-12-09T23:31:01.000Z"},
    ]

    def write_run(self, rows):
        path = self.pdir / "phases" / "run-02.jsonl"
        path.write_text(_stream(*rows), encoding="utf-8")
        return path

    def test_an_agent_shows_its_last_step_and_a_command_that_runs(self):
        self.write_run(self.STEPS)
        code, out, _ = self.run_cli("progress")
        line = next(l for l in out.splitlines() if l.startswith("Running: "))
        self.assertRegex(line, r"wcc:implementer: Plan 02-01 \(.+\): Running the plan's tests, .+ ago")
        self.assertIn("command: Run full unit suite and linter", line)
        self.assertNotIn("a short command", line)
        self.assertNotIn("an agent that ended", line)

    def test_an_ended_command_is_gone(self):
        self.write_run(self.STEPS + [{"type": "system", "subtype": "task_notification", "task_id": "b1",
                                      "status": "completed"}])
        code, out, _ = self.run_cli("progress")
        self.assertNotIn("command:", out)

    def test_output_in_the_logs_folder_is_a_sign_of_work(self):
        path = self.write_run(self.STEPS)
        old = time.time() - 30 * 60
        os.utime(path, (old, old))
        run = progress.look(self.pdir, path)
        signs = progress.Signs(self.pdir, "02", cpu=lambda pid: None)
        now = time.time()
        self.assertAlmostEqual(signs.last(run, now), old, delta=2)
        logs = self.pdir / "phases" / "02" / "logs"
        logs.mkdir()
        (logs / "unit.log").write_text("....\n")
        self.assertAlmostEqual(signs.last(run, now), now, delta=5)
        code, out, _ = self.run_cli("progress")
        self.assertRegex(out, r"command: Run full unit suite and linter \(.+\), last output 0 min ago")

    def test_processor_time_below_the_phase_is_a_sign_of_work(self):
        path = self.write_run(self.STEPS)
        old = time.time() - 30 * 60
        os.utime(path, (old, old))
        run = progress.look(self.pdir, path)
        used = iter([100.0, 110.0, 110.1, None])
        signs = progress.Signs(self.pdir, "02", cpu=lambda pid: next(used))
        self.assertAlmostEqual(signs.last(run, 1000.0), old, delta=2)  # the first look only notes the value
        self.assertEqual(signs.last(run, 1040.0), max(old, 1040.0))  # ten seconds used in forty: it computes
        self.assertEqual(signs.last(run, 1050.0), max(old, 1040.0))  # no new look before thirty seconds
        self.assertEqual(signs.last(run, 1080.0), max(old, 1040.0))  # a tenth of a second in forty: it waits
        self.assertEqual(signs.last(run, 1120.0), max(old, 1040.0))  # unreadable: no sign

    def test_what_the_phase_says_is_not_cut(self):
        said = "The research is done. " + "The buttons are hidden without a secure connection. " * 8
        self.assertEqual(progress._one_line(said), said.strip())
        self.assertEqual(len(progress._one_line("x" * 3000)), progress.SAY_LIMIT)

    def test_wait_does_not_take_a_long_run_for_a_hang(self):
        path = self.write_run(self.STEPS)
        old = time.time() - 30 * 60
        os.utime(path, (old, old))
        logs = self.pdir / "phases" / "02" / "logs"
        logs.mkdir()
        (logs / "e2e.log").write_text("TEST 1 ok\n")
        (self.pdir / "phases" / "run-02.pid").write_text(f"{os.getpid()}\n")
        lines = []

        def echo(text):
            lines.append(text)
            if ".. " in text:  # the periodic line: end the phase so the wait returns
                (self.pdir / "phases" / "run-02.pid").unlink(missing_ok=True)
                self.write_run(ProgressTests.ENDED)

        out = progress.wait(self.pdir, "02", poll=0.05, echo=echo, cpu=lambda pid: None, report=0, plan_minutes=10**7)
        self.assertEqual(out[0], "Phase 02: the process ended")
        self.assertTrue(any("command: Run full unit suite and linter" in l and "last output" in l for l in lines), lines)

    def test_the_quiet_limit_of_a_project(self):
        self.assertEqual(progress.quiet_limit(self.pdir), 20)
        with open(self.root / "CLAUDE.md", "a", encoding="utf-8") as handle:
            handle.write("\n- Quiet limit: 45 min (a VM boots for half an hour)\n")
        self.assertEqual(progress.quiet_limit(self.pdir), 45)

    def test_what_runs_is_named_every_ten_minutes(self):
        path = self.write_run(self.STEPS)
        run = progress.look(self.pdir, path)
        reporter = progress.Reporter()
        start = run.running["t2"].at
        self.assertEqual(reporter.due(self.pdir, run, start + 5 * 60), [])
        due = reporter.due(self.pdir, run, start + 11 * 60)
        self.assertEqual(len(due), 2)
        self.assertIn(".. wcc:implementer: Plan 02-01 (11 min)", due[0])
        self.assertEqual(reporter.due(self.pdir, run, start + 15 * 60), [])
        self.assertEqual(len(reporter.due(self.pdir, run, start + 22 * 60)), 2)

    def test_times_of_ps(self):
        self.assertEqual(progress._seconds("12:34"), 754)
        self.assertEqual(progress._seconds("0:00.50"), 0.5)
        self.assertEqual(progress._seconds("1-02:03:04"), 93784)

    @unittest.skipIf(os.name == "nt", "no ps on Windows")
    def test_processor_time_counts_only_what_is_below(self):
        burn = "import time\nend=time.time()+1.5\nwhile time.time()<end: pass\ntime.sleep(5)"
        parent = subprocess.Popen([sys.executable, "-c",
                                   f"import subprocess,sys,time;subprocess.Popen([sys.executable,'-c',{burn!r}]);time.sleep(6)"])
        try:
            time.sleep(2.5)
            self.assertGreaterEqual(progress.cpu_seconds(parent.pid), 1.0)
            self.assertIsNone(progress.cpu_seconds(None))
        finally:
            parent.kill()
            parent.wait()


def _git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=True).stdout


@unittest.skipUnless(shutil.which("git"), "needs git")
class GitProjectCase(ProjectCase):
    SETUP = "\n## Checkout setup\n\nWhat a fresh checkout needs.\n\n```\n# installs\nmkdir -p vendor && echo ready > vendor/marker\n```\n\n## Build and test commands\n\n```\nnot a setup command\n```\n"

    def setUp(self):
        super().setUp()
        _git(self.root, "init", "-q", "-b", "main")
        _git(self.root, "config", "user.email", "t@example.org")
        _git(self.root, "config", "user.name", "T")
        (self.root / ".gitignore").write_text(".env\n.env.local\nvendor/\n.claude/worktrees/\n.project/phases/\nwt/\n")
        (self.root / "app.txt").write_text("one\n")
        (self.root / ".env").write_text("SECRET=1\n")
        with open(self.root / "CLAUDE.md", "a", encoding="utf-8") as handle:
            handle.write(self.SETUP)
        _git(self.root, "add", ".gitignore", "app.txt", "CLAUDE.md")
        _git(self.root, "commit", "-q", "-m", "start")
        self.place = self.root / ".claude" / "worktrees"


class WorktreeTests(GitProjectCase):
    def test_a_relative_project_folder_works(self):
        here = os.getcwd()
        os.chdir(self.root)
        try:
            self.assertEqual(docs.project_dir("."), (self.root / ".project").resolve())
            self.assertEqual(worktree.leftovers(docs.project_dir(".").parent), [])
        finally:
            os.chdir(here)

    def test_add_makes_a_checkout_that_runs(self):
        code, out, err = self.run_cli("worktree", "add", "02-01")
        self.assertEqual(code, 0, err)
        path = self.place / "02-01"
        self.assertIn(f"worktree: {path}", out)
        self.assertIn("branch: wcc/plan-02-01", out)
        self.assertIn("copied: .env", out)
        self.assertNotIn("SECRET", out)
        self.assertEqual((path / ".env").read_text(), "SECRET=1\n")
        self.assertEqual((path / "vendor" / "marker").read_text().strip(), "ready")
        self.assertEqual(_git(path, "branch", "--show-current").strip(), "wcc/plan-02-01")
        self.assertEqual(worktree.setup_commands(self.root), ["mkdir -p vendor && echo ready > vendor/marker"])
        code, out, _ = self.run_cli("worktree", "add", "02-01")
        self.assertIn("exists already", out)

    def test_remove_leaves_nothing(self):
        self.run_cli("worktree", "add", "02-01")
        code, out, err = self.run_cli("worktree", "remove", "02-01")
        self.assertEqual(code, 0, out + err)
        self.assertFalse((self.place / "02-01").exists())
        self.assertFalse(self.place.exists())
        self.assertIn("branch deleted: wcc/plan-02-01", out)
        self.assertEqual(_git(self.root, "branch", "--list", "wcc/plan-*").strip(), "")
        self.assertIn("no worktree 02-01", self.run_cli("worktree", "remove", "02-01")[1])

    def test_remove_runs_the_checkout_cleanup_and_names_what_a_failed_command_leaves(self):
        outside = self.root / "outside"
        outside.mkdir()
        (self.root / ".git" / "info" / "exclude").write_text("outside/\n")
        with open(self.root / "CLAUDE.md", "a", encoding="utf-8") as handle:
            handle.write("\n## Checkout cleanup\n\n```\n# what the setup made outside the folder\n"
                         f"basename \"$PWD\" >> {outside}/gone\n```\n")
        _git(self.root, "commit", "-q", "-am", "cleanup")
        self.run_cli("worktree", "add", "02-01")
        path = self.place / "02-01"
        (path / "app.txt").write_text("two\n")
        code, out, _ = self.run_cli("worktree", "remove", "02-01")
        self.assertEqual(code, 1)
        self.assertFalse((outside / "gone").exists(), "a worktree that stays keeps what it needs")
        _git(path, "checkout", "-q", "app.txt")
        code, out, err = self.run_cli("worktree", "remove", "02-01")
        self.assertEqual(code, 0, out + err)
        self.assertIn("checkout cleanup: 1 command(s) run", out)
        self.assertEqual((outside / "gone").read_text().strip(), "02-01")

        text = (self.root / "CLAUDE.md").read_text().replace(f"basename \"$PWD\" >> {outside}/gone", "echo no server >&2; exit 3")
        (self.root / "CLAUDE.md").write_text(text)
        _git(self.root, "commit", "-q", "-am", "cleanup fails")
        self.run_cli("worktree", "add", "02-02")
        code, out, _ = self.run_cli("worktree", "remove", "02-02")
        self.assertEqual(code, 1, out)
        self.assertIn("left: what `echo no server >&2; exit 3` removes", out)
        self.assertIn("no server", out)
        self.assertFalse((self.place / "02-02").exists(), "the worktree goes all the same")

    def test_a_worktree_whose_folder_is_gone_is_let_go_without_a_cleanup_in_it(self):
        self.run_cli("worktree", "add", "02-01")
        shutil.rmtree(self.place / "02-01")
        code, out, err = self.run_cli("worktree", "remove", "02-01")
        self.assertEqual(code, 0, out + err)
        self.assertIn("gone already:", out)
        self.assertIn("branch deleted: wcc/plan-02-01", out)
        with open(self.root / "CLAUDE.md", "a", encoding="utf-8") as handle:
            handle.write("\n## Checkout cleanup\n\n```\necho clean\n```\n")
        _git(self.root, "commit", "-q", "-am", "cleanup")
        self.run_cli("worktree", "add", "02-01")
        shutil.rmtree(self.place / "02-01")
        code, out, err = self.run_cli("worktree", "remove", "02-01")
        self.assertEqual(code, 1, out + err)
        self.assertIn('left: what "Checkout cleanup" removes for 02-01', out)
        self.assertNotIn("Errno", out)
        self.assertEqual(_git(self.root, "worktree", "list").count("\n"), 1)

    def test_remove_keeps_work_that_is_not_committed_and_a_branch_that_is_not_merged(self):
        self.run_cli("worktree", "add", "02-01")
        path = self.place / "02-01"
        (path / "app.txt").write_text("two\n")
        code, out, _ = self.run_cli("worktree", "remove", "02-01")
        self.assertEqual(code, 1)
        self.assertIn("left:", out)
        self.assertTrue(path.exists())
        _git(path, "commit", "-q", "-am", "work")
        self.run_cli("worktree", "add", "02-01")  # the copies of .env are back
        code, out, _ = self.run_cli("worktree", "remove", "02-01")
        self.assertEqual(code, 0, out)
        self.assertIn("branch kept: wcc/plan-02-01", out)

    def test_a_folder_git_does_not_list_is_left_alone_and_named(self):
        (self.place / "33-02").mkdir(parents=True)
        (self.place / "33-02" / "work.txt").write_text("not committed anywhere\n")
        old = self.root.with_name(self.root.name + "-worktrees")
        (old / "11-01").mkdir(parents=True)
        self.addCleanup(shutil.rmtree, old, True)
        code, out, _ = self.run_cli("worktree", "remove", "33-02")
        self.assertEqual(code, 1)
        self.assertTrue((self.place / "33-02" / "work.txt").exists())
        code, out, _ = self.run_cli("status")
        self.assertIn("Worktrees left over: 2", out)
        self.assertIn("33-02, 11-01", out)
        code, out, _ = self.run_cli("worktree", "list")
        self.assertIn("left over", out)
        code, _, err = self.run_cli("worktree", "add", "33-02")
        self.assertEqual(code, 2)
        self.assertIn("left over", err)

    def test_a_failing_setup_command_is_named(self):
        text = (self.root / "CLAUDE.md").read_text().replace("mkdir -p vendor", "echo no network >&2; exit 3; mkdir -p vendor")
        (self.root / "CLAUDE.md").write_text(text)
        code, _, err = self.run_cli("worktree", "add", "02-02")
        self.assertEqual(code, 2)
        self.assertIn("exit code 3", err)
        self.assertIn("no network", err)

    def test_another_place_from_the_git_configuration(self):
        _git(self.root, "config", "wcc.worktrees", "wt")
        code, out, err = self.run_cli("worktree", "add", "02-01")
        self.assertEqual(code, 0, err)
        self.assertTrue((self.root / "wt" / "02-01" / "app.txt").exists())

    def test_checkout_setup_in_the_main_checkout(self):
        code, out, _ = self.run_cli("checkout-setup")
        self.assertIn("1 command(s) run", out)
        self.assertTrue((self.root / "vendor" / "marker").exists())

    def test_no_section_no_commands(self):
        (self.root / "CLAUDE.md").write_text("# demo\n")
        self.assertEqual(worktree.setup_commands(self.root), [])
        self.assertFalse(worktree.has_setup_section(self.root))
        self.assertIn("none listed", self.run_cli("worktree", "add", "02-03")[1])

    def test_a_worktree_of_an_older_version_is_removed_where_it_lies(self):
        old = self.root.with_name(self.root.name + "-worktrees")
        self.addCleanup(shutil.rmtree, old, True)
        _git(self.root, "worktree", "add", "-q", "-b", "wcc/plan-01-01", str(old / "01-01"))
        code, out, _ = self.run_cli("worktree", "remove", "01-01")
        self.assertEqual(code, 0, out)
        self.assertFalse(old.exists())
        self.assertIn("branch deleted: wcc/plan-01-01", out)

    def test_every_protected_file_is_copied(self):
        (self.root / ".env.test.local").write_text("E2E=1\n")
        (self.root / "notes.txt").write_text("not a secret\n")
        (self.root / ".claude").mkdir()
        (self.root / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"deny": [
            "Read(//**/.env)", "Read(//**/.env.test.local)", "Read(//**/secrets/**)", "Bash(rm *)"]}}))
        with open(self.root / ".gitignore", "a") as handle:
            handle.write(".env.test.local\nnotes.txt\n")
        code, out, err = self.run_cli("worktree", "add", "02-01")
        self.assertEqual(code, 0, err)
        self.assertIn("copied: .env, .env.test.local", out)
        self.assertFalse((self.place / "02-01" / "notes.txt").exists())
        self.assertEqual(self.run_cli("worktree", "remove", "02-01")[0], 0)

    def test_status_says_when_the_worktrees_are_not_proven(self):
        self.assertIn("Worktrees: not proven", self.run_cli("status")[1])
        self.run_cli("worktree", "proven")
        self.assertNotIn("not proven", self.run_cli("status")[1])

    def test_a_name_that_is_a_path_is_refused(self):
        code, _, err = self.run_cli("worktree", "add", "../out")
        self.assertEqual(code, 2)


class EntryTests(ProjectCase):
    """Phase 01 is done, 02 and 03 are open; phase 00 is in no roadmap any more."""

    def setUp(self):
        super().setUp()
        def decision(title, phase, cost="low", kind="assumption", why="It is the simplest form."):
            return (f"## 2026-01-0{len(self.made) + 1} {title}\n\n- Type: {kind}\n- Phase: {phase}\n"
                    f"- What: {title}.\n- Why: {why}\n- Cost of change: {cost}\n\n")
        self.made = []
        for args in (("The button sits left", "phase 01"), ("The archive is a zip", "phase 01", "high"),
                     ("The list is sorted by name", "phase 01", "low", "decision", "User: \"nach Namen\"."),
                     ("The form has two fields", "phase 02"), ("Old colours", "phase 00"),
                     ("The stack is Python", "spec"), ("Tabs go", "phase 01", "low", "approval")):
            self.made.append(decision(*args))
        head = "# DECISIONS\n\n```\n## <date> <short title>\n```\n\n<!-- Entries follow below this line, newest first. -->\n\n"
        (self.pdir / "DECISIONS.md").write_text(head + "".join(self.made), encoding="utf-8")
        def experiment(n, title, result="confirmed", status="valid", day="2026-01-02"):
            return (f"## E{n} {title}\n\n- Result: {result}\n- Checked on: {day}, with a tool\n- By: experiment\n"
                    f"- Status: {status}\n\nHow it was checked:\n\n```\n## not a heading\n```\n\n")
        today = __import__("datetime").date.today().isoformat()
        (self.pdir / "research").mkdir()
        (self.pdir / "research" / "EXPERIMENTS.md").write_text("# EXPERIMENTS: demo\n\nWhat was tried.\n\n" + "".join((
            experiment(1, "A zip can be appended to"), experiment(2, "The clock can be set", "refuted"),
            experiment(3, "Locks work on the share", status="superseded (they do not, 2026-01-03)"),
            experiment(4, "The queue keeps its order"), experiment(5, "A page renders in 10 ms", day=today),
            experiment(6, "The login survives a restart", status="valid; repeat after phase 03"),
            experiment(7, "Two writers do not collide"), experiment(8, "A hook can veto"))), encoding="utf-8")
        (self.pdir / "ARCHITECTURE.md").write_text(
            "# ARCHITECTURE\n\n## Overview\n\nTwo parts (E4).\n\n## Components\n\n### Core: storage\n\n"
            "- Purpose: files.\n\n### Core: login\n\n- Purpose: accounts.\n", encoding="utf-8")
        (self.pdir / "phases" / "02" / "CONTEXT.md").write_text("- storage: built as E7 found\n", encoding="utf-8")

    def test_titles_are_listed_and_one_entry_is_printed(self):
        out = self.run_cli("list", "decisions")[1]
        self.assertEqual(len(out.splitlines()), 7)
        self.assertIn("2026-01-02 The archive is a zip [assumption, high, phase 01]\n", out)
        self.assertEqual(self.run_cli("list", "decisions", "NAMEN")[1].count("\n"), 1)
        self.assertEqual(self.run_cli("list", "experiments", "clock")[1], "E2 The clock can be set [refuted; valid]\n")
        self.assertEqual(self.run_cli("list", "architecture")[1], "Overview\nComponents\n  Core: storage\n  Core: login\n")
        out = self.run_cli("show", "E4")[1]
        self.assertTrue(out.startswith("## E4 The queue keeps its order\n"))
        self.assertIn("## not a heading", out)
        self.assertNotIn("E5", out)
        self.assertEqual(self.run_cli("show", "AUTH-01")[1].count("\n"), 1)
        self.assertIn("- Cost of change: high", self.run_cli("show", "archive zip")[1])
        self.assertEqual(self.run_cli("show", "core login")[1], "### Core: login\n\n- Purpose: accounts.\n")
        self.assertIn("### Core: storage", self.run_cli("show", "Components")[1])
        self.assertEqual(self.run_cli("show", "E99")[0], 2)
        self.assertEqual(self.run_cli("show", "no such title")[0], 2)

    def test_a_plan_and_a_phase_are_printed_with_what_belongs_to_them(self):
        (self.pdir / "phases" / "02" / "PLAN.md").write_text(
            "# Phase 02: Login\n\n## Interfaces\n\n- `login(name, password)`\n\n## Plans\n\n"
            "- [ ] 02-01 Form\n  Wave: 1\n  - [ ] Task one\n\n- [ ] 02-02 Session\n  - Wave: 1\n"
            "  - Reads: REQUIREMENTS.md AUTH-01 to AUTH-02; ARCHITECTURE.md \"Core: login\" (accounts);\n"
            "    DECISIONS.md \"The archive is a zip\"; E4, E7 to E9, E99; RESEARCH.md \"Session cookies\", \"No such part\"\n"
            "  - Size: ~40 lines\n  - [ ] Task\n\n## Close\n\n- [ ] merge\n")
        (self.pdir / "phases" / "02" / "RESEARCH.md").write_text(
            "## Session cookies\n\nLax by default.\n\n## E9 A hook can veto twice\n\nIt can.\n\n## Other\n\nNot asked for.\n")
        (self.pdir / "phases" / "02" / "TESTS.md").write_text(
            "# Tests\n\n| Requirement | Behaviour | Level | Test | Plan |\n|---|---|---|---|---|\n"
            "| AUTH-01 | signs up | unit | t.py: a | 02-01 |\n| AUTH-02 | logs in | unit | t.py: b | 02-02 |\n")
        out = self.run_cli("plan", "show", "02-01")[1]
        self.assertTrue(out.startswith("- [ ] 02-01 Form\n  Wave: 1\n  - [ ] Task one\n\n## Interfaces\n\n- `login(name, password)`"))
        self.assertIn("| AUTH-01 | signs up", out)
        self.assertNotIn("02-02", out)
        self.assertNotIn("merge", out)
        self.assertEqual(self.run_cli("plan", "show", "02-09")[0], 2)
        self.assertNotIn("What the plan reads", self.run_cli("plan", "show", "02-02")[1])
        out = self.run_cli("plan", "show", "02-02", "--reads")[1]
        for part in ("## What the plan reads\n\n- AUTH-01 ", "- AUTH-02 ", "### Core: login\n", "- Cost of change: high",
                     "## E4 The queue keeps", "## E7 Two writers", "## E8 A hook can veto\n", "## E9 A hook can veto twice", "Lax by default."):
            self.assertIn(part, out)
        self.assertNotIn("Not asked for", out)
        self.assertNotIn("Core: storage", out)
        self.assertTrue(out.endswith('Not found, look for it yourself: E99, "No such part"\n'))
        out = self.run_cli("phase-show", "02")[1]
        self.assertTrue(out.startswith("- [ ] 02 Login. Requirements: AUTH-01, AUTH-02."))
        self.assertIn("2. a user can log in\n\n## Requirements\n\n- AUTH-01 ", out)
        self.assertNotIn("UI-01", out)

    def test_status_names_a_planning_document_that_has_grown_large(self):
        self.assertNotIn("Large:", self.run_cli("status")[1])
        with (self.pdir / "ARCHITECTURE.md").open("a") as handle:
            handle.write("x" * 160 * 1024)
        self.assertIn("Large: ARCHITECTURE.md 160 KB\n", self.run_cli("status")[1])

    def test_tidy_removes_what_a_built_phase_no_longer_needs(self):
        before = (self.pdir / "DECISIONS.md").read_text()
        out = self.run_cli("tidy", "--names")[1]
        self.assertIn("can go: 2 decisions", out)
        self.assertIn("; 5 stay", out)
        self.assertIn("can go: 3 experiments", out)
        self.assertEqual((self.pdir / "DECISIONS.md").read_text(), before)
        self.assertIn("removed: 2 decisions", self.run_cli("tidy", "--yes")[1])
        left = [line.split(" [")[0][11:] for line in self.run_cli("list", "decisions")[1].splitlines()]
        self.assertEqual(left, ["The archive is a zip", "The list is sorted by name", "The form has two fields",
                                "The stack is Python", "Tabs go"])
        self.assertIn("## <date> <short title>", (self.pdir / "DECISIONS.md").read_text())
        # refuted, cited in ARCHITECTURE.md, checked today, to be repeated, named by an open phase
        self.assertEqual([line.split()[0] for line in self.run_cli("list", "experiments")[1].splitlines()],
                         ["E2", "E4", "E5", "E6", "E7"])
        self.assertIn("Numbers up to E8 are used.", (self.pdir / "research" / "EXPERIMENTS.md").read_text())
        self.assertEqual(self.run_cli("next-id", "E")[1].strip(), "E9")
        self.assertIn("removed: 0 decisions", self.run_cli("tidy", "--yes")[1])
        self.assertEqual(self.run_cli("check")[0], 0)

    def test_tidy_takes_the_notes_of_upgrades_and_keeps_an_answer_of_the_user(self):
        path = self.pdir / "DECISIONS.md"
        note = ("\n## 2026-03-0{n} Upgrade to wcc 0.4{n}.0\n\n- Type: approval\n- Phase: upgrade\n"
                "- What: project files brought to 0.4{n}.0{more}\n- Why: the skills search for these keys\n"
                "- Cost of change: low\n")
        path.write_text(path.read_text() + note.format(n=1, more="")
                        + note.format(n=2, more="; the user kept the rule that phases do not push"))
        self.assertIn("removed: 3 decisions", self.run_cli("tidy", "--yes")[1])
        left = self.run_cli("list", "decisions")[1]
        self.assertNotIn("0.41.0", left)
        self.assertIn("0.42.0", left)

    def test_a_release_takes_every_confirmed_experiment_nothing_names(self):
        self.run_cli("tidy", "--yes", "--days", "0")
        self.assertNotIn("E5 ", self.run_cli("list", "experiments")[1])

    def test_the_template_shows_no_heading_a_new_entry_could_land_above(self):
        from wcc import entries
        template = Path(__file__).resolve().parent.parent / "skills/project/assets/DECISIONS.md"
        text = template.read_text()
        self.assertFalse([line for line in text.splitlines() if line.startswith("## ")])
        self.assertTrue(text.rstrip().endswith("-->"))
        target = self.pdir / "DECISIONS.md"
        target.write_text(text + "\n## 2026-12-26 The page is cached\n\n- Type: decision\n- Phase: phase 02\n")
        head, found = entries.load(target, entries.DECISION_RE)
        self.assertEqual(1, len(found))
        self.assertEqual(text + "\n", head)
        self.assertEqual(0, entries.in_format_block(target, entries.DECISION_RE))

    def test_entries_written_into_the_format_block_are_read_and_named(self):
        path = self.pdir / "DECISIONS.md"
        new = ("## 2026-02-01 The page is cached\n\n- Type: decision\n- Phase: 02\n- What: Cached.\n"
               "- Why: Speed.\n- Cost of change: medium\n\n"
               "## 2026-02-02 The label is short\n\n- Type: decision\n- Phase: 01\n- What: Short.\n"
               "- Why: Room.\n- Cost of change: low\n\n")
        path.write_text(path.read_text().replace("```\n## <date>", "```\n" + new + "## <date>", 1))
        listed = self.run_cli("list", "decisions")[1]
        self.assertIn("The page is cached", listed)
        shown = self.run_cli("show", "page is cached")[1]
        self.assertIn("Cost of change: medium", shown)
        self.assertNotIn("<short title>", shown)
        self.assertIn("2 entries stand inside the code block", self.run_cli("check")[1])
        self.assertIn("removed: 3 decisions", self.run_cli("tidy", "--yes")[1])  # a bare phase number counts
        text = path.read_text()
        self.assertLess(text.index("## <date> <short title>"), text.index("The page is cached"))
        self.assertNotIn("The label is short", text)
        self.assertNotIn("stand inside the code block", self.run_cli("check")[1])

    def test_status_says_when_tidying_is_worth_it(self):
        self.assertNotIn("Tidy:", self.run_cli("status")[1])
        with mock.patch.object(cli.entries, "WORTH", 5):
            self.assertIn("Tidy: 2 decisions and 3 experiments of built phases can go", self.run_cli("status")[1])


class ToolingPhaseAndStateTests(ProjectCase):
    def test_a_tooling_phase_is_inserted_and_numbered(self):
        code, out, _ = self.run_cli("insert-phase", "T", "Tooling: fast tests on several cores")
        self.assertEqual(out.strip(), "T1")
        roadmap = docs.load_roadmap(self.pdir)
        self.assertEqual([p.id for p in roadmap.phases], ["01", "02", "T1", "03"])  # 02 has begun
        self.assertEqual(self.run_cli("next-id", "T")[1].strip(), "T2")
        self.assertEqual(self.run_cli("check")[0], 0)
        self.run_cli("phase-done", "T1")
        self.assertIn("- [x] T1 Tooling", (self.pdir / "ROADMAP.md").read_text())

    def test_current_state_has_a_limit(self):
        self.assertNotIn("Current state", self.run_cli("check")[1])
        extra = "".join(f"- Since phase {n} `composer install` is needed\n" for n in range(6))
        self.edit("STATUS.md", "- Next: 02 Login\n", "- Next: 02 Login\n" + extra)
        code, out, _ = self.run_cli("check")
        self.assertEqual(code, 0)
        self.assertIn('WARN  STATUS.md: "Current state" has 11 lines, at most 10', out)


class AdoptedProjectTests(ProjectCase):
    """A repository taken over as it is: milestone 0 holds what existed, with
    no phases, and counts as finished."""

    ROADMAP = """# ROADMAP: demo

## Milestone 0: what existed before wcc

Done: adopted from the existing code

## Later

- teams
"""
    REQUIREMENTS = """# REQUIREMENTS: demo

## Milestone 0

### Core (`CORE`)

- CORE-01 the program starts [unit]; test: tests/test_app.py: test_starts
- CORE-02 a broken config is reported [unit]; no test

## Later

- TEAM-01 users can form teams

## Coverage

| Requirement | Phase | Done |
|-------------|-------|------|
"""

    def setUp(self):
        super().setUp()
        (self.pdir / "ROADMAP.md").write_text(self.ROADMAP)
        (self.pdir / "REQUIREMENTS.md").write_text(self.REQUIREMENTS)
        shutil.rmtree(self.pdir / "phases")
        self.edit("STATUS.md", "- UI-01 (01): the start page looks tidy", "- none")
        self.edit("STATUS.md", "STATUS: IN_PROGRESS", "STATUS: IDEA")

    def test_the_documents_of_an_adopted_project_pass(self):
        code, out, err = self.run_cli("set-status", "DONE", "--force")
        self.assertEqual(code, 0, err)
        code, out, _ = self.run_cli("check")
        self.assertEqual(code, 0, out)
        self.assertIn("0 errors", out)
        code, out, _ = self.run_cli("status")
        self.assertEqual(code, 0)
        self.assertIn("STATUS: DONE", out)
        self.assertIn("milestone 0", out)

    def test_the_first_milestone_after_it_starts_at_phase_one(self):
        self.assertEqual(self.run_cli("next-id", "phase")[1].strip(), "01")
        text = (self.pdir / "ROADMAP.md").read_text().replace(
            "## Later", "## Milestone 1: tests\n\n- [ ] 01 Tests for what exists. Requirements: CORE-02.\n"
            "      Success criteria:\n      1. the test exists\n      2. it is green\n\n## Later")
        (self.pdir / "ROADMAP.md").write_text(text)
        reqs = (self.pdir / "REQUIREMENTS.md").read_text()
        reqs = reqs.replace("- CORE-02 a broken config is reported [unit]; no test\n", "")
        reqs = reqs.replace("## Later", "## Milestone 1\n\n### Core (`CORE`)\n\n- CORE-02 a broken config is reported [unit]\n\n## Later", 1)
        reqs += "| CORE-02 | 01 | |\n"
        (self.pdir / "REQUIREMENTS.md").write_text(reqs)
        code, out, _ = self.run_cli("check")
        self.assertEqual(code, 0, out)
        self.assertIn("Next phase: 01 Tests for what exists", self.run_cli("status")[1])


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.top = Path(self._tmp.name).resolve() / "dev"
        for name, status in (("core", "IN_PROGRESS"), ("module", "DONE")):
            pdir = self.top / name / ".project"
            pdir.mkdir(parents=True)
            (pdir / "STATUS.md").write_text(STATUS.replace("STATUS: IN_PROGRESS", f"STATUS: {status}"))
            (pdir / "ROADMAP.md").write_text(ROADMAP)
            (pdir / "BACKLOG.md").write_text("# BACKLOG\n")
        (self.top / "notes").mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def run_cli(self, folder, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["--project", str(folder), *argv])
        return code, out.getvalue(), err.getvalue()

    def test_without_a_workspace_the_projects_below_are_named(self):
        code, out, _ = self.run_cli(self.top, "status")
        self.assertIn("STATUS: none", out)
        self.assertIn("Projects in subfolders: core, module", out)
        self.assertEqual(self.run_cli(self.top, "workspace")[0], 1)
        self.assertNotIn("Workspace:", self.run_cli(self.top / "core", "status")[1])

    def test_init_and_overview(self):
        code, out, err = self.run_cli(self.top, "workspace", "init")
        self.assertEqual(code, 0, err)
        self.assertIn("created: WORKSPACE.md", out)
        self.assertIn("wcc workspace", (self.top / "CLAUDE.md").read_text())
        self.assertIn("kept: CLAUDE.md", self.run_cli(self.top, "workspace", "init")[1])
        self.assertNotIn("Handover:", self.run_cli(self.top, "status")[1])
        (self.top / "HANDOVER.md").write_text("Mode: Build, project core\n")
        self.assertIn("Handover: HANDOVER.md waits in the workspace folder", self.run_cli(self.top, "status")[1])
        (self.top / "HANDOVER.md").unlink()
        code, out, _ = self.run_cli(self.top, "status")
        self.assertIn("STATUS: workspace", out)
        self.assertIn("- core: IN_PROGRESS; next phase 02 Login; 1 manual check(s) open; 1 decision(s) open", out)
        self.assertIn("- module: DONE", out)
        self.assertNotIn("notes", out)
        self.assertNotIn("In flight", out)

    def test_a_project_finds_its_neighbours(self):
        self.run_cli(self.top, "workspace", "init")
        code, out, _ = self.run_cli(self.top / "module", "status")
        self.assertIn("STATUS: DONE", out)
        self.assertIn(f"Workspace: {self.top} (with core)", out)
        code, out, _ = self.run_cli(self.top / "module", "workspace")
        self.assertEqual(code, 0)
        self.assertIn("- core: IN_PROGRESS", out)

    def test_what_is_in_flight_is_shown(self):
        self.run_cli(self.top, "workspace", "init")
        path = self.top / "WORKSPACE.md"
        path.write_text(path.read_text().replace("- none", "- module 03-02: needs a hook for menus from core (phase N1 there)"))
        out = self.run_cli(self.top, "status")[1]
        self.assertIn("In flight:\n- module 03-02: needs a hook for menus from core (phase N1 there)", out)

    def test_a_line_in_flight_says_what_the_other_roadmap_says(self):
        self.run_cli(self.top, "workspace", "init")
        path = self.top / "WORKSPACE.md"
        path.write_text(path.read_text().replace("- none", "\n".join((
            "- module FILE-01: needs the download with an owner from core (phase 01 there)",
            "- module 03-02: needs a hook for menus from core (phases 02 and 03 there)",
            "- module 03-03: needs a card from core (phases 01 and 02 there)",
            "- module 03-04: needs a slot from core (phase N7 there)",
            "- module 03-05: needs a page from core (phases 01 to 03 there)",
            "- module: uses what phase 01 added to core, not released there yet",
            "- notes 01-01: needs a list from elsewhere (phase 01 there)"))))
        out = self.run_cli(self.top, "workspace")[1]
        self.assertIn("(phase 01 there) -> phase 01 of core is done: what waited for it can be built", out)
        self.assertIn("(phases 02 and 03 there) -> waits: phase 02, 03 of core is open", out)
        self.assertIn("(phases 01 and 02 there) -> waits: phase 02 of core is open; phase 01 of core is done\n", out)
        self.assertIn("(phase N7 there) -> phase N7 is not in the roadmap of core", out)
        self.assertIn("(phases 01 to 03 there) -> waits: phase 02, 03 of core is open; phase 01 of core is done\n", out)
        self.assertIn("- module: uses what phase 01 added to core, not released there yet\n", out)
        self.assertIn("-> no roadmap of elsewhere to look it up in", out)
        for name in ("core", "module"):
            out = self.run_cli(self.top / name, "status")[1]
            self.assertIn("In flight: module FILE-01: needs the download with an owner from core (phase 01 there) -> phase 01", out)
            self.assertNotIn("notes 01-01", out)

    def test_lines_in_flight_both_sides_have_built_are_shortened(self):
        self.run_cli(self.top, "workspace", "init")
        path = self.top / "WORKSPACE.md"
        path.write_text(path.read_text().replace("- none", "\n".join((
            "- module 01: needs the download with an owner from core (phase 01 there)",
            "- module CORE-01: needs a list from core (phase 01 there)",
            "- module AUTH-01: needs a card from core (phase 01 there)",
            "- module 02-01: needs a hook for menus from core (phase 01 there)",
            "- core 01: needs an example from module (phases 02 and 03 there)",
            "- module: uses what phase B1 added to core, not released there yet"))))
        (self.top / "module" / ".project" / "REQUIREMENTS.md").write_text(REQUIREMENTS)
        out = self.run_cli(self.top / "module", "workspace", "tidy")[1]
        self.assertEqual(out.count("built on both sides:"), 2)
        text = path.read_text()
        self.assertIn("- module: uses what phases 01, B1 added to core, not released there yet\n", text)
        self.assertNotIn("module 01:", text)
        self.assertNotIn("module CORE-01:", text)
        for kept in ("- module AUTH-01: needs", "- module 02-01: needs", "- core 01: needs", "<!-- What one project waits for"):
            self.assertIn(kept, text)
        self.assertIn("nothing to tidy", self.run_cli(self.top, "workspace", "tidy")[1])
        self.assertEqual(path.read_text(), text)
        self.assertIn("removed: module: uses what phases 01, B1", self.run_cli(self.top, "workspace", "tidy", "--released", "core")[1])
        self.assertNotIn("- module: uses what", path.read_text())
        path.write_text("# WORKSPACE\n\n## In flight\n\n- module: uses what phase 01 added to core, not released there yet\n")
        self.run_cli(self.top, "workspace", "tidy", "--released", "core")
        self.assertIn("## In flight\n\n- none\n", path.read_text())

    def test_status_says_that_the_next_phase_waits_for_another_project(self):
        self.run_cli(self.top, "workspace", "init")
        path = self.top / "WORKSPACE.md"
        nxt = docs.load_roadmap(self.top / "module" / ".project").next_phase()
        path.write_text(path.read_text().replace("- none", "\n".join((
            f"- module {nxt.id}: needs a hook for menus from core (phases 02 to 03 there)",
            f"- module {nxt.id}-02: needs a slot from core (phase 02 there)",
            f"- module {nxt.id}: needs the download from core (phase 01 there)"))))
        out = self.run_cli(self.top / "module", "status")[1]
        self.assertEqual(out.count("Next phase waits:"), 1)
        self.assertIn(f"Next phase waits: {nxt.id} for phase 02, 03 of core, open there\n", out)
        self.assertNotIn("Next phase waits:", self.run_cli(self.top / "core", "status")[1])

    def test_an_own_claude_md_is_kept_and_extended(self):
        (self.top / "CLAUDE.md").write_text("# mine\n\nown rule\n")
        self.assertIn("appended: CLAUDE.md", self.run_cli(self.top, "workspace", "init")[1])
        text = (self.top / "CLAUDE.md").read_text()
        self.assertTrue(text.startswith("# mine"))
        self.assertIn("wcc workspace", text)

    def test_a_project_is_no_workspace(self):
        code, _, err = self.run_cli(self.top / "core", "workspace", "init")
        self.assertEqual(code, 2)
        with tempfile.TemporaryDirectory() as empty:
            self.assertEqual(self.run_cli(empty, "workspace", "init")[0], 2)

    def test_a_need_phase_is_inserted_in_the_neighbour(self):
        code, out, _ = self.run_cli(self.top / "core", "insert-phase", "N", "Need of module: a hook for menus")
        self.assertEqual(out.strip(), "N1")
        self.assertEqual([p.id for p in docs.load_roadmap(self.top / "core" / ".project").phases], ["01", "N1", "02", "03"])
        self.assertEqual(self.run_cli(self.top / "core", "next-id", "N")[1].strip(), "N2")


def _record(pdir, plan, name, n, seconds, code, ago=3600.0):
    logs = pdir / "phases" / plan.split("-")[0] / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    started = time.time() - ago
    (logs / f"{plan}-{name}-{n}.run.json").write_text(json.dumps(
        {"plan": plan, "name": name, "n": n, "pid": None, "started": started, "ended": started + seconds,
         "code": code, "command": ["true"], "cwd": None}) + "\n")
    (logs / f"{plan}-{name}-{n}.log").write_text(f"line of run {n}\n")


class RunTests(ProjectCase):
    def tearDown(self):
        for record in runs.records(self.pdir, "02"):
            runs.stop(record)
        super().tearDown()

    def test_a_run_keeps_its_output_and_how_it_ended(self):
        code, out, err = self.run_cli("run", "02-01", "unit", "--", "sh", "-c", "echo hello; exit 3")
        self.assertEqual(code, 1, err)
        self.assertIn("RUN 02-01 unit 1: failed (exit 3) after 0 min", out)
        self.assertIn("hello", out)
        self.assertEqual((self.pdir / "phases" / "02" / "logs" / "02-01-unit-1.log").read_text(), "hello\n")
        self.assertNotIn("Failed long runs", out)
        code, out, _ = self.run_cli("run", "02-01", "unit", "--", "echo fine && echo done")
        self.assertEqual(code, 0)
        self.assertIn("RUN 02-01 unit 2: ok", out)
        self.assertIn("done", out)

    def test_a_run_that_outlasts_the_wait_is_waited_for_again(self):
        code, out, _ = self.run_cli("run", "02-01", "e2e", "--wait-seconds", "0.3", "--", "sh", "-c", "sleep 1.5; echo late")
        self.assertEqual(code, 0)
        self.assertIn("RUN 02-01 e2e 1: still running", out)
        self.assertIn("wcc run 02-01 e2e", out)
        code, _, err = self.run_cli("run", "02-01", "e2e", "--", "echo again")
        self.assertEqual(code, 2)
        self.assertIn("still running", err)
        code, out, _ = self.run_cli("run", "02-01", "e2e")
        self.assertEqual(code, 0)
        self.assertIn("RUN 02-01 e2e 1: ok", out)
        self.assertIn("late", out)

    def test_a_run_can_be_stopped(self):
        self.run_cli("run", "02-01", "scan", "--wait-seconds", "0.2", "--", "sleep", "60")
        code, out, _ = self.run_cli("run", "02-01", "scan", "--stop")
        self.assertIn("run 02-01 scan 1 stopped", out)
        deadline = time.time() + 5
        while runs.of(self.pdir, "02-01", "scan")[-1].running and time.time() < deadline:
            time.sleep(0.05)
        record = runs.of(self.pdir, "02-01", "scan")[-1]
        self.assertFalse(record.running)
        self.assertEqual(record.state, "stopped")

    def test_failed_long_runs_are_counted_as_repair_attempts(self):
        _record(self.pdir, "02-01", "scan", 1, 33 * 60, 1)
        _record(self.pdir, "02-01", "scan", 2, 30, 1)  # short: no attempt
        _record(self.pdir, "02-01", "scan", 3, 32 * 60, 1)
        _record(self.pdir, "02-02", "scan", 1, 40 * 60, 1)  # another plan
        last = runs.of(self.pdir, "02-01", "scan")[-1]
        lines, code = runs.report(self.pdir, last)
        self.assertEqual(code, 1)
        self.assertIn("Failed long runs of 02-01: 2", lines)
        _record(self.pdir, "02-01", "unit", 1, 11 * 60, 2)
        lines, _ = runs.report(self.pdir, runs.of(self.pdir, "02-01", "unit")[-1])
        self.assertIn("Failed long runs of 02-01: 3 - the repair attempts are used up: stop and report", lines)

    def test_an_option_is_not_taken_for_the_command(self):
        code, _, err = self.run_cli("run", "02-01", "unit", "--sto")
        self.assertEqual(code, 2)
        self.assertIn("no option of wcc run", err)
        code, _, err = self.run_cli("run", "02-01", "un-it", "--", "true")
        self.assertEqual(code, 2)

    def test_progress_names_the_runs_of_a_plan(self):
        (self.pdir / "phases" / "run-02.jsonl").write_text(_stream(*ProgressTests.RUNNING), encoding="utf-8")
        _record(self.pdir, "02-01", "scan", 1, 33 * 60, 1)
        _record(self.pdir, "02-01", "scan", 2, 32 * 60, 1)
        self.run_cli("run", "02-01", "scan", "--wait-seconds", "0.5", "--", "sh", "-c", "echo 'active scan 41 %'; sleep 60")
        code, out, _ = self.run_cli("progress")
        self.assertRegex(out, r'Runs: 02-01 scan: run 3 for 0 min, last line "active scan 41 %"; 2 failed \(33 min, 32 min\)')

    def test_news_names_a_run_that_began_and_how_it_ended(self):
        news = runs.News(self.pdir, "02")
        self.assertEqual(news.lines(), [])
        self.run_cli("run", "02-01", "e2e", "--wait-seconds", "0.2", "--", "sh", "-c", "sleep 1; exit 4")
        self.assertEqual(news.lines(), ["run 02-01 e2e 1: started"])
        runs.wait(runs.of(self.pdir, "02-01", "e2e")[-1], 10, poll=0.05)
        self.assertEqual(news.lines(), ["run 02-01 e2e 1: failed (exit 4) after 0 min"])
        self.assertEqual(news.lines(), [])


class PlanLimitTests(ProjectCase):
    def test_the_limit_is_ninety_minutes_unless_the_project_names_one(self):
        self.assertEqual(progress.plan_limit(self.pdir), 90)
        with open(self.root / "CLAUDE.md", "a") as handle:
            handle.write("\nPlan limit: 240 min\n")
        self.assertEqual(progress.plan_limit(self.pdir), 240)

    def test_an_agent_over_the_limit_is_named_once_per_span(self):
        path = self.pdir / "phases" / "run-02.jsonl"
        path.write_text(_stream(*ProgressTests.RUNNING), encoding="utf-8")
        run = progress.load(path)
        began = run.running["t2"].at
        said = {}
        self.assertEqual(progress.over_limit(run, began + 89 * 60, 90, said), [])
        self.assertEqual(progress.over_limit(run, began + 91 * 60, 90, said),
                         ["wcc:implementer: Plan 02-01 works for 91 min"])
        self.assertEqual(progress.over_limit(run, began + 120 * 60, 90, said), [])
        self.assertEqual(len(progress.over_limit(run, began + 182 * 60, 90, said)), 1)

    def test_wait_returns_while_the_phase_goes_on(self):
        path = self.pdir / "phases" / "run-02.jsonl"
        path.write_text(_stream(*ProgressTests.RUNNING), encoding="utf-8")
        process = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True)
        try:
            (self.pdir / "phases" / "run-02.pid").write_text(f"{process.pid}\n")
            _record(self.pdir, "02-01", "scan", 1, 33 * 60, 1)
            out = progress.wait(self.pdir, "02", poll=0.05, cpu=lambda pid: None, quiet_minutes=10**7)
            self.assertIn("over the plan limit of 90 min: wcc:implementer: Plan 02-01 works for", out[0])
            self.assertIn("Runs: 02-01 scan: 1 failed (33 min)", out)
            self.assertIsNone(process.poll())
            seen = json.loads((self.pdir / "phases" / "run-02.seen").read_text())
            self.assertIn("t2", seen["limits"])
        finally:
            process.kill()
            process.wait()


class StopTests(ProjectCase):
    def test_stop_ends_what_the_phase_started_beyond_its_own_group(self):
        inner = "import subprocess,sys,time;subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)'],start_new_session=True);time.sleep(60)"
        process = subprocess.Popen([sys.executable, "-c", inner], start_new_session=True)
        try:
            (self.pdir / "phases" / "run-02.pid").write_text(f"{process.pid}\n")
            deadline = time.time() + 5
            while not phases.descendants(process.pid) and time.time() < deadline:
                time.sleep(0.05)
            below = phases.descendants(process.pid)
            self.assertEqual(len(below), 1)
            self.run_cli("run", "02-01", "scan", "--wait-seconds", "0.2", "--", "sleep", "60")
            out = phases.stop(self.pdir, "02", docker=lambda *args: None, grace=2)
            self.assertEqual(out[0], "phase 02 stopped")
            self.assertIn("stopped: run 02-01 scan 1", out)
            self.assertTrue(any("process(es) the phase had started" in line for line in out))
            self.assertEqual(out[-1], "containers: not looked for (no docker command that answers)")
            process.wait(timeout=5)
            deadline = time.time() + 5
            while phases._lives(below[0]) and time.time() < deadline:
                time.sleep(0.05)
            self.assertFalse(phases._lives(below[0]))
            self.assertFalse(runs.of(self.pdir, "02-01", "scan")[-1].running)
        finally:
            process.kill()

    def test_containers_of_the_plans_are_stopped_and_those_of_the_main_checkout_named(self):
        calls = []

        def docker(*args):
            calls.append(args)
            if args[0] == "ps":
                return (f"aaa\tplan-db-1\t{self.root}/.claude/worktrees/02-01\n"
                        f"bbb\tmy-app-1\t{self.root}\n"
                        "ccc\tother-1\t/somewhere/else\n"
                        "ddd\tplain\t\n")
            return ""

        out = phases.stop(self.pdir, "02", docker=docker)
        self.assertEqual(out[0], "phase 02 is not running")
        self.assertIn(("stop", "aaa"), calls)
        self.assertIn("containers stopped: plan-db-1 (started from the plans' worktrees)", out)
        self.assertIn("containers left running: my-app-1 - started from the main checkout, they may be the user's own", out)
        self.assertNotIn("nothing of the phase is left running", out)


class RunFromAWorktreeTests(GitProjectCase):
    def test_a_run_started_in_a_worktree_lands_in_the_phase_folder_of_the_main_checkout(self):
        _git(self.root, "add", ".project/STATUS.md")
        _git(self.root, "commit", "-q", "-m", "documents")
        self.run_cli("worktree", "add", "02-01")
        tree = self.place / "02-01"
        self.assertTrue((tree / ".project" / "STATUS.md").exists())
        self.assertEqual(runs.home(tree / ".project"), self.pdir.resolve())
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["--project", str(tree), "run", "02-01", "unit", "--", "echo", "here"])
        self.assertEqual(code, 0, err.getvalue())
        self.assertTrue((self.pdir / "phases" / "02" / "logs" / "02-01-unit-1.log").exists())
        self.assertFalse((tree / ".project" / "phases").exists())

    def test_a_run_outside_the_worktree_of_its_plan_is_said_not_to_count_for_it(self):
        _git(self.root, "add", ".project/STATUS.md")
        _git(self.root, "commit", "-q", "-m", "documents")
        self.run_cli("worktree", "add", "02-ci")
        tree = self.place / "02-ci"
        here = os.getcwd()
        self.addCleanup(os.chdir, here)
        os.chdir(self.root)
        _, out, _ = self.run_cli("run", "02-ci", "local", "--", "echo", "fine")
        self.assertIn(f"Not in the worktree of 02-ci: this run was started outside {tree.resolve()}", out.splitlines()[1])
        self.assertIn("Not in the worktree", self.run_cli("run", "02-ci", "local")[1])  # also when asked again
        _, out, _ = self.run_cli("run", "02", "unit", "--", "echo", "fine")
        self.assertNotIn("Not in the worktree", out)
        (tree / "sub").mkdir()
        os.chdir(tree / "sub")
        _, out, _ = self.run_cli("run", "02-ci", "local", "--", "echo", "fine")
        self.assertNotIn("Not in the worktree", out)

    def test_a_run_of_the_phase_on_files_not_committed_is_said_not_to_count(self):
        _git(self.root, "add", ".project/STATUS.md")
        _git(self.root, "commit", "-q", "-m", "documents")
        head = _git(self.root, "rev-parse", "--short", "HEAD").strip()
        code, out, err = self.run_cli("run", "02", "unit", "--", "echo", "fine")
        self.assertEqual(code, 0, err)
        self.assertIn(f"RUN 02 unit 1: ok after 0 min at {head}", out)
        self.assertNotIn("Not committed", out)
        (self.pdir / "STATUS.md").write_text((self.pdir / "STATUS.md").read_text() + "\n")
        _, out, _ = self.run_cli("run", "02", "unit", "--", "echo", "fine")
        self.assertNotIn("Not committed", out)  # planning documents change at every close
        (self.root / "app.txt").write_text("two\n")
        (self.root / "new.txt").write_text("new\n")
        _, out, _ = self.run_cli("run", "02", "unit", "--", "echo", "fine")
        self.assertIn("Not committed when it began: 2 file(s) outside .project/", out)
        self.assertIn("does not count for `Checks:`", out)
        _, out, _ = self.run_cli("run", "02", "lint", "--wait-seconds", "0.2", "--", "sh", "-c", "sleep 1")
        self.assertIn("still running", out)
        self.assertIn("Not committed when it began", out)
        _, out, _ = self.run_cli("run", "02-01", "unit", "--", "echo", "fine")
        self.assertNotIn("Not committed", out)  # a plan runs its checks before it commits
        for record in runs.records(self.pdir, "02"):
            runs.stop(record)


class DropTests(GitProjectCase):
    def setUp(self):
        super().setUp()
        _git(self.root, "checkout", "-q", "-b", "wcc/milestone-1")
        _git(self.root, "checkout", "-q", "-b", "wcc/phase-02")
        (self.root / "app.txt").write_text("two\n")
        _git(self.root, "commit", "-q", "-am", "work of the phase")
        self.run_cli("worktree", "add", "02-01")
        (self.pdir / "phases" / "run-02.jsonl").write_text("{}\n")
        self.roadmap = (self.pdir / "ROADMAP.md").read_text()

    def drop(self, phase, yes):
        return phases.drop(self.pdir, phase, yes, docker=lambda *args: None)

    def test_without_yes_it_only_says_what_it_would_remove(self):
        lines, clean = self.drop("02", False)
        text = "\n".join(lines)
        self.assertIn("this would be removed, with --yes", text)
        self.assertIn(f"worktree: {(self.place / '02-01').resolve()}", text)
        self.assertIn("branch: wcc/plan-02-01", text)
        self.assertIn("branch: wcc/phase-02 (1 commit(s) that are in no other branch)", text)
        self.assertTrue((self.place / "02-01").exists())
        self.assertTrue((self.pdir / "phases" / "02").exists())

    def test_with_yes_the_phase_is_gone_and_the_documents_stay(self):
        lines, clean = self.drop("02", True)
        self.assertTrue(clean, lines)
        self.assertEqual(_git(self.root, "rev-parse", "--abbrev-ref", "HEAD").strip(), "wcc/milestone-1")
        self.assertEqual(_git(self.root, "branch", "--list", "wcc/phase-02", "wcc/plan-02-*").strip(), "")
        self.assertFalse((self.place / "02-01").exists())
        self.assertFalse((self.pdir / "phases" / "02").exists())
        self.assertFalse((self.pdir / "phases" / "run-02.jsonl").exists())
        self.assertEqual((self.root / "app.txt").read_text(), "one\n")
        self.assertEqual((self.pdir / "ROADMAP.md").read_text(), self.roadmap)
        self.assertEqual(self.drop("02", True), (["nothing of phase 02 is in this checkout"], True))

    def test_a_done_phase_is_not_removed(self):
        code, _, err = self.run_cli("phase-drop", "01", "--yes")
        self.assertEqual(code, 2)
        self.assertIn("done and merged", err)

    def test_uncommitted_work_on_the_phase_branch_stops_it(self):
        (self.root / "app.txt").write_text("three\n")
        with self.assertRaises(docs.WccError):
            self.drop("02", True)
        self.assertNotEqual(_git(self.root, "branch", "--list", "wcc/phase-02").strip(), "")
        self.assertTrue((self.pdir / "phases" / "02").exists())


class TakeOverTests(GitProjectCase):
    def setUp(self):
        super().setUp()
        _git(self.root, "checkout", "-q", "-b", "wcc/milestone-1")
        _git(self.root, "checkout", "-q", "-b", "wcc/phase-02")
        for text in ("two\n", "three\n"):
            (self.root / "app.txt").write_text(text)
            _git(self.root, "commit", "-q", "-am", f"plan step {text.strip()}")
        self.head = _git(self.root, "rev-parse", "--short", "HEAD").strip()

    def test_a_phase_becomes_one_commit_with_its_title_requirements_and_plans(self):
        code, out, err = self.run_cli("phase-merge", "02")
        self.assertEqual(code, 0, err)
        self.assertEqual(_git(self.root, "rev-parse", "--abbrev-ref", "HEAD").strip(), "wcc/milestone-1")
        self.assertEqual(_git(self.root, "rev-list", "--count", "main..HEAD").strip(), "1")
        self.assertEqual(_git(self.root, "rev-list", "--count", "--merges", "HEAD").strip(), "0")
        self.assertEqual((self.root / "app.txt").read_text(), "three\n")
        message = _git(self.root, "log", "-1", "--format=%B")
        self.assertTrue(message.startswith("Phase 02: Login\n"), message)
        self.assertIn("Requirements: AUTH-01, AUTH-02", message)
        self.assertIn("- 02-01 Sign up", message)
        self.assertIn("One commit for the 2 commit(s) of wcc/phase-02", message)
        self.assertIn(f"a check that ran on {self.head} stands for", out)
        self.assertIn("branch deleted: wcc/phase-02", out)
        self.assertEqual(_git(self.root, "branch", "--list", "wcc/phase-02").strip(), "")

    def test_the_branches_of_plans_the_phase_holds_go_with_it_and_others_stay(self):
        _git(self.root, "branch", "wcc/plan-02-01", "HEAD~1")
        _git(self.root, "branch", "wcc/plan-03-01")
        _git(self.root, "checkout", "-q", "-b", "wcc/plan-02-02")
        (self.root / "app.txt").write_text("open\n")
        _git(self.root, "commit", "-q", "-am", "not merged")
        _git(self.root, "checkout", "-q", "wcc/phase-02")
        code, out, err = self.run_cli("phase-merge", "02")
        self.assertEqual(code, 0, err)
        self.assertIn("branch deleted: wcc/plan-02-01", out)
        self.assertIn("branch kept: wcc/plan-02-02 - it has work that is not in wcc/phase-02", out)
        self.assertEqual(_git(self.root, "branch", "--list", "wcc/plan-*", "--format=%(refname:short)").split(), ["wcc/plan-02-02", "wcc/plan-03-01"])

    def test_a_phase_with_a_letter_is_found_however_its_id_is_written(self):
        _git(self.root, "checkout", "-q", "wcc/milestone-1")
        self.run_cli("insert-phase", "T", "Tooling: fast tests")
        _git(self.root, "add", "-A", ".project")
        _git(self.root, "commit", "-q", "-m", "a tooling phase")
        _git(self.root, "checkout", "-q", "-b", "wcc/phase-t1")
        (self.root / "app.txt").write_text("four\n")
        _git(self.root, "commit", "-q", "-am", "plan step")
        for given in ("T1", "t1"):
            with self.subTest(given=given):
                code, out, err = self.run_cli("phase-merge", given)
                self.assertEqual(code, 0, err)
                self.assertIn("phase T1 is on wcc/milestone-1", out)
                self.assertEqual(_git(self.root, "log", "-1", "--format=%s").strip(), "Phase T1: Tooling: fast tests")
                _git(self.root, "checkout", "-q", "-b", "wcc/phase-t1")
                (self.root / "app.txt").write_text(f"five {given}\n")
                _git(self.root, "commit", "-q", "-am", "another step")

    def test_it_says_when_the_base_branch_changed_code_meanwhile(self):
        _git(self.root, "checkout", "-q", "wcc/milestone-1")
        (self.root / "other.txt").write_text("from another session\n")
        _git(self.root, "add", "other.txt")
        _git(self.root, "commit", "-q", "-m", "a change on the base branch")
        _git(self.root, "checkout", "-q", "wcc/phase-02")
        code, out, _ = self.run_cli("phase-merge", "02")
        self.assertEqual(code, 0)
        self.assertIn("no check that ran on the phase's branch stands for", out)
        self.assertEqual((self.root / "app.txt").read_text(), "three\n")
        self.assertTrue((self.root / "other.txt").exists())

    def test_a_conflict_leaves_everything_as_it_was(self):
        _git(self.root, "checkout", "-q", "wcc/milestone-1")
        (self.root / "app.txt").write_text("elsewhere\n")
        _git(self.root, "commit", "-q", "-am", "the same line on the base branch")
        base = _git(self.root, "rev-parse", "HEAD").strip()
        _git(self.root, "checkout", "-q", "wcc/phase-02")
        code, _, err = self.run_cli("phase-merge", "02")
        self.assertEqual(code, 2)
        self.assertIn("merge wcc/milestone-1 into wcc/phase-02", err)
        self.assertEqual(_git(self.root, "rev-parse", "--abbrev-ref", "HEAD").strip(), "wcc/phase-02")
        self.assertEqual(_git(self.root, "rev-parse", "wcc/milestone-1").strip(), base)
        self.assertEqual(_git(self.root, "status", "--porcelain", "--untracked-files=no").strip(), "")

    def test_uncommitted_work_and_an_empty_branch_are_refused(self):
        (self.root / "app.txt").write_text("four\n")
        code, _, err = self.run_cli("phase-merge", "02")
        self.assertEqual(code, 2)
        self.assertIn("uncommitted changes", err)
        _git(self.root, "checkout", "-q", "--", "app.txt")
        self.run_cli("phase-merge", "02")
        code, _, err = self.run_cli("phase-merge", "02")
        self.assertEqual(code, 2)
        self.assertIn("there is no branch wcc/phase-02", err)


class OverlapTests(GitProjectCase):
    def _plan(self, name, files):
        self.run_cli("worktree", "add", name)
        tree = self.place / name
        for path, text in files.items():
            (tree / path).parent.mkdir(parents=True, exist_ok=True)
            (tree / path).write_text(text)
            _git(tree, "add", path)
        _git(tree, "commit", "-q", "-m", name)

    def test_files_two_plans_change_are_named_before_the_merge(self):
        _git(self.root, "checkout", "-q", "-b", "wcc/phase-02")
        self.assertEqual(phases.overlap(self.pdir, "02"), ["no plan branch of phase 02"])
        self._plan("02-01", {"app.txt": "one\ntwo\n", "a.txt": "a\n"})
        self._plan("02-02", {"app.txt": "zero\none\n", "b.txt": "b\n", ".project/x.md": "x\n"})
        self._plan("02-03", {"c.txt": "c\n"})
        code, out, err = self.run_cli("plan", "overlap", "02")
        self.assertEqual(code, 0, err)
        self.assertEqual(out.strip(), "app.txt: 02-01, 02-02")

    def test_a_file_the_phase_changed_since_the_plan_began_is_named_and_a_merged_plan_is_not(self):
        _git(self.root, "checkout", "-q", "-b", "wcc/phase-02")
        self._plan("02-01", {"a.txt": "a\n"})
        self._plan("02-02", {"a.txt": "other\n", "b.txt": "b\n"})
        _git(self.root, "merge", "-q", "--no-ff", "-m", "merge 02-01", "wcc/plan-02-01")
        self.assertEqual(phases.overlap(self.pdir, "02"), ["a.txt: 02-02, the phase's branch since then"])
        self._plan("02-03", {"d.txt": "d\n"})
        self.assertEqual(phases.overlap(self.pdir, "02"), ["a.txt: 02-02, the phase's branch since then"])
        _git(self.root, "worktree", "remove", "--force", str(self.place / "02-02"))
        _git(self.root, "branch", "-q", "-D", "wcc/plan-02-02")
        self.assertEqual(phases.overlap(self.pdir, "02"), ["no file is changed by two plans"])


class LeftInDockerTests(GitProjectCase):
    def test_containers_and_images_of_the_worktrees_are_listed_also_for_a_worktree_that_is_gone(self):
        self.run_cli("worktree", "add", "02-01")
        asked = []

        def docker(*args):
            asked.append(args)
            if args[0] == "ps":
                return (f"gone-db-1\texited\t{self.root}/.claude/worktrees/02-07\t02-07\n"
                        f"my-app-1\trunning\t{self.root}\tapp\n"
                        "other-1\trunning\t/somewhere/else\tother\n"
                        "plain\trunning\t\t\n")
            if args[0] == "images":
                return {"label=com.docker.compose.project=02-07": "02-07-app:latest\n",
                        "label=com.docker.compose.project=02-01": "02-01-app:latest\n"}.get(args[2], "")
            return ""

        out = phases.left_in_docker(self.root, docker)
        self.assertEqual(out, [
            f"container: gone-db-1 (exited, started from {self.root}/.claude/worktrees/02-07)",
            "image: 02-07-app:latest (built by Compose for 02-07)",
            "image: 02-01-app:latest (built by Compose for 02-01)",
        ])
        self.assertEqual(asked[0][:2], ("ps", "-a"))
        self.assertNotIn("label=com.docker.compose.project=app", [a[2] for a in asked if a[0] == "images"])
        self.assertEqual(phases.left_in_docker(self.root, lambda *args: None), [])


class FolderTests(GitProjectCase):
    def setUp(self):
        super().setUp()
        for n in range(4):
            self._file(f"src/Mail/m{n}.txt", "x\n")
        self._file("src/Big.txt", "line\n" * 395)
        self._file("src/Small.txt", "line\n" * 10)
        self._file("composer.lock", "line\n" * 395)
        _git(self.root, "commit", "-q", "-m", "files")
        _git(self.root, "checkout", "-q", "-b", "wcc/milestone-1")  # the base branch STATUS.md names

    def _file(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        _git(self.root, "add", name)

    def test_without_a_limit_folders_are_not_counted(self):
        code, out, err = self.run_cli("folders")
        self.assertEqual(code, 0, err)
        self.assertIn("folders: not counted (no `Folder limit: <n>` in the project CLAUDE.md)", out)
        self.assertIn("nothing over the limits", out)

    def test_folders_over_the_limit_and_for_a_phase_only_what_it_added_to(self):
        with open(self.root / "CLAUDE.md", "a", encoding="utf-8") as handle:
            handle.write("\n- Folder limit: 3 files\n")
        self.assertEqual(structure.report(self.pdir), ["over the limit: src/Mail holds 4 files (limit 3)"])
        _git(self.root, "checkout", "-q", "-b", "wcc/phase-02")
        self.assertEqual(structure.report(self.pdir, "02"), ["nothing over the limits in what this phase added"])
        for n in range(4):
            self._file(f"src/New/n{n}.txt", "x\n")
        self._file("src/Big.txt", "line\n" * 420)
        self._file("src/Small.txt", "line\n" * 30)
        self._file("composer.lock", "line\n" * 900)
        self._file(".project/notes.md", "line\n" * 900)
        _git(self.root, "commit", "-q", "-m", "phase")
        self.assertEqual(structure.report(self.pdir, "02"), [
            "over the limit: src/New holds 4 files (limit 3), 4 added by this phase",
            "grew: src/Big.txt has 420 lines, 25 more than before this phase",
        ])
        _git(self.root, "checkout", "-q", "-b", "wcc/plan-02-01")
        self._file("src/New/late.txt", "x\n")
        self._file("src/Mail/late.txt", "x\n")
        self._file("src/Big.txt", "line\n" * 421)
        _git(self.root, "commit", "-q", "-m", "plan")
        _git(self.root, "checkout", "-q", "wcc/phase-02")
        self.assertEqual(structure.report(self.pdir, "02-01"), [
            "over the limit: src/Mail holds 5 files (limit 3), 1 added by this plan",
            "over the limit: src/New holds 5 files (limit 3), 1 added by this plan",
            "grew: src/Big.txt has 421 lines, 1 more than before this plan",
        ])
        self.assertIn("there is no branch wcc/plan-02-09", self.run_cli("folders", "02-09")[2])

    def test_status_says_what_is_over_the_limits(self):
        self._file("docs/long.md", "line\n" * 1001)
        self._file("package-lock.json", "line\n" * 1001)
        self.assertNotIn("Structure:", self.run_cli("status")[1])  # the project agreed no limit
        with open(self.root / "CLAUDE.md", "a", encoding="utf-8") as handle:
            handle.write("\n- Folder limit: 3 files\n")
        self.assertIn("Structure: 1 folder(s) over the limit and 1 file(s) of more than 1000 lines; `wcc folders` names them", self.run_cli("status")[1])
        self.assertIn("long: docs/long.md has 1001 lines", structure.report(self.pdir))


class RunNamesInTheTextsTests(unittest.TestCase):
    def test_every_run_a_skill_or_agent_names_is_a_name_the_tool_takes(self):
        import re
        root = Path(__file__).resolve().parents[1]
        found = []
        for path in [*(root / "skills").rglob("*.md"), *(root / "agents").glob("*.md")]:
            for plan, name in re.findall(r"wcc run\s+(<[^>]*>\S*|[^\s<]\S*)\s+([^\s`<-]\S*)", path.read_text(encoding="utf-8")):
                found.append(name)
                runs._check("03-ci" if plan.endswith("-ci") else "03", name.rstrip("`,.;)"))
        self.assertIn("local", found)


if __name__ == "__main__":
    unittest.main()
