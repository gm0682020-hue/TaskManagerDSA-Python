"""Module entry point for ``python -m task_manager_dsa``."""

import sys

from task_manager_dsa.cli.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
