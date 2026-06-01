"""Line-oriented lexer for E# source."""
import re
from typing import List, Tuple


def strip_comments(line: str) -> str:
    """Remove # comments (not inside strings)."""
    result = []
    in_string = False
    i = 0
    while i < len(line):
        c = line[i]
        if c == '"' and (i == 0 or line[i - 1] != "\\"):
            in_string = not in_string
            result.append(c)
        elif c == "#" and not in_string and (i == 0 or line[i - 1].isspace()):
            # # only starts a comment at line start or after whitespace (E# stays a name)
            break
        else:
            result.append(c)
        i += 1
    return "".join(result).rstrip()


def tokenize_lines(source: str) -> List[Tuple[int, str]]:
    """Return (line_number, stripped_line) for non-empty lines."""
    lines = []
    for num, raw in enumerate(source.splitlines(), start=1):
        line = strip_comments(raw).strip()
        if line:
            lines.append((num, line))
    return lines
