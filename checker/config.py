from pathlib import Path

from checker.checks.line_budget import Budget, LineBudgetCheck
from checker.checks.links import LinkCheck
from checker.checks.portable_paths import PortablePathCheck
from checker.checks.required_files import RequiredFilesCheck
from checker.checks.skill_frontmatter import SkillFrontmatterCheck
from checker.model import Check

REQUIRED_FILES = [Path("README.md")]

BUDGETS = [
    Budget("rules/AGENTS.md", 40),
    Budget("skills/build/SKILL.md", 120),
    Budget("skills/build/phases/*.md", 120),
    Budget("skills/build/briefs/*.md", 60),
    Budget("skills/build/references/core.md", 80),
    Budget("skills/build/references/**/*.md", 300),
    Budget("skills/debug/SKILL.md", 120),
    Budget("skills/debug/references/**/*.md", 300),
    Budget("skills/scout/SKILL.md", 80),
    Budget("skills/scout/brief.md", 60),
]

MAX_DESCRIPTION_WORDS = 50


def build_checks() -> list[Check]:
    return [
        RequiredFilesCheck(REQUIRED_FILES),
        LineBudgetCheck(BUDGETS),
        SkillFrontmatterCheck(MAX_DESCRIPTION_WORDS),
        LinkCheck(),
        PortablePathCheck(),
    ]
