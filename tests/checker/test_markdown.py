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
    with pytest.raises(MarkdownParseError, match="frontmatter block is not terminated"):
        MarkdownDoc.parse("---\nname: build\nbody\n")


def test_headings_carry_level_and_line_number_in_the_whole_text():
    doc = MarkdownDoc.parse("---\nname: x\n---\n# One\ntext\n## Two\n")

    assert doc.headings == (Heading(1, "One", 4), Heading(2, "Two", 6))


def test_relative_links_carry_line_number():
    doc = MarkdownDoc.parse("intro\nsee [a](a.md) and [b](sub/b.md#top)\n")

    assert doc.relative_links == (Link("a.md", 2), Link("sub/b.md#top", 2))


@pytest.mark.parametrize(
    "target", ["https://example.com", "http://example.com", "mailto:a@b.c", "#section"]
)
def test_external_mailto_and_anchor_only_links_are_ignored(target):
    doc = MarkdownDoc.parse(f"[x]({target})\n")

    assert doc.relative_links == ()


FENCED_BLOCKS = [
    pytest.param("```\nCONTENT\n```\n", id="backtick"),
    pytest.param("~~~\nCONTENT\n~~~\n", id="tilde"),
    pytest.param("````\n```\nCONTENT\n```\n````\n", id="longer-fence-containing-shorter"),
    pytest.param("~~~\n```\nCONTENT\n```\n~~~\n", id="backtick-fence-inside-tilde"),
    pytest.param("   ```\nCONTENT\n   ```\n", id="indented-three-spaces"),
]


@pytest.mark.parametrize("block", FENCED_BLOCKS)
def test_headings_inside_fenced_code_are_ignored(block):
    doc = MarkdownDoc.parse(block.replace("CONTENT", "# not a heading") + "# Real\n")

    assert [heading.text for heading in doc.headings] == ["Real"]


@pytest.mark.parametrize("block", FENCED_BLOCKS)
def test_links_inside_fenced_code_are_ignored(block):
    doc = MarkdownDoc.parse(block.replace("CONTENT", "[x](a.md)"))

    assert doc.relative_links == ()


def test_fence_line_indented_four_spaces_does_not_close_a_top_level_block():
    doc = MarkdownDoc.parse("```python\n    ```\n# inside\n```\n# Outside\n")

    assert [heading.text for heading in doc.headings] == ["Outside"]


def test_quoted_fence_line_does_not_close_a_top_level_block():
    doc = MarkdownDoc.parse("```\n> ```\n# inside\n```\n# Outside\n")

    assert [heading.text for heading in doc.headings] == ["Outside"]


def test_fence_inside_a_list_item_is_not_recognised():
    doc = MarkdownDoc.parse("- item\n\n    ```\n    [x](a.md)\n    ```\nafter\n")

    assert doc.lines_outside_code == (
        (1, "- item"),
        (2, ""),
        (3, "    ```"),
        (4, "    [x](a.md)"),
        (5, "    ```"),
        (6, "after"),
    )


def test_fence_with_info_string_does_not_close_a_block():
    doc = MarkdownDoc.parse("```\n```python\n# inside\n```\n# Outside\n")

    assert [heading.text for heading in doc.headings] == ["Outside"]


def test_shorter_fence_does_not_close_a_longer_block():
    doc = MarkdownDoc.parse("````\n```\n# inside\n````\n# Outside\n")

    assert [heading.text for heading in doc.headings] == ["Outside"]


def test_inline_triple_backtick_span_does_not_open_a_block():
    doc = MarkdownDoc.parse("```inline``` text\n# Real\n")

    assert [heading.text for heading in doc.headings] == ["Real"]


@pytest.mark.parametrize(
    ("markdown", "target"),
    [
        ('[a](a.md "title")', "a.md"),
        ("[a](a.md 'title')", "a.md"),
        ("[c](<a b.md>)", "a b.md"),
        ("[b](a(1).md)", "a(1).md"),
        ("![alt](img/x.png)", "img/x.png"),
    ],
)
def test_link_syntax_variants_yield_their_target(markdown, target):
    assert MarkdownDoc.parse(markdown + "\n").relative_links == (Link(target, 1),)


@pytest.mark.parametrize(
    "line",
    ["text `[a](b.md)` here", "``[a](b.md) ` x``", "`one` `[a](b.md)`"],
    ids=["single-backticks", "double-backticks-around-a-single-one", "second-span"],
)
def test_links_inside_an_inline_code_span_are_ignored(line):
    assert MarkdownDoc.parse(line + "\n").relative_links == ()


@pytest.mark.parametrize(
    "line",
    ["`code` [a](b.md)", "[`name`](b.md)", "a ` b [a](b.md)", "``[a](b.md)`"],
    ids=["after-a-span", "span-as-link-text", "lone-backtick", "unmatched-run-lengths"],
)
def test_links_outside_an_inline_code_span_are_kept(line):
    assert MarkdownDoc.parse(line + "\n").relative_links == (Link("b.md", 1),)


def test_removed_code_span_does_not_join_its_neighbours_into_a_link():
    assert MarkdownDoc.parse("[a]`x`(b.md)\n").relative_links == ()


def test_backslash_escaped_backticks_do_not_hide_a_link():
    assert MarkdownDoc.parse("\\`[a](b.md)\\`\n").relative_links == (Link("b.md", 1),)


def test_crlf_line_endings_do_not_change_line_numbers():
    doc = MarkdownDoc.parse("---\r\nname: x\r\n---\r\n# One\r\n[a](a.md)\r\n")

    assert doc.headings == (Heading(1, "One", 4),)
    assert doc.relative_links == (Link("a.md", 5),)
    assert doc.frontmatter == {"name": "x"}


@pytest.mark.parametrize("separator", ["\x0c", "\x0b", "\x85", "\u2028"])
def test_unicode_line_separators_do_not_shift_line_numbers(separator):
    doc = MarkdownDoc.parse(f"a{separator}b\n# Title\n")

    assert doc.headings == (Heading(1, "Title", 2),)
    assert doc.line_count == 2


def test_indented_continuation_line_joins_the_preceding_value_with_a_newline():
    doc = MarkdownDoc.parse("---\ndescription: one two\n  three four\nname: x\n---\n")

    assert doc.frontmatter == {"description": "one two\nthree four", "name": "x"}


def test_list_items_join_the_preceding_key_and_do_not_become_keys():
    doc = MarkdownDoc.parse("---\nname: x\ntags:\n  - a: b\n- c: d\n---\n")

    assert doc.frontmatter == {"name": "x", "tags": "\n- a: b\n- c: d"}


def test_list_item_before_any_key_is_ignored():
    assert MarkdownDoc.parse("---\n- c: d\nname: x\n---\n").frontmatter == {"name": "x"}


def test_line_count_counts_every_line_of_the_text():
    assert MarkdownDoc.parse("a\nb\nc\n").line_count == 3


@pytest.mark.parametrize(
    ("text", "body_start_line"),
    [
        ("# Title\nbody\n", 1),
        ("---\nname: x\ndescription: y\n---\n# Title\n", 5),
        ("---\nname: x\n---\n", 4),
    ],
    ids=["no-frontmatter", "after-frontmatter", "empty-body"],
)
def test_body_start_line_is_the_file_line_after_the_frontmatter(text, body_start_line):
    assert MarkdownDoc.parse(text).body_start_line == body_start_line


def test_lines_outside_code_skip_frontmatter_and_fenced_code_and_keep_file_line_numbers():
    doc = MarkdownDoc.parse("---\nname: a\n---\none\n```\ncode\n```\ntwo\n")

    assert doc.lines_outside_code == ((4, "one"), (8, "two"))


@pytest.mark.parametrize(
    ("line", "text"),
    [
        ("## Rules ##", "Rules"),
        ("## Rules   ####  ", "Rules"),
        ("## C#", "C#"),
        ("## C# ##", "C#"),
        ("## Rules #x", "Rules #x"),
    ],
)
def test_heading_text_loses_its_closing_hash_sequence(line, text):
    assert MarkdownDoc.parse(line + "\n").headings == (Heading(2, text, 1),)
