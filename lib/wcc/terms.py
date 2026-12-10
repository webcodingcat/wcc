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
DOC_CATEGORY = "DOC"

PROJECT_DIR = ".project"
HANDOVER_FILE = "HANDOVER.md"
FEEDBACK_FILE = "FEEDBACK.md"
