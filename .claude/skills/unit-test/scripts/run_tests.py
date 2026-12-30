#!/usr/bin/env python3
"""
Helper script to run Python unit tests with the correct virtual environment.

Usage:
    python run_tests.py                           # Run all tests
    python run_tests.py path/to/test_file.py      # Run specific test file
    python run_tests.py path/to/module/           # Run tests in directory
    python run_tests.py -v                        # Run all tests with verbose output
    python run_tests.py --cov module_name         # Run with coverage
"""

import subprocess
import sys
import os

VENV_PATH = "~/agent_venv/bin/activate"


def run_tests(test_path: str = None, verbose: bool = True, coverage: str = None):
    """Run pytest with the virtual environment activated."""

    # Build the pytest command
    cmd = ["pytest"]

    if verbose:
        cmd.append("-v")

    if coverage:
        cmd.extend(["--cov", coverage])

    if test_path:
        cmd.append(test_path)

    # Run with the virtual environment activated
    activate_cmd = f"source {VENV_PATH} && {' '.join(cmd)}"

    result = subprocess.run(
        activate_cmd,
        shell=True,
        executable="/bin/bash"
    )

    return result.returncode


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Run Python unit tests")
    parser.add_argument("path", nargs="?", help="Test file or directory path")
    parser.add_argument("-v", "--verbose", action="store_true", default=True,
                        help="Verbose output (default: True)")
    parser.add_argument("--cov", metavar="MODULE", help="Run with coverage for specified module")

    args = parser.parse_args()

    return_code = run_tests(
        test_path=args.path,
        verbose=args.verbose,
        coverage=args.cov
    )

    sys.exit(return_code)


if __name__ == "__main__":
    main()
