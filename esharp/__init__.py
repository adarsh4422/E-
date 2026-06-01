"""E# — a programming language in plain English."""
from esharp.interpreter import Interpreter
from esharp.parser import parse_source

__version__ = "1.0.0"


def run(source: str) -> None:
    program = parse_source(source)
    Interpreter().run(program)


def run_file(path: str) -> None:
    with open(path, encoding="utf-8") as f:
        run(f.read())
