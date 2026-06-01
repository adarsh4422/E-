"""Statement parser for E# programs."""
import re
from typing import List, Optional, Tuple

from esharp.ast import *
from esharp.expr_parser import parse_expression


VAR = r"[a-zA-Z_][\w#]*"


def _split_comma_args(text: str) -> List[str]:
    """Split display/ask argument lists on commas outside of strings."""
    parts: List[str] = []
    current: List[str] = []
    in_string = False
    i = 0
    while i < len(text):
        c = text[i]
        if c == '"' and (i == 0 or text[i - 1] != "\\"):
            in_string = not in_string
            current.append(c)
        elif c == "," and not in_string:
            part = "".join(current).strip()
            if part:
                parts.append(part)
            current = []
            i += 1
            continue
        else:
            current.append(c)
        i += 1
    part = "".join(current).strip()
    if part:
        parts.append(part)
    return parts


def _parse_display_values(prefix: str, text: str, lineno: int) -> Stmt:
    body = text[len(prefix) :].strip()
    if body.lower().startswith("both "):
        body = body[5:].strip()
        chunks = re.split(r"\s+and\s+", body, flags=re.I)
    elif "," in body:
        chunks = _split_comma_args(body)
        if len(chunks) > 1:
            values = [parse_expression(part.strip()) for part in chunks if part.strip()]
            return DisplayBoth(values=values)
    return Display(parse_expression(body))


class ParseError(Exception):
    def __init__(self, message: str, line: int = 0):
        self.line = line
        super().__init__(f"Line {line}: {message}" if line else message)


class StatementParser:
    def __init__(self, lines: List[Tuple[int, str]]):
        self.lines = lines
        self.pos = 0

    def parse_program(self) -> Program:
        stmts = self._parse_block(end_markers={"end program"})
        return Program(statements=stmts)

    def _current(self) -> Optional[Tuple[int, str]]:
        if self.pos >= len(self.lines):
            return None
        return self.lines[self.pos]

    def _peek_text(self) -> str:
        cur = self._current()
        return cur[1].lower() if cur else ""

    def _line_no(self) -> int:
        cur = self._current()
        return cur[0] if cur else 0

    def _advance(self) -> Tuple[int, str]:
        cur = self._current()
        if not cur:
            raise ParseError("Unexpected end of program", self._line_no())
        self.pos += 1
        return cur

    def _parse_block(
        self,
        end_markers: set,
        consume_end: bool = False,
        end_prefixes: Optional[tuple] = None,
    ) -> List[Stmt]:
        stmts: List[Stmt] = []
        while self.pos < len(self.lines):
            _, text = self.lines[self.pos]
            low = text.lower().strip()
            if low in end_markers or (
                end_prefixes and any(low.startswith(p) for p in end_prefixes)
            ):
                if consume_end:
                    self.pos += 1
                return stmts
            stmts.append(self._parse_statement())
        return stmts

    def _parse_statement(self) -> Stmt:
        lineno, text = self._advance()
        low = text.lower().strip()

        # --- Variables ---
        m = re.match(
            rf"create\s+(number|text|truth|list|nothing)\s+({VAR})\s+as\s+(.+)",
            text,
            re.I,
        )
        if m:
            type_name, name, expr_text = m.group(1).lower(), m.group(2), m.group(3)
            return Create(type_name, name, parse_expression(expr_text.strip()))

        m = re.match(rf"set\s+({VAR})\s+to\s+(.+)", text, re.I)
        if m:
            return Set(m.group(1), parse_expression(m.group(2).strip()))

        m = re.match(rf"add\s+(.+)\s+to\s+({VAR})\s*$", text, re.I)
        if m:
            return AddTo(m.group(2), parse_expression(m.group(1).strip()))

        m = re.match(rf"subtract\s+(.+)\s+from\s+({VAR})\s*$", text, re.I)
        if m:
            return SubtractFrom(m.group(2), parse_expression(m.group(1).strip()))

        m = re.match(rf"multiply\s+({VAR})\s+by\s+(.+)", text, re.I)
        if m:
            return MultiplyBy(m.group(1), parse_expression(m.group(2).strip()))

        m = re.match(rf"divide\s+({VAR})\s+by\s+(.+)", text, re.I)
        if m:
            return DivideBy(m.group(1), parse_expression(m.group(2).strip()))

        m = re.match(r"divide\s+(.+)\s+by\s+(.+)", low, re.I)
        if m:
            left = text[text.lower().index("divide ") + 7 : text.lower().rindex(" by ")].strip()
            right = text[text.lower().rindex(" by ") + 4 :].strip()
            return DivideLiteral(parse_expression(left), parse_expression(right))

        # --- I/O ---
        for prefix in ("display ", "show ", "print "):
            if low.startswith(prefix):
                return _parse_display_values(prefix, text, lineno)

        if low in ("end line", "endline", "new line", "newline", "line break"):
            return EndLine()

        m = re.match(rf'ask\s+(.+)\s+and\s+store\s+in\s+({VAR})', text, re.I)
        if m:
            return Ask(parse_expression(m.group(1).strip()), m.group(2))

        # --- Control flow ---
        if low.startswith("if ") and low.endswith(" then"):
            cond_text = text[3:-5].strip()
            block_end = {"end if", "else"}
            block_prefixes = ("else if ",)
            body = self._parse_block(
                block_end, consume_end=False, end_prefixes=block_prefixes
            )
            branches = [(parse_expression(cond_text), body)]
            while self.pos < len(self.lines):
                _, nxt = self.lines[self.pos]
                nl = nxt.lower().strip()
                if nl.startswith("else if ") and nl.endswith(" then"):
                    self.pos += 1
                    cond_t = nxt[8:-5].strip()
                    b = self._parse_block(
                        block_end, consume_end=False, end_prefixes=block_prefixes
                    )
                    branches.append((parse_expression(cond_t), b))
                elif nl == "else":
                    self.pos += 1
                    else_body = self._parse_block({"end if"}, consume_end=True)
                    return If(branches=branches, else_body=else_body)
                elif nl == "end if":
                    self.pos += 1
                    return If(branches=branches, else_body=None)
                else:
                    break
            if self.pos < len(self.lines) and self.lines[self.pos][1].lower().strip() == "end if":
                self.pos += 1
            return If(branches=branches, else_body=None)

        m = re.match(r"repeat\s+(.+)\s+times\s*$", low, re.I)
        if m:
            count_text = text[7 : text.lower().rindex(" times")].strip()
            body = self._parse_block({"end repeat"}, consume_end=True)
            return RepeatCount(parse_expression(count_text), body)

        if low.startswith("repeat while ") and not low.endswith("times"):
            cond_text = text[13:].strip()
            body = self._parse_block({"end repeat"}, consume_end=True)
            return RepeatWhile(parse_expression(cond_text), body)

        if low.startswith("repeat until "):
            cond_text = text[13:].strip()
            body = self._parse_block({"end repeat"}, consume_end=True)
            from esharp.ast import UnaryOp

            # repeat until C  ==  repeat while (not C)
            return RepeatWhile(
                UnaryOp(op="not", operand=parse_expression(cond_text)),
                body,
            )

        m = re.match(rf"for\s+each\s+({VAR})\s+in\s+(.+)", text, re.I)
        if m:
            body = self._parse_block({"end for"}, consume_end=True)
            return ForEach(m.group(1), parse_expression(m.group(2).strip()), body)

        if low == "skip iteration":
            return Continue()
        if low == "stop loop":
            return Break()

        # --- Functions ---
        m = re.match(r"define\s+function\s+(\w+)\s+taking\s+(.+)", low, re.I)
        if m:
            params_str = m.group(2).strip()
            params = [p.strip() for p in re.split(r"\s+and\s+", params_str, flags=re.I)]
            body = self._parse_block({"end function"}, consume_end=True)
            return FunctionDef(m.group(1), params, body)

        m = re.match(r"call\s+(\w+)\s+with\s+(.+)", low, re.I)
        if m:
            args_text = text[text.lower().index(" with ") + 6 :].strip()
            args = self._parse_call_arguments(args_text)
            return Call(m.group(1), args)

        if low.startswith("give back "):
            expr_text = text[10:].strip()
            return Return(parse_expression(expr_text))

        # --- Lists ---
        m = re.match(rf"remove\s+(.+)\s+from\s+({VAR})\s*$", text, re.I)
        if m:
            return ListRemove(m.group(2), parse_expression(m.group(1).strip()))

        # --- Try/catch ---
        if low == "try":
            try_body = self._parse_block(
                {"end try"}, consume_end=False, end_prefixes=("catch error as",)
            )
            if self.pos >= len(self.lines):
                raise ParseError("Expected catch after try", lineno)
            _, catch_line = self.lines[self.pos]
            cm = re.match(rf"catch\s+error\s+as\s+({VAR})", catch_line, re.I)
            if not cm:
                raise ParseError("Expected 'catch error as e'", lineno)
            self.pos += 1
            catch_body = self._parse_block({"end try"}, consume_end=True)
            return TryCatch(try_body, cm.group(1), catch_body)

        # --- Graphics ---
        m = re.match(
            r'open\s+3d\s+window\s+titled\s+(.+)\s+with\s+width\s+(.+)\s+and\s+height\s+(.+)',
            text,
            re.I,
        )
        if m:
            return Open3dWindow(
                parse_expression(m.group(1).strip()),
                parse_expression(m.group(2).strip()),
                parse_expression(m.group(3).strip()),
            )

        m = re.match(
            r'set\s+3d\s+camera\s+at\s+(.+)\s+with\s+yaw\s+(.+)',
            text,
            re.I,
        )
        if m:
            x_str, y_str, z_str = self._split_xyz(m.group(1).strip())
            return Set3dCamera(
                parse_expression(x_str),
                parse_expression(y_str),
                parse_expression(z_str),
                parse_expression(m.group(2).strip()),
            )

        m = re.match(
            r'draw\s+cube\s+at\s+(.+)\s+with\s+size\s+(.+)\s+colored\s+(.+)',
            text,
            re.I,
        )
        if m:
            x_str, y_str, z_str = self._split_xyz(m.group(1).strip())
            return DrawCube3d(
                parse_expression(x_str),
                parse_expression(y_str),
                parse_expression(z_str),
                parse_expression(m.group(2).strip()),
                parse_expression(m.group(3).strip()),
            )

        m = re.match(r'draw\s+floor\s+with\s+size\s+(.+)\s+colored\s+(.+)', text, re.I)
        if m:
            return DrawFloor3d(
                parse_expression(m.group(1).strip()),
                parse_expression(m.group(2).strip()),
            )

        m = re.match(
            r'open\s+window\s+titled\s+(.+)\s+with\s+width\s+(.+)\s+and\s+height\s+(.+)',
            low,
            re.I,
        )
        if m:
            return self._parse_open_window(text)

        if low in ("stop game loop", "exit game loop", "quit game"):
            return StopGameLoop()

        if low == "close window":
            return CloseWindow()

        m = re.match(r"set\s+background\s+color\s+to\s+(.+)", low, re.I)
        if m:
            expr_text = text[text.lower().index(" to ") + 4 :]
            return SetBackground(parse_expression(expr_text.strip()))

        m = re.match(
            r"draw\s+circle\s+at\s+(.+)\s+with\s+radius\s+(.+)\s+colored\s+(.+)",
            low,
            re.I,
        )
        if m:
            return self._parse_draw_circle(text)

        m = re.match(
            r"draw\s+rectangle\s+at\s+(.+)\s+with\s+width\s+(.+)\s+and\s+height\s+(.+)\s+colored\s+(.+)",
            low,
            re.I,
        )
        if m:
            return self._parse_draw_rectangle(text)

        m = re.match(
            r"draw\s+line\s+from\s+(.+)\s+to\s+(.+)\s+colored\s+(.+)",
            low,
            re.I,
        )
        if m:
            return self._parse_draw_line(text)

        m = re.match(
            r'draw\s+text\s+(.+)\s+at\s+(.+)\s+colored\s+(.+)',
            low,
            re.I,
        )
        if m:
            return self._parse_draw_text(text)

        m = re.match(r'load\s+image\s+(.+)\s+as\s+(\w+)', low, re.I)
        if m:
            path_part = text[text.lower().index("load image ") + 11 : text.lower().rindex(" as ")].strip()
            return LoadImage(parse_expression(path_part), m.group(2))

        m = re.match(r"draw\s+sprite\s+(\w+)\s+at\s+(.+)", low, re.I)
        if m:
            at_part = text[text.lower().index(" at ") + 4 :].strip()
            x_str, y_str = self._split_xy(at_part)
            return DrawSprite(m.group(1), parse_expression(x_str), parse_expression(y_str))

        if low == "refresh screen":
            return RefreshScreen()

        if low == "wait for key press":
            return WaitKey()

        m = re.match(r'on\s+key\s+(.+)\s+do\s*$', low, re.I)
        if m:
            key = self._extract_string_literal(m.group(1).strip())
            body = self._parse_block({"end on"}, consume_end=True)
            return OnKey(key, body)

        if low == "start game loop":
            body = self._parse_block({"end game loop"}, consume_end=True)
            return GameLoop(body)

        raise ParseError(f"Unrecognized statement: {text}", lineno)

    def _parse_call_arguments(self, args_text: str) -> List[Expr]:
        parts = re.split(r"\s+and\s+", args_text, flags=re.I)
        return [parse_expression(p.strip()) for p in parts if p.strip()]

    def _extract_string_literal(self, s: str) -> str:
        s = s.strip()
        if s.startswith('"') and s.endswith('"'):
            return s[1:-1]
        return s.strip('"')

    def _split_xy(self, at_part: str) -> Tuple[str, str]:
        # "400, 300" or "x, y"
        parts = [p.strip() for p in at_part.split(",", 1)]
        if len(parts) != 2:
            raise ParseError(f"Expected x, y coordinates: {at_part}", self._line_no())
        return parts[0], parts[1]

    def _split_xyz(self, at_part: str) -> Tuple[str, str, str]:
        parts = [p.strip() for p in at_part.split(",")]
        if len(parts) != 3:
            raise ParseError(f"Expected x, y, z coordinates: {at_part}", self._line_no())
        return parts[0], parts[1], parts[2]

    def _parse_open_window(self, text: str) -> OpenWindow:
        low = text.lower()
        t_start = low.index("titled ") + 7
        t_end = low.index(" with width ")
        title_expr = text[t_start:t_end].strip()
        w_start = t_end + 12
        w_end = low.index(" and height ")
        w_expr = text[w_start:w_end].strip()
        h_expr = text[w_end + 12 :].strip()
        return OpenWindow(
            parse_expression(title_expr),
            parse_expression(w_expr),
            parse_expression(h_expr),
        )

    def _parse_draw_circle(self, text: str) -> DrawCircle:
        low = text.lower()
        at_start = low.index("at ") + 3
        at_end = low.index(" with radius ")
        xy = text[at_start:at_end].strip()
        x_str, y_str = self._split_xy(xy)
        r_start = at_end + 13
        r_end = low.index(" colored ")
        radius = text[r_start:r_end].strip()
        color = text[r_end + 9 :].strip()
        return DrawCircle(
            parse_expression(x_str),
            parse_expression(y_str),
            parse_expression(radius),
            parse_expression(color),
        )

    def _parse_draw_rectangle(self, text: str) -> DrawRectangle:
        low = text.lower()
        at_start = low.index("at ") + 3
        at_end = low.index(" with width ")
        xy = text[at_start:at_end].strip()
        x_str, y_str = self._split_xy(xy)
        w_start = at_end + 12
        w_end = low.index(" and height ")
        w_expr = text[w_start:w_end].strip()
        h_start = w_end + 12
        h_end = low.index(" colored ")
        h_expr = text[h_start:h_end].strip()
        color = text[h_end + 9 :].strip()
        return DrawRectangle(
            parse_expression(x_str),
            parse_expression(y_str),
            parse_expression(w_expr),
            parse_expression(h_expr),
            parse_expression(color),
        )

    def _parse_draw_line(self, text: str) -> DrawLine:
        low = text.lower()
        f_start = low.index("from ") + 5
        f_end = low.index(" to ")
        from_xy = text[f_start:f_end].strip()
        x1, y1 = self._split_xy(from_xy)
        t_start = f_end + 4
        t_end = low.index(" colored ")
        to_xy = text[t_start:t_end].strip()
        x2, y2 = self._split_xy(to_xy)
        color = text[t_end + 9 :].strip()
        return DrawLine(
            parse_expression(x1),
            parse_expression(y1),
            parse_expression(x2),
            parse_expression(y2),
            parse_expression(color),
        )

    def _parse_draw_text(self, text: str) -> DrawText:
        low = text.lower()
        # draw text "Hello" at x, y colored "yellow" with size 24
        txt_start = low.index("draw text ") + 10
        txt_end = low.index(" at ")
        txt_expr = text[txt_start:txt_end].strip()
        at_start = txt_end + 4
        at_end = low.index(" colored ")
        at_part = text[at_start:at_end].strip()
        x_str, y_str = self._split_xy(at_part)
        color_start = at_end + 9
        size = None
        if " with size " in low:
            sz_idx = low.index(" with size ")
            color_expr = text[color_start:sz_idx].strip()
            size_expr = text[sz_idx + 11 :].strip()
            size = parse_expression(size_expr)
        else:
            color_expr = text[color_start:].strip()
        return DrawText(
            parse_expression(txt_expr),
            parse_expression(x_str),
            parse_expression(y_str),
            parse_expression(color_expr),
            size,
        )


def parse_source(source: str) -> Program:
    from esharp.lexer import tokenize_lines

    lines = tokenize_lines(source)
    return StatementParser(lines).parse_program()
