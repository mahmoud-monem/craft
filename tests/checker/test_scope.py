from pathlib import Path

from checker.checks.scope import plugin_files
from checker.repo import Repo
from tests.checker.tree import write_tree


def test_plugin_files_skip_docs_and_tests_but_keep_other_folders(tmp_path):
    write_tree(
        tmp_path,
        {
            "README.md": "",
            "skills/a/docs/x.md": "",
            "docs/dev/x.md": "",
            "tests/x.md": "",
            "rules/y.json": "",
        },
    )

    assert plugin_files(Repo(tmp_path), "**/*.md", "**/*.json") == [
        Path("README.md"),
        Path("rules/y.json"),
        Path("skills/a/docs/x.md"),
    ]
