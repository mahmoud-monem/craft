from pathlib import Path

import pytest

from checker import config
from checker.repo import Repo
from checker.runner import run_checks
from tests.checker.tree import write_tree

PLUGIN_WITHOUT_README_AND_WITH_ONE_PROBLEM_OF_EACH_KIND = {
    "skills/scout/brief.md": "line\n" * 61,
    "skills/build/SKILL.md": "---\nname: wrong\ndescription: Builds\n---\n[gone](gone.md)\n",
    "skills/scout/SKILL.md": "---\nname: scout\ndescription: Scouts\n---\ncd /Users/mo\n",
    "skills/build/references/clean-code.md": "## Rules\n- **CC-1** One.\n- **CC-1** Again.\n",
    ".claude-plugin/plugin.json": '{"agents": ["./claude/agents/gone.md"]}',
    "claude/agents/scout.md": "---\nname: scout\n---\n",
}


def test_each_rule_reports_on_the_file_that_breaks_it(tmp_path):
    write_tree(tmp_path, PLUGIN_WITHOUT_README_AND_WITH_ONE_PROBLEM_OF_EACH_KIND)

    violations = run_checks(config.build_checks(), Repo(tmp_path))

    assert {(violation.path, violation.rule) for violation in violations} >= {
        (Path("README.md"), "required-files"),
        (Path("skills/scout/brief.md"), "line-budget"),
        (Path("skills/build/SKILL.md"), "skill-frontmatter"),
        (Path("skills/build/SKILL.md"), "links"),
        (Path("skills/scout/SKILL.md"), "portable-paths"),
        (Path("skills/build/references/clean-code.md"), "reference-shape"),
        (Path("skills/build/references/clean-code.md"), "rule-ids"),
        (Path(".claude-plugin/plugin.json"), "manifest-paths"),
        (Path(".claude-plugin/plugin.json"), "release"),
        (Path("claude/agents/scout.md"), "required-frontmatter"),
    }


def test_agent_files_must_not_hardcode_model_or_effort(tmp_path):
    base = "---\nname: agent\ndescription: Works\ntools: Read\n"
    write_tree(
        tmp_path,
        {
            "claude/agents/builder.md": f"{base}model: sonnet\n---\n",
            "claude/agents/reviewer.md": f"{base}effort: high\n---\n",
            "claude/agents/scout.md": f"{base}omitClaudeMd: true\nmaxTurns: 40\nmodel: haiku\n---\n",
        },
    )

    violations = run_checks(config.build_checks(), Repo(tmp_path))

    assert [
        (violation.path, violation.message)
        for violation in violations
        if violation.rule == "required-frontmatter"
    ] == [
        (Path("claude/agents/builder.md"), "frontmatter must not set model"),
        (Path("claude/agents/reviewer.md"), "frontmatter must not set effort"),
        (Path("claude/agents/scout.md"), "frontmatter must not set model"),
    ]


@pytest.mark.parametrize(
    "required_file",
    [
        "skills/build/phases/multi-repo.md",
        "skills/build/briefs/plan-reviewer.md",
        "skills/finish-development-branch/SKILL.md",
        "skills/finish-development-branch/briefs/branch-reviewer.md",
    ],
    ids=[
        "multi-repo",
        "plan-reviewer",
        "finish-skill",
        "branch-reviewer",
    ],
)
def test_plugin_without_a_required_skill_file_is_reported(tmp_path, required_file):
    write_tree(tmp_path, {"skills/build/SKILL.md": "# build\n"})

    violations = run_checks(config.build_checks(), Repo(tmp_path))

    assert [
        violation.message
        for violation in violations
        if violation.path == Path(required_file)
    ] == ["required file is missing"]
