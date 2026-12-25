from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from .git_checkout import GitCheckout
from .history import HistoryFile
from .run import Dispatch, Run
from .run_numbers import RunNumbers, Title, first_reviews, measure
from .sleep_log import asleep_during, read_sleep_log
from .summary import render
from .timeline import Span, Timeline
from .transcripts import NumbersNotAvailable, TranscriptStore

EXIT_REPORTED = 0
EXIT_NOT_AVAILABLE = 1
EXIT_USAGE = 2

_NO_HISTORY = "--no-history"
_PLAN_FILES_NAMED_BY_THEIR_FOLDER = ("plan.md", "spec-plan.md")
_USAGE = f"usage: python3 run_report <plan file> [{_NO_HISTORY}]"


def main(argv: Sequence[str], environ: Mapping[str, str]) -> int:
    plan_files = [argument for argument in argv if argument != _NO_HISTORY]
    if len(plan_files) != 1 or plan_files[0].startswith("-"):
        print(_USAGE, file=sys.stderr)
        return EXIT_USAGE
    plan = Path(plan_files[0]).resolve()
    config_folder = _config_folder(environ)
    try:
        run = TranscriptStore(config_folder).run_of(plan)
    except NumbersNotAvailable as exc:
        print(f"numbers not available: {exc}", file=sys.stderr)
        return EXIT_NOT_AVAILABLE
    numbers = measure(run, _time_asleep(run.period), _added_lines_by_task(run))
    title = Title(GitCheckout(plan.parent).name, _plan_name(plan))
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


def _added_lines_by_task(run: Run) -> dict[str, int | None]:
    """Count what each task's first review looked at; fix rounds are not part of its size."""
    return {
        task: _added_lines(review)
        for task, review in first_reviews(run.dispatches).items()
        if review
    }


def _added_lines(review: Dispatch) -> int | None:
    workdir, commit_range = review.block.workdir, review.block.commit_range
    if workdir is None or commit_range is None:
        return None
    return GitCheckout(workdir).added_lines(commit_range)


def _plan_name(plan: Path) -> str:
    return plan.parent.name if plan.name in _PLAN_FILES_NAMED_BY_THEIR_FOLDER else plan.stem
