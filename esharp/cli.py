"""E# interpreter command-line interface."""
import argparse
import sys
from pathlib import Path

from esharp import __version__, run, run_file


def main() -> None:
    parser = argparse.ArgumentParser(
        description="E# — a programming language written in plain English",
    )
    parser.add_argument(
        "file",
        nargs="?",
        help="E# source file (.esh)",
    )
    parser.add_argument(
        "-e",
        "--eval",
        dest="code",
        help="Run E# source code string",
    )
    parser.add_argument(
        "-v",
        "--version",
        action="version",
        version=f"E# {__version__}",
    )
    args = parser.parse_args()

    if args.code:
        try:
            run(args.code)
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
        return

    if not args.file:
        parser.print_help()
        sys.exit(0)

    path = Path(args.file)
    if not path.exists():
        print(f"Error: file not found: {path}", file=sys.stderr)
        sys.exit(1)

    try:
        run_file(str(path))
    except SyntaxError as e:
        print(f"Syntax error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
