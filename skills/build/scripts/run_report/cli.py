from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from .git_checkout import GitCheckout
from .history import HistoryFile
from .plan_file import PlanFile
from .run import Dispatch, Run
from .run_numbers import RunNumbers, Title, measure, reviews_by_unit
from .sleep_log import asleep_during, read_sleep_log
from .summary import render
from .timeline import Span, Timeline
from .transcripts import NumbersNotAvailable, TranscriptStore

EXIT_REPORTED = 0
EXIT_NOT_AVAILABLE = 1
EXIT_USAGE = 2

_NO_HISTORY = "--no-history"
_PLAN_FILES_NAMED_BY_THEIR_FOLDER = ("plan.md", "spec-plan.md")
_SPEC_FILE_BESIDE_THE_PLAN = "spec.md"
_USAGE = f"usage: python3 run_report <plan file> [{_NO_HISTORY}]"


def main(argv: Sequence[str], environ: Mapping[str, str]) -> int:
    plan_files = [argument for argument in argv if argument != _NO_HISTORY]
    if len(plan_files) != 1 or plan_files[0].startswith("-"):
        print(_USAGE, file=sys.stderr)
        return EXIT_USAGE
    plan = Path(plan_files[0]).resolve()
    config_folder = _config_folder(environ)
    checkout = GitCheckout(plan.parent)
    try:
        plan_file = PlanFile.of(plan)
        ticks = checkout.tick_times(plan)
        run = TranscriptStore(config_folder).run_of(plan, plan_file.native_starts, ticks)
        # Without the plan the native tasks would be missed, and the numbers wrong.
        if plan_file.read_failure and run.shows_native_work:
            reason = f"a native run needs its plan file: {plan_file.read_failure}"
            raise NumbersNotAvailable(reason)
    except NumbersNotAvailable as exc:
        print(f"numbers not available: {exc}", file=sys.stderr)
        return EXIT_NOT_AVAILABLE
    numbers = measure(
        run,
        _time_asleep(run.period),
        _added_lines_by_unit(run, plan),
        plan_file.ticked_tasks,
    )
    title = Title(checkout.name, _plan_name(plan))
    # Before anything goes to standard error, so that the report comes first.
    print(render(title, numbers), flush=True)
    if _NO_HISTORY not in argv:
        _record(HistoryFile(config_folder / "craft" / "runs.jsonl"), title, numbers)
    return EXIT_REPORTED


def _config_folder(environ: Mapping[str, str]) -> Path:
    configured = environ.get("CLAUDE_CONFIG_DIR")
    return Path(configured) if configured else Path.home() / ".claude"


def _record(history: HistoryFile, title: Title, numbers: RunNumbers) -> None:
    """Say why the history was not written; the report itself still stands."""
    try:
        history.record(title, numbers)
    except OSError as exc:
        print(f"history not written to {history.path}: {exc.strerror}", file=sys.stderr)


def _time_asleep(period: Span) -> Timeline | None:
    log = read_sleep_log()
    return None if log is None else asleep_during(log, period)


def _added_lines_by_unit(run: Run, plan: Path) -> dict[str, int | None]:
    """Count what each first review looked at; fix rounds are not part of the size."""
    return {
        unit: _added_lines(review, plan)
        for unit, review in reviews_by_unit(run).items()
        if review
    }


def _added_lines(review: Dispatch, plan: Path) -> int | None:
    workdir, commit_range = review.block.workdir, review.block.commit_range
    if workdir is None or commit_range is None:
        return None
    # The range of a part also holds the ticks, and may hold the spec and the plan.
    planning_files = (plan, plan.with_name(_SPEC_FILE_BESIDE_THE_PLAN))
    without = planning_files if review.block.part else ()
    return GitCheckout(workdir).added_lines(commit_range, without)


def _plan_name(plan: Path) -> str:
    return plan.parent.name if plan.name in _PLAN_FILES_NAMED_BY_THEIR_FOLDER else plan.stem
