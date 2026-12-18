from checker import config
from checker.repo import Repo
from checker.runner import Runner
from tests.checker.tree import write_tree

PLUGIN_WITH_ONE_PROBLEM_OF_EACH_KIND = {
    "rules/AGENTS.md": "line\n" * 41,
    "skills/build/SKILL.md": "---\nname: wrong\ndescription: Builds\n---\n[gone](gone.md)\n",
    "skills/scout/SKILL.md": "---\nname: scout\ndescription: Scouts\n---\ncd /Users/mo\n",
}


def test_every_structural_rule_reports_on_a_plugin_that_breaks_each_one(tmp_path):
    write_tree(tmp_path, PLUGIN_WITH_ONE_PROBLEM_OF_EACH_KIND)

    violations = Runner(config.build_checks()).run(Repo(tmp_path))

    assert {violation.rule for violation in violations} >= {
        "required-files",
        "line-budget",
        "skill-frontmatter",
        "links",
        "portable-paths",
    }
