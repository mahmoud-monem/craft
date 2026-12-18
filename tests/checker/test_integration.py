from pathlib import Path

from checker import config
from checker.repo import Repo
from checker.runner import Runner
from tests.checker.tree import write_tree

PLUGIN_WITHOUT_README_AND_WITH_ONE_PROBLEM_OF_EACH_KIND = {
    "rules/AGENTS.md": "line\n" * 41,
    "skills/build/SKILL.md": "---\nname: wrong\ndescription: Builds\n---\n[gone](gone.md)\n",
    "skills/scout/SKILL.md": "---\nname: scout\ndescription: Scouts\n---\ncd /Users/mo\n",
}


def test_each_structural_rule_reports_on_the_file_that_breaks_it(tmp_path):
    write_tree(tmp_path, PLUGIN_WITHOUT_README_AND_WITH_ONE_PROBLEM_OF_EACH_KIND)

    violations = Runner(config.build_checks()).run(Repo(tmp_path))

    assert {(violation.path, violation.rule) for violation in violations} >= {
        (Path("README.md"), "required-files"),
        (Path("rules/AGENTS.md"), "line-budget"),
        (Path("skills/build/SKILL.md"), "skill-frontmatter"),
        (Path("skills/build/SKILL.md"), "links"),
        (Path("skills/scout/SKILL.md"), "portable-paths"),
    }
