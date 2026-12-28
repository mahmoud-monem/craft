from datetime import date

import pytest

from checker.changelog import Changelog, Entry
from checker.version import Version

DAY = date(2027, 1, 2)
BY_HAND = "Version set by hand."
TWO_ENTRIES = "# Changelog\n\n## 0.8.0 - 2026-12-29\n\n- New.\n\n## 0.7.1 - 2026-12-28\n\n- Old.\n"


def test_newest_entry_is_the_first_one():
    assert Changelog.parse(TWO_ENTRIES).newest == Entry(Version(0, 8, 0), 3, by_hand_line=None)


def test_changelog_without_an_entry_has_no_newest_one():
    assert Changelog.parse("# Changelog\n\n## Unreleased\n").newest is None


def test_changelog_has_the_version_of_each_entry():
    assert Changelog.parse(TWO_ENTRIES).has(Version(0, 7, 1))


def test_changelog_does_not_have_a_version_without_an_entry():
    assert not Changelog.parse(TWO_ENTRIES).has(Version(0, 7, 2))


@pytest.mark.parametrize(
    "body",
    [f"{BY_HAND}\n\n- New.\n", f"- New.\n\n### More\n\n{BY_HAND}\n"],
    ids=["first", "under a smaller heading"],
)
def test_entry_with_the_line_is_set_by_hand(body):
    newest = Changelog.parse(f"## 0.8.0 - 2026-12-29\n\n{body}").newest

    assert newest is not None
    assert newest.set_by_hand


@pytest.mark.parametrize(
    "body",
    [
        f"- New.\n\n## 0.7.1 - 2026-12-28\n\n{BY_HAND}\n",
        f"- New.\n\n## Notes\n\n{BY_HAND}\n",
        f"- The line `{BY_HAND}` is new.\n",
        f"```\n{BY_HAND}\n```\n",
    ],
    ids=["older entry", "other section", "inside a sentence", "code block"],
)
def test_entry_without_the_line_of_its_own_is_not_set_by_hand(body):
    newest = Changelog.parse(f"## 0.8.0 - 2026-12-29\n\n{body}").newest

    assert newest is not None
    assert not newest.set_by_hand


def test_new_entry_goes_above_the_newest_one():
    changelog = Changelog.parse("# Changelog\n\nNote.\n\n## 0.7.0 - 2026-12-28\n\n- Old.\n")

    assert changelog.with_entry(Version(0, 7, 1), DAY, set_by_hand=False) == (
        "# Changelog\n\nNote.\n\n## 0.7.1 - 2027-01-02\n\n## 0.7.0 - 2026-12-28\n\n- Old.\n"
    )


def test_new_entry_set_by_hand_holds_the_line():
    changelog = Changelog.parse("# Changelog\n\n## 0.7.0 - 2026-12-28\n\n- Old.\n")

    assert changelog.with_entry(Version(0, 8, 0), DAY, set_by_hand=True) == (
        "# Changelog\n\n## 0.8.0 - 2027-01-02\n\nVersion set by hand.\n\n"
        "## 0.7.0 - 2026-12-28\n\n- Old.\n"
    )


def test_first_entry_goes_to_the_end():
    changelog = Changelog.parse("# Changelog\n\nNote.\n")

    assert changelog.with_entry(Version(0, 7, 1), DAY, set_by_hand=False) == (
        "# Changelog\n\nNote.\n\n## 0.7.1 - 2027-01-02\n"
    )


def test_new_entry_goes_below_an_example_in_a_code_block():
    example = "```\n## 0.9.0 - 2026-12-31\n```\n\n"
    changelog = Changelog.parse(f"{example}## 0.7.0 - 2026-12-28\n")

    assert changelog.with_entry(Version(0, 7, 1), DAY, set_by_hand=False) == (
        f"{example}## 0.7.1 - 2027-01-02\n\n## 0.7.0 - 2026-12-28\n"
    )


def test_renumbered_entry_keeps_its_text_and_the_entries_below():
    changelog = Changelog.parse(
        "# Changelog\n\n## 0.7.1 - 2026-12-29\n\n- New.\n\n## 0.7.0 - 2026-12-28\n"
    )

    assert changelog.with_newest_renumbered(Version(0, 8, 0), DAY, set_by_hand=True) == (
        "# Changelog\n\n## 0.8.0 - 2027-01-02\n\nVersion set by hand.\n\n- New.\n\n"
        "## 0.7.0 - 2026-12-28\n"
    )


def test_renumbered_entry_that_is_not_set_by_hand_loses_the_line():
    changelog = Changelog.parse(f"## 0.8.0 - 2026-12-29\n\n{BY_HAND}\n\n- New.\n")

    assert changelog.with_newest_renumbered(Version(0, 7, 1), DAY, set_by_hand=False) == (
        "## 0.7.1 - 2027-01-02\n\n- New.\n"
    )


def test_renumbered_entry_set_by_hand_holds_the_line_once():
    changelog = Changelog.parse(f"## 0.8.0 - 2026-12-29\n\n{BY_HAND}\n\n- New.\n")

    assert changelog.with_newest_renumbered(Version(1, 0, 0), DAY, set_by_hand=True) == (
        "## 1.0.0 - 2027-01-02\n\nVersion set by hand.\n\n- New.\n"
    )


def test_renumbered_entry_keeps_the_line_in_a_code_block():
    example = f"```\n{BY_HAND}\n```\n"
    changelog = Changelog.parse(f"## 0.8.0 - 2026-12-29\n\n{example}\n{BY_HAND}\n\n- New.\n")

    renumbered = changelog.with_newest_renumbered(Version(0, 7, 1), DAY, set_by_hand=False)

    assert renumbered.startswith(f"## 0.7.1 - 2027-01-02\n\n{example}")
    assert renumbered.count(BY_HAND) == 1
