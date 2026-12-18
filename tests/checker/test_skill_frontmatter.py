from pathlib import Path

import pytest

from checker.checks.skill_frontmatter import SkillFrontmatterCheck
from checker.model import Violation
from checker.repo import Repo
from tests.checker.tree import write_tree

SKILL = Path("skills/build/SKILL.md")


def skill_text(name: str | None = "build", description: str | None = "Builds things") -> str:
    fields = [f"name: {name}" if name is not None else None]
    fields.append(f"description: {description}" if description is not None else None)
    return "---\n" + "".join(f"{field}\n" for field in fields if field) + "---\n# Build\n"


def messages_for(root: Path, text: str, max_words: int = 50) -> list[str]:
    write_tree(root, {str(SKILL): text})
    return [violation.message for violation in SkillFrontmatterCheck(max_words).run(Repo(root))]


def test_valid_skill_passes(tmp_path):
    assert messages_for(tmp_path, skill_text()) == []


def test_skill_without_frontmatter_is_reported(tmp_path):
    assert messages_for(tmp_path, "# Build\n") == ["frontmatter is missing"]


def test_skill_without_name_is_reported(tmp_path):
    assert messages_for(tmp_path, skill_text(name=None)) == ["frontmatter has no name"]


def test_skill_without_description_is_reported(tmp_path):
    assert messages_for(tmp_path, skill_text(description=None)) == [
        "frontmatter has no description"
    ]


def test_name_differing_from_folder_is_reported(tmp_path):
    assert messages_for(tmp_path, skill_text(name="other")) == [
        "name 'other' differs from folder 'build'"
    ]


def test_description_of_exactly_the_limit_passes(tmp_path):
    assert messages_for(tmp_path, skill_text(description="one two three"), max_words=3) == []


def test_description_one_word_over_the_limit_is_reported(tmp_path):
    assert messages_for(tmp_path, skill_text(description="one two three four"), max_words=3) == [
        "description has 4 words, limit is 3"
    ]


@pytest.mark.parametrize("value", [">-", ">", "|", "|-", ""])
def test_multi_line_or_empty_description_is_reported(tmp_path, value):
    assert messages_for(tmp_path, skill_text(description=value)) == [
        "description must be a single line"
    ]


def test_plain_multi_line_description_is_reported(tmp_path):
    text = "---\nname: build\ndescription: one two\n  three four five\n---\n"

    assert messages_for(tmp_path, text) == ["description must be a single line"]


def test_violation_carries_the_skill_path_and_rule_name(tmp_path):
    write_tree(tmp_path, {str(SKILL): skill_text(name="other")})

    violations = SkillFrontmatterCheck(50).run(Repo(tmp_path))

    assert [(v.path, v.rule) for v in violations] == [(SKILL, "skill-frontmatter")]


def test_every_skill_folder_is_checked(tmp_path):
    write_tree(
        tmp_path,
        {
            "skills/a/SKILL.md": skill_text(name="a"),
            "skills/b/SKILL.md": skill_text(name="wrong"),
            "skills/b/other.md": "no frontmatter\n",
        },
    )

    violations = SkillFrontmatterCheck(50).run(Repo(tmp_path))

    assert [violation.path for violation in violations] == [Path("skills/b/SKILL.md")]


def test_unterminated_frontmatter_is_a_violation(tmp_path):
    assert messages_for(tmp_path, "---\nname: build\n") == ["frontmatter block is not terminated"]
