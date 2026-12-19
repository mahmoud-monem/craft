from collections.abc import Callable
from pathlib import Path
from typing import TypeVar

from checker.markdown import MarkdownParseError
from checker.model import Violation

NOT_UTF8_MESSAGE = "file is not valid UTF-8"

Value = TypeVar("Value")


def inspect_each(
    paths: list[Path], rule: str, inspect: Callable[[Path], list[Violation]]
) -> list[Violation]:
    inspected, unreadable = _attempt_each(paths, rule, inspect)
    return [
        violation
        for path in paths
        for violation in (inspected[path] if path in inspected else unreadable[path])
    ]


def collect_each(
    paths: list[Path], rule: str, collect: Callable[[Path], Value]
) -> tuple[dict[Path, Value], list[Violation]]:
    collected, unreadable = _attempt_each(paths, rule, collect)
    return collected, [violation for violations in unreadable.values() for violation in violations]


def _attempt_each(
    paths: list[Path], rule: str, attempt: Callable[[Path], Value]
) -> tuple[dict[Path, Value], dict[Path, list[Violation]]]:
    succeeded: dict[Path, Value] = {}
    failed: dict[Path, list[Violation]] = {}
    for path in paths:
        try:
            succeeded[path] = attempt(path)
        except MarkdownParseError as error:
            failed[path] = [Violation(path, None, rule, str(error))]
        except UnicodeDecodeError:
            failed[path] = [Violation(path, None, rule, NOT_UTF8_MESSAGE)]
        except OSError as error:
            failed[path] = [Violation(path, None, rule, f"file cannot be read: {error.strerror}")]
    return succeeded, failed
