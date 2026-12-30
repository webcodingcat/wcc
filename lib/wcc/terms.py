"""The key terms of the project files, in one place.

The skills and agents search the planning documents for these words (see
"Language" in the plugin's CLAUDE.md). Whoever renames one changes it here
too.
"""

STATUS_PREFIX = "STATUS:"
STATUS_VALUES = (
    "IDEA",
    "IDEA_DONE",
    "SPEC_REVIEW",
    "READY",
    "IN_PROGRESS",
    "MANUAL_CHECK",
    "BLOCKED",
    "DONE",
)

# From -> allowed next values. Going back before the approval is allowed:
# the conversation may return from Design to Problem.
TRANSITIONS = {
    None: ("IDEA",),
    "IDEA": ("IDEA_DONE",),
    "IDEA_DONE": ("SPEC_REVIEW", "IDEA"),
    "SPEC_REVIEW": ("READY", "IDEA_DONE", "IDEA"),
    "READY": ("IN_PROGRESS", "MANUAL_CHECK", "BLOCKED", "DONE"),
    "IN_PROGRESS": ("READY", "MANUAL_CHECK", "BLOCKED", "DONE"),
    "MANUAL_CHECK": ("READY", "IN_PROGRESS", "BLOCKED", "DONE"),
    "BLOCKED": ("READY", "IN_PROGRESS"),
    "DONE": ("READY",),
}

TEST_LEVELS = ("unit", "e2e", "none", "manual")
# Phases inserted beside the numbered ones: feedback, backlog, tooling (the
# development environment), need (what another project needs from this one).
PHASE_KINDS = ("F", "B", "T", "N")
SEVERITIES = ("security", "data", "bug", "later", "minor")

MILESTONE_HEADING = "## Milestone"
LATER_HEADING = "## Later"
OUT_OF_SCOPE_HEADING = "## Out of scope"
COVERAGE_HEADING = "## Coverage"
OPEN_CHECKS_HEADING = "## Open manual checks"
OPEN_DECISIONS_HEADING = "## Open decisions"
CURRENT_STATE_HEADING = "## Current state"

REQUIREMENTS_KEY = "Requirements:"
SUCCESS_CRITERIA_KEY = "Success criteria:"
DONE_KEY = "Done:"
REPLACES_KEY = "Replaces:"
VERSION_KEY = "wcc version:"
QUIET_KEY = "Quiet limit:"
PLAN_LIMIT_KEY = "Plan limit:"
FOLDER_LIMIT_KEY = "Folder limit:"
STRUCTURE_KEY = "Structure:"
CHECKOUT_SETUP_HEADING = "## Checkout setup"
CHECKOUT_CLEANUP_HEADING = "## Checkout cleanup"

# "Current state" in STATUS.md holds its five fields and little else.
STATE_LINES_MAX = 10
DOC_CATEGORY = "DOC"

PROJECT_DIR = ".project"
HANDOVER_FILE = "HANDOVER.md"
FEEDBACK_FILE = "FEEDBACK.md"

# The folder above several projects
WORKSPACE_FILE = "WORKSPACE.md"
WORKSPACE_MARK = "wcc workspace"
IN_FLIGHT_HEADING = "## In flight"

# Plan worktrees live inside the project; `git config wcc.worktrees <path>`
# names another place. Until 0.40 they lay next to the project.
WORKTREES_DIR = ".claude/worktrees"
WORKTREES_CONFIG = "wcc.worktrees"
PROVEN_CONFIG = "wcc.worktreesProven"  # per checkout: the proof holds for one machine
OLD_WORKTREES_SUFFIX = "-worktrees"
PLAN_BRANCH_PREFIX = "wcc/plan-"
PHASE_BRANCH_PREFIX = "wcc/phase-"
ENV_FILES = (".env", ".env.local")
LOGS_DIR = "logs"
