from pathlib import Path

from checker.checks.always_on_parity import AlwaysOnParityCheck
from checker.checks.line_budget import Budget, LineBudgetCheck
from checker.checks.links import LinkCheck
from checker.checks.manifest_paths import ManifestPathsCheck
from checker.checks.portable_paths import PortablePathCheck
from checker.checks.reference_shape import ReferenceShapeCheck
from checker.checks.required_files import RequiredFilesCheck
from checker.checks.required_frontmatter import RequiredFrontmatterCheck
from checker.checks.rule_ids import RuleIdCheck
from checker.checks.skill_frontmatter import SkillFrontmatterCheck
from checker.runner import Check

RULES_PATH = Path("rules/AGENTS.md")
OUTPUT_STYLE_PATH = Path("claude/output-styles/craft.md")
CLAUDE_MANIFEST_PATH = Path(".claude-plugin/plugin.json")
CLAUDE_MANIFEST_PATH_KEYS = ("agents", "outputStyles")

REQUIRED_FILES = [
    Path("README.md"),
    CLAUDE_MANIFEST_PATH,
    Path(".claude-plugin/marketplace.json"),
    Path(".antigravity-plugin/plugin.json"),
    RULES_PATH,
    OUTPUT_STYLE_PATH,
    Path("skills/build/SKILL.md"),
    Path("skills/build/phases/1-discovery.md"),
    Path("skills/build/phases/2-design.md"),
    Path("skills/build/phases/3-spec.md"),
    Path("skills/build/phases/4-plan.md"),
    Path("skills/build/phases/5-execute.md"),
    Path("skills/build/phases/6-finish.md"),
    Path("skills/build/phases/small.md"),
    Path("skills/build/briefs/builder.md"),
    Path("skills/build/briefs/reviewer.md"),
    Path("skills/debug/SKILL.md"),
    Path("skills/debug/references/techniques.md"),
    Path("skills/build/references/core.md"),
    Path("skills/build/references/clean-code.md"),
    Path("skills/build/references/solid-oop.md"),
    Path("skills/build/references/clean-architecture.md"),
    Path("skills/build/references/design-patterns.md"),
    Path("skills/build/references/pragmatic-engineering.md"),
    Path("skills/build/references/testing.md"),
    Path("skills/build/references/rest-api.md"),
    Path("skills/build/references/backend.md"),
    Path("skills/build/references/git-github.md"),
    Path("skills/build/references/stacks/typescript.md"),
    Path("skills/build/references/stacks/nestjs.md"),
    Path("skills/build/references/stacks/react.md"),
    Path("skills/build/references/stacks/nextjs.md"),
    Path("skills/build/references/stacks/angular.md"),
    Path("skills/build/references/stacks/js-testing.md"),
    Path("skills/build/references/stacks/python.md"),
    Path("skills/build/references/stacks/fastapi.md"),
    Path("skills/build/references/agents/agent-principles.md"),
    Path("skills/build/references/agents/google-adk.md"),
    Path("skills/build/references/agents/vercel-ai-sdk.md"),
    Path("skills/scout/SKILL.md"),
    Path("skills/scout/brief.md"),
    Path("claude/agents/scout.md"),
    Path("claude/agents/builder.md"),
    Path("claude/agents/reviewer.md"),
]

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

ANY_VALUE = None
AGENT_FRONTMATTER = {
    "name": ANY_VALUE,
    "description": ANY_VALUE,
    "model": ANY_VALUE,
    "tools": ANY_VALUE,
}
REQUIRED_FRONTMATTER: dict[Path, dict[str, str | None]] = {
    OUTPUT_STYLE_PATH: {
        "name": ANY_VALUE,
        "description": ANY_VALUE,
        "keep-coding-instructions": "true",
        "force-for-plugin": "true",
    },
    Path("claude/agents/scout.md"): {
        **AGENT_FRONTMATTER,
        "omitClaudeMd": "true",
        "maxTurns": ANY_VALUE,
    },
    Path("claude/agents/builder.md"): AGENT_FRONTMATTER,
    Path("claude/agents/reviewer.md"): AGENT_FRONTMATTER,
}

REFERENCES_FOLDER = Path("skills/build/references")

ID_PREFIXES = {
    REFERENCES_FOLDER / relative: prefix
    for relative, prefix in {
        "core.md": "LLM",
        "clean-code.md": "CC",
        "solid-oop.md": "OOP",
        "clean-architecture.md": "ARCH",
        "design-patterns.md": "PAT",
        "pragmatic-engineering.md": "PRAG",
        "testing.md": "TEST",
        "rest-api.md": "REST",
        "backend.md": "BE",
        "git-github.md": "GIT",
        "stacks/typescript.md": "TS",
        "stacks/nestjs.md": "NEST",
        "stacks/react.md": "REACT",
        "stacks/nextjs.md": "NEXT",
        "stacks/angular.md": "NG",
        "stacks/js-testing.md": "JST",
        "stacks/python.md": "PY",
        "stacks/fastapi.md": "FAPI",
        "agents/agent-principles.md": "AGENT",
        "agents/google-adk.md": "ADK",
        "agents/vercel-ai-sdk.md": "AISDK",
    }.items()
}

REFERENCES_GLOB = f"{REFERENCES_FOLDER}/**/*.md"
REFERENCE_SECTIONS = ("Rules", "Examples", "When not to apply", "Sources")
CORE_REFERENCE = REFERENCES_FOLDER / "core.md"


def build_checks() -> list[Check]:
    return [
        RequiredFilesCheck(REQUIRED_FILES),
        LineBudgetCheck(BUDGETS),
        SkillFrontmatterCheck(MAX_DESCRIPTION_WORDS),
        LinkCheck(),
        PortablePathCheck(),
        ReferenceShapeCheck(REFERENCES_GLOB, REFERENCE_SECTIONS, CORE_REFERENCE),
        RuleIdCheck(ID_PREFIXES, REFERENCES_GLOB),
        AlwaysOnParityCheck(RULES_PATH, OUTPUT_STYLE_PATH),
        ManifestPathsCheck(CLAUDE_MANIFEST_PATH, CLAUDE_MANIFEST_PATH_KEYS),
        RequiredFrontmatterCheck(REQUIRED_FRONTMATTER),
    ]
