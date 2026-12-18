import pytest

from checker.markdown import Heading, Link, MarkdownDoc, MarkdownParseError


def test_text_without_frontmatter_has_empty_frontmatter_and_full_body():
    doc = MarkdownDoc.parse("# Title\nbody\n")

    assert doc.frontmatter == {}
    assert doc.body == "# Title\nbody\n"


def test_frontmatter_exposes_name_and_description():
    doc = MarkdownDoc.parse("---\nname: build\ndescription: Builds things\n---\nbody\n")

    assert doc.frontmatter == {"name": "build", "description": "Builds things"}
    assert doc.body == "body\n"


@pytest.mark.parametrize("quote", ['"', "'"])
def test_quoted_frontmatter_values_lose_their_quotes(quote):
    doc = MarkdownDoc.parse(f"---\ndescription: {quote}a: b{quote}\n---\n")

    assert doc.frontmatter == {"description": "a: b"}


def test_unterminated_frontmatter_raises_parse_error():
    with pytest.raises(MarkdownParseError):
        MarkdownDoc.parse("---\nname: build\nbody\n")


def test_headings_carry_level_and_line_number_in_the_whole_text():
    doc = MarkdownDoc.parse("---\nname: x\n---\n# One\ntext\n## Two\n")

    assert doc.headings == (Heading(1, "One", 4), Heading(2, "Two", 6))


def test_relative_links_carry_line_number():
    doc = MarkdownDoc.parse("intro\nsee [a](a.md) and [b](sub/b.md#top)\n")

    assert doc.links == (Link("a.md", 2), Link("sub/b.md#top", 2))


@pytest.mark.parametrize(
    "target", ["https://example.com", "http://example.com", "mailto:a@b.c", "#section"]
)
def test_external_mailto_and_anchor_only_links_are_ignored(target):
    doc = MarkdownDoc.parse(f"[x]({target})\n")

    assert doc.links == ()


def test_headings_and_links_inside_fenced_code_are_ignored():
    text = "```\n# not a heading\n[x](a.md)\n```\n~~~\n# also not\n~~~\n# Real\n"

    doc = MarkdownDoc.parse(text)

    assert doc.headings == (Heading(1, "Real", 8),)
    assert doc.links == ()


def test_line_count_counts_every_line_of_the_text():
    assert MarkdownDoc.parse("a\nb\nc\n").line_count == 3
