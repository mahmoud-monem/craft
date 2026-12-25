"""Start the run report with `python3 <this folder> <plan file>`."""

import os
import sys
from pathlib import Path


def _run() -> int:
    # Checked here, before the package: an older Python cannot import it.
    if sys.version_info < (3, 11):  # noqa: UP036
        print("numbers not available: Python 3.11 or later is needed", file=sys.stderr)
        return 1
    # Run as a folder, Python puts the package itself on the path, not its parent.
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    # The report changes nothing but the history file, so it leaves no cache in the plugin.
    sys.dont_write_bytecode = True
    from run_report.cli import main

    return main(sys.argv[1:], os.environ)


if __name__ == "__main__":
    sys.exit(_run())
