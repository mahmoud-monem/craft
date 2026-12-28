import json
import os
import runpy
import shutil
import subprocess
import sys
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from tests.run_report.repositories import commit, init_repository
from tests.run_report.session_files import (
    PLAN,
    assistant,
    dispatched,
    moment,
    turn_ended,
    user,
    write_session,
    wrote_start,
)

PACKAGE = Path(__file__).parents[2] / "skills" / "build" / "scripts" / "run_report"

pytestmark = pytest.mark.usefixtures("own_git_settings")


def run_report(
    *arguments: str, environment: dict[str, str]
) -> subprocess.CompletedProcess[str]:
    """Start the package as a folder, the way the finish phase does."""
    return subprocess.run(
        [sys.executable, str(PACKAGE), *arguments],
        check=False,
        capture_output=True,
        encoding="utf-8",
        env=environment,
    )


@pytest.fixture
def environment(tmp_path) -> dict[str, str]:
    """A home of its own, and a `pmset` that prints the file `sleep.log`."""
    pmset = tmp_path / "bin" / "pmset"
    pmset.parent.mkdir()
    pmset.write_text(f'#!/bin/sh\ncat "{tmp_path / "sleep.log"}"\n', encoding="utf-8")
    pmset.chmod(0o755)
    return {
        **os.environ,
        "PATH": f"{pmset.parent}{os.pathsep}{os.environ['PATH']}",
        "HOME": str(tmp_path / "home"),
        "CLAUDE_CONFIG_DIR": str(tmp_path / "config"),
        "TZ": "UTC",
    }


@pytest.mark.parametrize(
    "arguments",
    [[], ["a.md", "b.md"], ["--all", "a.md"], ["--all"]],
    ids=["no-argument", "two-files", "unknown-option", "only-an-option"],
)
def test_wrong_call_shows_the_usage_and_returns_2(environment, arguments):
    done = run_report(*arguments, environment=environment)

    assert done.returncode == 2
    assert done.stdout == ""
    assert done.stderr == "usage: python3 run_report <plan file> [--no-history]\n"


def test_plan_that_no_dispatch_names_prints_one_line_and_returns_1(environment, tmp_path):
    write_session(tmp_path / "config", "s1", {"a": dispatched(moment(9), moment(10))})

    done = run_report(str(tmp_path / "plan.md"), environment=environment)

    assert done.returncode == 1
    assert done.stdout == ""
    assert done.stderr == "numbers not available: no dispatch names this plan\n"


REPORT = (
    "Run: feature (shop), 2026-12-24 to 2026-12-24, subagents\n"
    "Time: 6.5 h in all; agents 4.5, asleep 0.5, waiting 1.0, other 0.5\n"
    "Cost: $143 at list prices of 2026-12-24; main 40, builds 60, fixes 20, reviews 20,"
    " re-reviews 3, branch 0, other 0\n"
    "Tasks: 2; 1 passed its first review; 1 fix round\n"
    "Size: 304 added lines in all; median 152 added lines; 1 task above 300\n"
)
MILLION = 1_000_000


@pytest.fixture
def plan(tmp_path) -> Path:
    """A run of two tasks over two sessions, in a repository of its own, with one sleep."""
    shop = init_repository(tmp_path / "shop")
    plan_file = shop / "docs" / "dev" / "feature" / "plan.md"
    base = commit(shop, {"docs/dev/feature/plan.md": "# Plan\n"})
    first_task = commit(shop, {"app.py": "line\n" * 301})
    fix = commit(shop, {"fix.py": "line\n" * 5})
    second_task = commit(shop, {"more.py": "line\n" * 3, "data.json": "{}\n"})
    (tmp_path / "sleep.log").write_text(
        "2026-12-24 08:00:00 +0000 Start               \tpmset log\n"
        "2026-12-24 09:15:00 +0000 Sleep               \tEntering Sleep state\n"
        "2026-12-24 09:45:00 +0000 Wake                \tWake from Deep Idle\n",
        encoding="utf-8",
    )

    def agent(start, end, **block):
        return dispatched(start, end, plan=str(plan_file), workdir=shop, **block)

    write_session(
        tmp_path / "config",
        "s1",
        {
            "build": agent(moment(9), moment(10), output=5 * MILLION),
            "review": agent(
                moment(10),
                moment(11),
                role="reviewer",
                diff=f"{base}..{first_task}",
                reply="VERDICT: changes-required",
                output=MILLION,
            ),
            "fix": agent(moment(11), moment(11, 30), findings="x", output=2 * MILLION),
            "re-review": agent(
                moment(13),
                moment(13, 30),
                role="reviewer",
                diff=f"{first_task}..{fix}",
                findings="x",
                reply="VERDICT: approve",
                output=300_000,
            ),
        },
        records=[
            assistant(moment(9, 30), output=4 * MILLION),
            turn_ended(moment(12)),
            user(moment(13), "go on", origin={"kind": "human"}),
        ],
    )
    write_session(
        tmp_path / "config",
        "s2",
        {
            "build-2": agent(moment(15), moment(16), task="2", output=MILLION),
            "review-2": agent(
                moment(16),
                moment(17),
                task="2",
                role="reviewer",
                diff=f"{fix}..{second_task}",
                reply="VERDICT: approve",
                output=MILLION,
            ),
        },
    )
    return plan_file


def test_run_over_two_sessions_prints_exactly_its_numbers(environment, plan):
    done = run_report(str(plan), environment=environment)

    assert done.stdout == REPORT
    assert done.stderr == ""
    assert done.returncode == 0


def test_run_of_one_session_prints_exactly_its_numbers(environment, tmp_path):
    shop = init_repository(tmp_path / "shop")
    plan_file = shop / "docs" / "dev" / "search" / "plan.md"
    base = commit(shop, {"docs/dev/search/plan.md": "# Plan\n"})
    task = commit(shop, {"app.py": "line\n" * 40})
    (tmp_path / "sleep.log").write_text(
        "2026-12-24 08:00:00 +0000 Start               \tpmset log\n", encoding="utf-8"
    )
    block = {"plan": str(plan_file), "workdir": shop, "output": MILLION}
    write_session(
        tmp_path / "config",
        "s1",
        {
            "build": dispatched(moment(9), moment(10), **block),
            "review": dispatched(
                moment(10),
                moment(11),
                role="reviewer",
                diff=f"{base}..{task}",
                reply="VERDICT: approve",
                **block,
            ),
        },
        records=[assistant(moment(9, 30), output=MILLION)],
    )

    done = run_report(str(plan_file), environment=environment)

    assert done.stdout == (
        "Run: search (shop), 2026-12-24 to 2026-12-24, subagents\n"
        "Time: 2.0 h in all; agents 2.0, asleep 0.0, waiting 0.0, other 0.0\n"
        "Cost: $30 at list prices of 2026-12-24; main 10, builds 10, fixes 0, reviews 10,"
        " re-reviews 0, branch 0, other 0\n"
        "Tasks: 1; 1 passed its first review; 0 fix rounds\n"
        "Size: 40 added lines in all; median 40 added lines; 0 tasks above 300\n"
    )
    assert done.stderr == ""
    assert done.returncode == 0


def history(config_folder: Path) -> list[dict]:
    path = config_folder / "craft" / "runs.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_measured_run_is_added_to_the_history(environment, plan, tmp_path):
    run_report(str(plan), environment=environment)

    assert [(entry["repository"], entry["plan"]) for entry in history(tmp_path / "config")] == [
        ("shop", "feature")
    ]


def test_history_of_a_subagent_run_holds_its_mode_and_its_added_lines(
    environment, plan, tmp_path
):
    run_report(str(plan), environment=environment)

    (entry,) = history(tmp_path / "config")
    assert (entry["mode"], entry["sizes"]["total"]) == ("subagents", 304)


def test_no_history_prints_the_report_and_writes_nothing(environment, plan, tmp_path):
    done = run_report(str(plan), "--no-history", environment=environment)

    assert done.stdout == REPORT
    assert done.returncode == 0
    assert not (tmp_path / "config" / "craft").exists()


def not_written(config_folder: Path) -> str:
    return f"history not written to {config_folder / 'craft' / 'runs.jsonl'}: File exists\n"


def test_history_that_cannot_be_written_adds_one_line_to_the_report(environment, plan, tmp_path):
    (tmp_path / "config" / "craft").write_text("a file where the folder should be\n")

    done = run_report(str(plan), environment=environment)

    assert done.stdout == REPORT
    assert done.stderr == not_written(tmp_path / "config")
    assert done.returncode == 0


def test_reason_comes_after_the_report_when_both_go_to_one_stream(environment, plan, tmp_path):
    (tmp_path / "config" / "craft").write_text("a file where the folder should be\n")

    done = subprocess.run(
        [sys.executable, str(PACKAGE), str(plan)],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        env=environment,
    )

    assert done.stdout == REPORT + not_written(tmp_path / "config")


def test_without_a_config_folder_setting_the_one_in_the_home_is_used(environment, tmp_path):
    del environment["CLAUDE_CONFIG_DIR"]
    write_session(tmp_path / "home" / ".claude", "s1", {"a": dispatched(moment(9), moment(10))})

    done = run_report(PLAN, environment=environment)

    assert done.returncode == 0
    assert history(tmp_path / "home" / ".claude")[0]["plan"] == "feature"


def test_time_asleep_is_unknown_without_a_sleep_log(environment, plan, tmp_path):
    (tmp_path / "sleep.log").unlink()

    done = run_report(str(plan), environment=environment)

    assert done.stdout.splitlines()[1] == (
        "Time: 6.5 h in all; agents 5.0, asleep unknown, waiting 1.0, other 0.5;"
        " times may include sleep"
    )
    assert done.returncode == 0


def test_plan_in_a_file_of_another_name_is_named_after_the_file(environment, tmp_path):
    plan_file = tmp_path / "notes" / "search.md"
    plan_file.parent.mkdir()
    write_session(
        tmp_path / "config", "s1", {"a": dispatched(moment(9), moment(10), plan=str(plan_file))}
    )

    done = run_report(str(plan_file), environment=environment)

    assert done.stdout.splitlines()[0] == "Run: search (notes), 2026-12-24 to 2026-12-24, subagents"


def test_days_of_the_run_are_those_of_the_local_time(environment, plan):
    environment["TZ"] = "XXX-14"

    done = run_report(str(plan), environment=environment)

    assert done.stdout.splitlines()[0] == "Run: feature (shop), 2026-12-24 to 2026-12-25, subagents"


def test_start_writes_no_bytecode_of_the_modules_into_the_plugin(environment, tmp_path):
    installed = tmp_path / "plugin" / "run_report"
    shutil.copytree(PACKAGE, installed, ignore=shutil.ignore_patterns("__pycache__"))
    for setting in ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX"):
        environment.pop(setting, None)

    subprocess.run(
        [sys.executable, str(installed)], check=False, capture_output=True, env=environment
    )

    # Python caches `__main__.py` itself before the first line of it can say otherwise.
    written = [path.name.split(".")[0] for path in installed.rglob("*.pyc")]
    assert [module for module in written if module != "__main__"] == []


def test_old_python_is_told_what_it_needs(monkeypatch, capsys):
    monkeypatch.setattr(sys, "version_info", (3, 10, 14))
    # An old Python cannot import the package, so here any import of it fails.
    monkeypatch.setitem(sys.modules, "run_report.cli", None)

    with pytest.raises(SystemExit) as stopped:
        runpy.run_path(str(PACKAGE / "__main__.py"), run_name="__main__")

    assert stopped.value.code == 1
    assert capsys.readouterr().err == "numbers not available: Python 3.11 or later is needed\n"


def test_mode_line_that_cannot_be_read_prints_its_reason_and_returns_1(environment, plan):
    plan.write_text("Mode: native since yesterday\n", encoding="utf-8")

    done = run_report(str(plan), environment=environment)

    assert done.returncode == 1
    assert done.stdout == ""
    assert done.stderr == (
        "numbers not available: the time in the plan line is not in the form"
        " YYYY-MM-DDTHH:MM:SSZ: Mode: native since yesterday\n"
    )


NATIVE_PLAN = "docs/dev/feature/plan.md"


def native_plan_text(tasks: int, ticked: int) -> str:
    headings = (
        f"### Task {task} — Step  `[{'x' if task <= ticked else ' '}]`\n"
        for task in range(1, tasks + 1)
    )
    return "Mode: native since 2026-12-24T09:00:00Z\n" + "".join(headings)


@pytest.fixture
def native_shop(tmp_path, monkeypatch) -> Callable[..., tuple[Path, list[str]]]:
    """Build and tick one task of each size, from 09:20 on, every twenty minutes. Give the
    plan, and the commit before the first task and after each one."""

    def build(*task_sizes: int) -> tuple[Path, list[str]]:
        shop = init_repository(tmp_path / "shop")
        tasks = len(task_sizes)
        commits = [commit(shop, {NATIVE_PLAN: native_plan_text(tasks, ticked=0)})]
        for task, size in enumerate(task_sizes, start=1):
            ticked_at = moment(9) + timedelta(minutes=20 * task)
            monkeypatch.setenv("GIT_AUTHOR_DATE", ticked_at.isoformat())
            files = {
                f"task_{task}.py": "line\n" * size,
                NATIVE_PLAN: native_plan_text(tasks, ticked=task),
            }
            commits.append(commit(shop, files))
        (tmp_path / "sleep.log").write_text(
            "2026-12-24 08:00:00 +0000 Start               \tpmset log\n", encoding="utf-8"
        )
        return shop / NATIVE_PLAN, commits

    return build


def write_native_session(config_folder: Path, reviews: dict[str, list[dict]]) -> None:
    last_reply = assistant(moment(11, 45))
    write_session(
        config_folder, "s1", reviews, records=[wrote_start(moment(9), output=MILLION), last_reply]
    )


def review(
    start: datetime, plan_file: Path, diff: str, task: str = "1, 2", **block
) -> list[dict]:
    return dispatched(
        start,
        start + timedelta(minutes=30),
        role="reviewer",
        task=task,
        plan=str(plan_file),
        workdir=plan_file.parents[3],
        diff=diff,
        reply="VERDICT: approve",
        output=MILLION,
        **block,
    )


def test_native_run_with_two_parts_prints_its_numbers_by_part(
    environment, native_shop, tmp_path
):
    plan_file, commits = native_shop(10, 20, 40)
    write_native_session(
        tmp_path / "config",
        {
            "part-1": review(moment(10), plan_file, f"{commits[0]}..{commits[2]}", part="1"),
            "part-2": review(moment(11), plan_file, f"{commits[2]}..{commits[3]}", part="2"),
        },
    )

    done = run_report(str(plan_file), environment=environment)

    assert done.stdout == (
        "Run: feature (shop), 2026-12-24 to 2026-12-24, native\n"
        "Time: 2.5 h in all; agents 1.0, asleep 0.0, waiting 0.0, other 1.5\n"
        "Cost: $30 at list prices of 2026-12-24; main 10, builds 0, fixes 0, reviews 20,"
        " re-reviews 0, branch 0, other 0\n"
        "Tasks: 3; 2 parts reviewed, 2 passed their first review; 0 fix rounds\n"
        "Size: 70 added lines in all; median 35 per review\n"
    )
    assert done.stderr == ""
    assert done.returncode == 0


def test_native_run_with_one_part_counts_the_branch_review_as_its_review(
    environment, native_shop, tmp_path
):
    plan_file, commits = native_shop(10, 20)
    branch = review(moment(10), plan_file, f"{commits[0]}..{commits[2]}", scope="branch")
    write_native_session(tmp_path / "config", {"branch": branch})

    done = run_report(str(plan_file), environment=environment)

    assert done.stdout == (
        "Run: feature (shop), 2026-12-24 to 2026-12-24, native\n"
        "Time: 1.5 h in all; agents 0.5, asleep 0.0, waiting 0.0, other 1.0\n"
        "Cost: $20 at list prices of 2026-12-24; main 10, builds 0, fixes 0, reviews 0,"
        " re-reviews 0, branch 10, other 0\n"
        "Tasks: 2; 1 part reviewed, 1 passed its first review; 0 fix rounds\n"
        "Size: 30 added lines in all; median 30 per review\n"
    )
    assert done.stderr == ""
    assert done.returncode == 0


def test_size_of_a_task_keeps_the_lines_of_the_plan_folder(environment, tmp_path):
    shop = init_repository(tmp_path / "shop")
    plan_file = shop / NATIVE_PLAN
    base = commit(shop, {NATIVE_PLAN: "# Plan\n"})
    task = commit(shop, {"app.py": "line\n" * 40, "docs/dev/feature/notes.md": "one\ntwo\n"})
    build = dispatched(moment(9), moment(10), plan=str(plan_file), workdir=shop)
    write_session(
        tmp_path / "config",
        "s1",
        {"build": build, "review": review(moment(10), plan_file, f"{base}..{task}", task="1")},
    )

    done = run_report(str(plan_file), environment=environment)

    assert done.stdout.splitlines()[4].startswith("Size: 42 added lines in all;")


def test_native_run_recorded_twice_leaves_one_line_in_the_history(
    environment, native_shop, tmp_path
):
    plan_file, commits = native_shop(10, 20)
    branch = review(moment(10), plan_file, f"{commits[0]}..{commits[2]}", scope="branch")
    write_native_session(tmp_path / "config", {"branch": branch})

    run_report(str(plan_file), environment=environment)
    run_report(str(plan_file), environment=environment)

    assert [(entry["mode"], entry["sizes"]["total"]) for entry in history(tmp_path / "config")] == [
        ("native", 30)
    ]


def test_run_whose_plan_file_is_gone_prints_the_same_numbers(environment, plan):
    plan.unlink()

    done = run_report(str(plan), environment=environment)

    assert done.stdout == REPORT
    assert done.returncode == 0


@pytest.mark.parametrize(
    ("dispatches", "block"),
    [
        (["build"], {"part": "1"}),
        ([], {"scope": "branch"}),
    ],
    ids=["a-part-reviewed-beside-a-builder", "no-builder"],
)
def test_native_run_whose_plan_file_is_gone_gives_the_reason_and_records_nothing(
    environment, native_shop, tmp_path, dispatches, block
):
    plan_file, commits = native_shop(10, 20)
    build = dispatched(moment(9), moment(10), plan=str(plan_file), workdir=plan_file.parents[3])
    reviews = {name: build for name in dispatches}
    reviews["review"] = review(moment(10), plan_file, f"{commits[0]}..{commits[2]}", **block)
    write_native_session(tmp_path / "config", reviews)
    plan_file.unlink()

    done = run_report(str(plan_file), environment=environment)

    assert done.returncode == 1
    assert done.stdout == ""
    assert done.stderr == (
        "numbers not available: a native run needs its plan file:"
        " cannot read plan.md: No such file or directory\n"
    )
    assert not (tmp_path / "config" / "craft").exists()


def test_run_of_reviewed_tasks_without_a_builder_needs_no_plan_file(environment, tmp_path):
    shop = init_repository(tmp_path / "shop")
    plan_file = shop / NATIVE_PLAN
    base = commit(shop, {NATIVE_PLAN: "# Plan\n"})
    task = commit(shop, {"app.py": "line\n" * 40})
    (tmp_path / "sleep.log").write_text(
        "2026-12-24 08:00:00 +0000 Start               \tpmset log\n", encoding="utf-8"
    )
    write_session(
        tmp_path / "config",
        "s1",
        {"review": review(moment(10), plan_file, f"{base}..{task}", task="1")},
    )
    plan_file.unlink()

    done = run_report(str(plan_file), environment=environment)

    assert done.stderr == ""
    assert done.stdout.splitlines()[0] == (
        "Run: feature (shop), 2026-12-24 to 2026-12-24, mode unknown"
    )
    assert done.stdout.splitlines()[3:] == [
        "Tasks: 1; 1 passed its first review; 0 fix rounds",
        "Size: 40 added lines in all; median 40 added lines; 0 tasks above 300",
    ]


def test_size_of_a_part_leaves_out_only_the_plan_and_the_spec_beside_it(environment, tmp_path):
    shop = init_repository(tmp_path / "shop")
    plan_file = shop / "packages" / "api" / "plan.md"
    mode_line = "Mode: native since 2026-12-24T09:00:00Z\n"
    base = commit(shop, {"packages/api/plan.md": mode_line})
    part = commit(
        shop,
        {
            "packages/api/app.py": "line\n" * 40,
            "packages/api/notes.md": "one\ntwo\n",
            "packages/api/spec.md": "rule\n" * 7,
            "packages/api/plan.md": f"{mode_line}ticked\n",
        },
    )
    part_review = dispatched(
        moment(10),
        moment(11),
        role="reviewer",
        plan=str(plan_file),
        workdir=shop,
        diff=f"{base}..{part}",
        part="1",
        reply="VERDICT: approve",
    )
    write_native_session(tmp_path / "config", {"part-1": part_review})

    done = run_report(str(plan_file), environment=environment)

    assert done.stdout.splitlines()[4] == "Size: 42 added lines in all; median 42 per review"
