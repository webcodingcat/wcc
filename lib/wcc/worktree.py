"""The worktrees the plans of a phase are built in.

A worktree holds what is committed and nothing else: no `.env`, no
installed packages. `add` makes one that runs: it copies the secret files
(`.env`, and what the project's deny rules protect) without showing them
to anybody and runs the commands the project CLAUDE.md
lists under "Checkout setup". `remove` runs the commands under "Checkout
cleanup", which take away what the setup made outside the folder, takes
the worktree away again and says what it could not delete; `leftovers` finds the folders git no longer knows.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import terms
from .docs import HEADING_RE, WccError, read

NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
    except OSError as exc:
        raise WccError(f"git cannot be run: {exc}") from exc


def _last_line(result: subprocess.CompletedProcess) -> str:
    lines = [line for line in (result.stderr or result.stdout or "").splitlines() if line.strip()]
    return lines[-1].strip() if lines else f"exit code {result.returncode}"


def folder(root: Path) -> Path:
    """Where the worktrees of this project live."""
    named = _git(root, "config", "--get", terms.WORKTREES_CONFIG).stdout.strip()
    if named:
        path = Path(named).expanduser()
        return path if path.is_absolute() else root / path
    return root / terms.WORKTREES_DIR


def old_folder(root: Path) -> Path:
    return root.with_name(root.name + terms.OLD_WORKTREES_SUFFIX)


def registered(root: Path) -> Dict[Path, str]:
    """Path -> branch of every worktree git lists, the main checkout aside."""
    result = _git(root, "worktree", "list", "--porcelain")
    if result.returncode != 0:
        raise WccError(f"{root} is no git repository: {_last_line(result)}")
    found: Dict[Path, str] = {}
    path: Optional[Path] = None
    for line in result.stdout.splitlines():
        if line.startswith("worktree "):
            path = Path(line[len("worktree "):]).resolve()
            found[path] = ""
        elif line.startswith("branch ") and path is not None:
            found[path] = line[len("branch "):].replace("refs/heads/", "", 1)
    found.pop(root.resolve(), None)
    return found


def setup_commands(root: Path, heading: str = terms.CHECKOUT_SETUP_HEADING) -> List[str]:
    """The lines of the first code block under "Checkout setup" (or the
    heading named) in the project CLAUDE.md, without comments."""
    path = root / "CLAUDE.md"
    if not path.exists():
        return []
    commands: List[str] = []
    found = inside = False
    for line in read(path).splitlines():
        if not found:
            found = line.startswith(heading)
        elif line.strip().startswith("```"):
            if inside:
                break
            inside = True
        elif inside:
            # a "#" in the block is a comment of the shell, not a heading
            if line.strip() and not line.strip().startswith("#"):
                commands.append(line.strip())
        elif HEADING_RE.match(line):
            break  # the section ended without a block
    return commands


def has_setup_section(root: Path) -> bool:
    path = root / "CLAUDE.md"
    if not path.exists():
        return False
    return any(HEADING_RE.match(line) and line.startswith(terms.CHECKOUT_SETUP_HEADING)
               for line in read(path).splitlines())


def _shell(command: str, where: Path) -> subprocess.CompletedProcess:
    shell = shutil.which("sh")
    if shell:
        return subprocess.run([shell, "-c", command], cwd=where, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    return subprocess.run(command, shell=True, cwd=where, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)


def run_cleanup(root: Path, where: Path) -> Tuple[List[str], bool]:
    """Runs the "Checkout cleanup" commands in a worktree that is about to
    go: they take away what "Checkout setup" and the runs made outside the
    folder (a database, a volume). A command that fails is named and the
    others still run, because the worktree goes either way. Returns the
    lines to print and whether all of them passed."""
    commands = setup_commands(root, terms.CHECKOUT_CLEANUP_HEADING)
    out: List[str] = []
    for command in commands:
        try:
            result = _shell(command, where)
            failed = None if result.returncode == 0 else f"exit code {result.returncode}: {_last_line(result)}"
        except OSError as exc:
            failed = str(exc)
        if failed:
            out.append(f"left: what `{command}` removes - it failed in {where} ({failed})")
    if commands and not out:
        return [f"checkout cleanup: {len(commands)} command(s) run"], True
    return out, not out


def run_setup(root: Path, where: Path) -> int:
    """Runs the "Checkout setup" commands in a checkout. Returns their number."""
    commands = setup_commands(root)
    for command in commands:
        try:
            result = _shell(command, where)
        except OSError as exc:
            raise WccError(f"checkout setup: `{command}` cannot be run in {where}: {exc}") from exc
        if result.returncode != 0:
            tail = "\n".join(((result.stdout or "") + (result.stderr or "")).splitlines()[-15:])
            raise WccError(f"checkout setup: `{command}` failed in {where} (exit code {result.returncode})\n{tail}")
    return len(commands)


SECRET_RULE_RE = re.compile(r"^Read\((?://\*\*/|\./|\*\*/)?([A-Za-z0-9._-]+)\)$")


def secret_files(root: Path) -> List[str]:
    """The files a worktree gets a copy of: `.env` and `.env.local`, and
    every file in the project root that a rule in `permissions.deny` of
    `.claude/settings.json` keeps agents from reading. What is copied is
    what is protected."""
    names = list(terms.ENV_FILES)
    try:
        deny = json.loads(read(root / ".claude" / "settings.json")).get("permissions", {}).get("deny", [])
    except (OSError, ValueError, AttributeError):
        deny = []
    for rule in deny if isinstance(deny, list) else []:
        m = SECRET_RULE_RE.match(rule) if isinstance(rule, str) else None
        if m and m.group(1) not in names:
            names.append(m.group(1))
    return names


def _check_name(name: str) -> None:
    if not NAME_RE.match(name):
        raise WccError(f"'{name}' is no name for a worktree: letters, digits, '.', '_' and '-' only")


def _tracked(where: Path, name: str) -> bool:
    return _git(where, "ls-files", "--error-unmatch", name).returncode == 0


def add(pdir: Path, name: str, base: Optional[str] = None) -> List[str]:
    """Creates the worktree of a plan on its branch and makes it run."""
    _check_name(name)
    root = pdir.parent
    path = folder(root) / name
    branch = terms.PLAN_BRANCH_PREFIX + name.lower()
    known = registered(root)
    if path.resolve() in known:
        return [f"worktree: {path}", f"branch: {known[path.resolve()] or 'detached'}", "exists already: nothing done"]
    if path.exists():
        raise WccError(f"{path} exists, but git does not list it as a worktree: it is left over from an earlier "
                       "run; look into it and delete it, or take another name")
    path.parent.mkdir(parents=True, exist_ok=True)
    if _git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}").returncode == 0:
        result = _git(root, "worktree", "add", str(path), branch)
    else:
        result = _git(root, "worktree", "add", "-b", branch, str(path), *([base] if base else []))
    if result.returncode != 0:
        raise WccError(f"git worktree add failed: {_last_line(result)}")
    out = [f"worktree: {path}", f"branch: {branch}"]
    copied = []
    for env in secret_files(root):
        if (root / env).is_file() and not (path / env).exists():
            shutil.copy2(root / env, path / env)
            copied.append(env)
    if copied:
        out.append(f"copied: {', '.join(copied)} (never read, print or commit them)")
    count = run_setup(root, path)
    out.append(f"checkout setup: {count} command(s) run" if count else "checkout setup: none listed in CLAUDE.md")
    return out


def remove(pdir: Path, name: str) -> Tuple[List[str], bool]:
    """Removes the worktree of a plan and its merged branch. Returns the
    lines to print and whether nothing is left."""
    _check_name(name)
    root = pdir.parent
    path = folder(root) / name
    known = registered(root)
    if path.resolve() not in known and (old_folder(root) / name).resolve() in known:
        path = old_folder(root) / name  # made by a version before 0.41
    if path.resolve() not in known:
        if path.exists():
            return [f"left: {path} - git does not list it as a worktree, so it was not touched"], False
        return [f"no worktree {name}"], True
    branch = known[path.resolve()]
    out: List[str] = []
    clean = True
    # git refuses a worktree with work that is not committed; one that
    # stays keeps what its tests need
    if not path.is_dir():
        out.append(f"gone already: {path} - its folder was deleted before")
        if setup_commands(root, terms.CHECKOUT_CLEANUP_HEADING):
            out.append(f'left: what "{terms.CHECKOUT_CLEANUP_HEADING.lstrip('# ')}" removes for {name}, made outside its folder - the commands need the folder')
            clean = False
    elif not _git(path, "status", "--porcelain").stdout.strip():
        out, clean = run_cleanup(root, path)
    for env in secret_files(root):
        # the copies `add` made; a project that tracks the file keeps git's own
        if (path / env).is_file() and not _tracked(path, env):
            (path / env).unlink()
    result = _git(root, "worktree", "remove", str(path))
    if result.returncode != 0:
        return out + [f"left: {path} - {_last_line(result)}"], False
    out.append(f"removed: {path}")
    if path.exists():
        out.append(f"left: {path} - git let go of it, but files remain that this user cannot delete")
        clean = False
    if branch:
        deleted = _git(root, "branch", "-d", branch)
        out.append(f"branch deleted: {branch}" if deleted.returncode == 0 else f"branch kept: {branch} - {_last_line(deleted)}")
    parent = path.parent
    if parent.is_dir() and not any(parent.iterdir()):
        parent.rmdir()
    return out, clean


def proven(root: Path) -> Optional[bool]:
    """Whether the setup's trial run of the worktrees passed in this
    checkout; None where there is no git repository."""
    if _git(root, "rev-parse", "--git-dir").returncode != 0:
        return None
    return _git(root, "config", "--get", terms.PROVEN_CONFIG).stdout.strip() == "yes"


def set_proven(root: Path) -> None:
    result = _git(root, "config", terms.PROVEN_CONFIG, "yes")
    if result.returncode != 0:
        raise WccError(f"cannot note it: {_last_line(result)}")


def leftovers(root: Path) -> List[Path]:
    """Folders in the place of the worktrees, old or new, that git does not
    list. An earlier run could not delete them."""
    try:
        known = set(registered(root))
    except WccError:
        return []
    found: List[Path] = []
    for place in (folder(root), old_folder(root)):
        if place.is_dir():
            found += sorted(p for p in place.iterdir() if p.is_dir() and p.resolve() not in known)
    return found


def listing(pdir: Path) -> List[str]:
    root = pdir.parent
    out = [f"{path} ({branch or 'detached'})" for path, branch in sorted(registered(root).items())]
    out += [f"{path} (left over: git does not list it)" for path in leftovers(root)]
    return out or ["no worktrees"]
