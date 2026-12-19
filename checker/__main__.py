import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from checker import config
from checker.model import Violation
from checker.repo import Repo
from checker.runner import Check, run_checks

EXIT_CLEAN = 0
EXIT_VIOLATIONS = 1
EXIT_USAGE = 2


def main(
    argv: Sequence[str],
    build_checks: Callable[[], list[Check]] = config.build_checks,
) -> int:
    if len(argv) != 1:
        print("usage: python -m checker <path>", file=sys.stderr)
        return EXIT_USAGE
    root = Path(argv[0])
    if not root.is_dir():
        print(f"error: not a directory: {root}", file=sys.stderr)
        return EXIT_USAGE
    violations = run_checks(build_checks(), Repo(root))
    for violation in violations:
        print(format_violation(violation))
    return EXIT_VIOLATIONS if violations else EXIT_CLEAN


def format_violation(violation: Violation) -> str:
    location = violation.path.as_posix()
    if violation.line is not None:
        location = f"{location}:{violation.line}"
    return f"{location}: {violation.rule}: {violation.message}"


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
