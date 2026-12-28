import pytest

from checker.version import Version


@pytest.mark.parametrize(
    ("text", "version"),
    [("1.5.0", Version(1, 5, 0)), ("10.0.12", Version(10, 0, 12)), ("0.0.1", Version(0, 0, 1))],
)
def test_three_numbers_with_dots_are_a_version(text, version):
    assert Version.parse(text) == version


@pytest.mark.parametrize(
    "text",
    ["", "1.5", "1.5.0.1", "v1.5.0", "1.5.0-beta", "01.5.0", "1.5.0\n", " 1.5.0", "1.5.x"],
)
def test_any_other_text_is_no_version(text):
    assert Version.parse(text) is None


def test_versions_compare_by_number_and_not_by_text():
    assert Version(1, 10, 0) > Version(1, 9, 0)


def test_version_is_written_with_dots():
    assert str(Version(1, 5, 0)) == "1.5.0"


@pytest.mark.parametrize(
    ("version", "following"),
    [(Version(0, 7, 0), Version(0, 7, 1)), (Version(0, 7, 9), Version(0, 7, 10))],
    ids=["zero", "nine"],
)
def test_next_patch_raises_only_the_last_number(version, following):
    assert version.next_patch() == following
