from collections.abc import Callable
from pathlib import Path

from checker.markdown import MarkdownParseError
from checker.model import Violation

NOT_UTF8_MESSAGE = "file is not valid UTF-8"


def inspect_each(
    paths: list[Path], rule: str, inspect: Callable[[Path], list[Violation]]
) -> list[Violation]:
    return [violation for path in paths for violation in _inspect_safely(path, rule, inspect)]


def _inspect_safely(
    path: Path, rule: str, inspect: Callable[[Path], list[Violation]]
) -> list[Violation]:
    try:
        return inspect(path)
    except MarkdownParseError as error:
        return [Violation(path, None, rule, str(error))]
    except UnicodeDecodeError:
        return [Violation(path, None, rule, NOT_UTF8_MESSAGE)]
