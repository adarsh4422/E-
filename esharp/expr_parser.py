"""Expression parser for E# natural-language expressions."""
import re
from typing import List, Optional, Union

from esharp.ast import (
    BinOp, CallExpr, Expr, IndexExpr, KeyPressed, ListLit, NothingLit,
    NumberLit, SliceExpr, TextLit, TruthLit, UnaryOp, Var,
)

# Longest-match operators
PHRASE_OPS = [
    "is greater than or equal to",
    "is less than or equal to",
    "is greater than",
    "is less than",
    "to the power of",
    "divided by",
    "joined with",
    "is not",
    "contains",
    "equals",
    "modulo",
    "times",
    "plus",
    "minus",
]

UNARY_OPS = [
    ("length of", "len"),
    ("uppercase of", "upper"),
    ("lowercase of", "lower"),
]


class ExprTokenizer:
    """Character-level tokenizer for expressions."""

    def __init__(self, text: str):
        self.text = text.strip()
        self.pos = 0

    def _peek(self) -> str:
        return self.text[self.pos] if self.pos < len(self.text) else ""

    def _advance(self, n: int = 1):
        self.pos += n

    def tokenize(self) -> List[str]:
        tokens: List[str] = []
        while self.pos < len(self.text):
            c = self._peek()
            if c.isspace():
                self._advance()
                continue
            if c == '"':
                self._advance()
                buf = []
                while self.pos < len(self.text):
                    c = self._peek()
                    if c == "\\" and self.pos + 1 < len(self.text):
                        buf.append(self.text[self.pos + 1])
                        self._advance(2)
                    elif c == '"':
                        self._advance()
                        break
                    else:
                        buf.append(c)
                        self._advance()
                tokens.append('"' + "".join(buf) + '"')
                continue
            if c == "[":
                depth = 1
                start = self.pos
                self._advance()
                while self.pos < len(self.text) and depth > 0:
                    if self.text[self.pos] == "[":
                        depth += 1
                    elif self.text[self.pos] == "]":
                        depth -= 1
                    elif self.text[self.pos] == '"':
                        self._advance()
                        while self.pos < len(self.text) and self.text[self.pos] != '"':
                            if self.text[self.pos] == "\\":
                                self._advance()
                            self._advance()
                    self._advance()
                tokens.append(self.text[start : self.pos])
                continue
            if c == ",":
                tokens.append(",")
                self._advance()
                continue
            if c.isdigit() or (c == "-" and self.pos + 1 < len(self.text) and self.text[self.pos + 1].isdigit()):
                m = re.match(r"-?\d+\.?\d*", self.text[self.pos :])
                if m:
                    tokens.append(m.group())
                    self._advance(len(m.group()))
                    continue
            # word
            start = self.pos
            while (
                self.pos < len(self.text)
                and not self.text[self.pos].isspace()
                and self.text[self.pos] not in ",[]"
            ):
                # allow # in names like E#
                self._advance()
            word = self.text[start : self.pos]
            if word:
                tokens.append(word)
        return self._merge_phrases(tokens)

    def _merge_phrases(self, tokens: List[str]) -> List[str]:
        merged: List[str] = []
        i = 0
        while i < len(tokens):
            if tokens[i].startswith('"') or tokens[i].startswith("[") or re.match(r"-?\d", tokens[i]):
                merged.append(tokens[i])
                i += 1
                continue
            found = False
            for phrase in PHRASE_OPS + [u[0] for u in UNARY_OPS]:
                parts = phrase.split()
                if i + len(parts) <= len(tokens):
                    chunk = [t.lower() for t in tokens[i : i + len(parts)]]
                    if chunk == parts:
                        merged.append(f"@{phrase}")
                        i += len(parts)
                        found = True
                        break
            if not found:
                merged.append(tokens[i])
                i += 1
        return merged


class ExpressionParser:
    def __init__(self, tokens: List[str], pos: int = 0):
        self.tokens = tokens
        self.pos = pos

    @classmethod
    def from_text(cls, text: str) -> "ExpressionParser":
        tok = ExprTokenizer(text).tokenize()
        return cls(tok)

    def parse(self) -> Expr:
        node = self._parse_logical_or()
        if self.pos < len(self.tokens):
            raise SyntaxError(
                f"Unexpected token '{self.tokens[self.pos]}' at position {self.pos} "
                f"in '{' '.join(self.tokens)}'"
            )
        return node

    def _parse_logical_or(self) -> Expr:
        left = self._parse_logical_and()
        while self.pos < len(self.tokens) and self.tokens[self.pos] == "or":
            self.pos += 1
            right = self._parse_logical_and()
            left = BinOp(op="or", left=left, right=right)
        return left

    def _parse_logical_and(self) -> Expr:
        left = self._parse_comparison()
        while self.pos < len(self.tokens) and self.tokens[self.pos] == "and":
            self.pos += 1
            right = self._parse_comparison()
            left = BinOp(op="and", left=left, right=right)
        return left

    def _parse_comparison(self) -> Expr:
        left = self._parse_additive()
        comp_ops = [
            "is greater than or equal to",
            "is less than or equal to",
            "is greater than",
            "is less than",
            "is not",
            "contains",
            "equals",
        ]
        while self.pos < len(self.tokens):
            op = self._match_comp_op(comp_ops)
            if not op:
                break
            right = self._parse_additive()
            left = BinOp(op=op, left=left, right=right)
        return left

    def _match_comp_op(self, ops: List[str]) -> Optional[str]:
        for op in ops:
            tok = f"@{op}"
            if self.pos < len(self.tokens) and self.tokens[self.pos] == tok:
                self.pos += 1
                return op
        return None

    def _parse_additive(self) -> Expr:
        left = self._parse_multiplicative()
        while self.pos < len(self.tokens):
            op = None
            if self._at("@plus"):
                op = "+"
                self.pos += 1
            elif self._at("@minus"):
                op = "-"
                self.pos += 1
            elif self._at("@joined with"):
                op = "join"
                self.pos += 1
            else:
                break
            right = self._parse_multiplicative()
            left = BinOp(op=op, left=left, right=right)
        return left

    def _parse_multiplicative(self) -> Expr:
        left = self._parse_power()
        while self.pos < len(self.tokens):
            op = None
            if self._at("@times"):
                op = "*"
                self.pos += 1
            elif self._at("@divided by"):
                op = "/"
                self.pos += 1
            elif self._at("@modulo"):
                op = "%"
                self.pos += 1
            else:
                break
            right = self._parse_power()
            left = BinOp(op=op, left=left, right=right)
        return left

    def _parse_power(self) -> Expr:
        left = self._parse_unary()
        if self._at("@to the power of"):
            self.pos += 1
            right = self._parse_power()
            left = BinOp(op="pow", left=left, right=right)
        return left

    def _parse_unary(self) -> Expr:
        if self._at("not"):
            self.pos += 1
            operand = self._parse_unary()
            return UnaryOp(op="not", operand=operand)
        for phrase, op in UNARY_OPS:
            if self._at(f"@{phrase}"):
                self.pos += 1
                operand = self._parse_unary()
                return UnaryOp(op=op, operand=operand)
        return self._parse_postfix()

    def _parse_postfix(self) -> Expr:
        node = self._parse_primary()
        if self.pos < len(self.tokens) and self.tokens[self.pos] == "is" and (
            self.pos + 1 < len(self.tokens) and self.tokens[self.pos + 1] == "empty"
        ):
            self.pos += 2
            node = UnaryOp(op="empty", operand=node)
        if self.pos < len(self.tokens) and self.tokens[self.pos] == "from":
            self.pos += 1
            start = self._parse_primary()
            if not (self.pos < len(self.tokens) and self.tokens[self.pos] == "to"):
                raise SyntaxError("Expected 'to' in slice expression")
            self.pos += 1
            end = self._parse_primary()
            node = SliceExpr(source=node, start=start, end=end)
        return node

    def _parse_primary(self) -> Expr:
        if self.pos >= len(self.tokens):
            raise SyntaxError("Unexpected end of expression")

        tok = self.tokens[self.pos]

        if tok.startswith('"'):
            self.pos += 1
            return TextLit(tok[1:-1])

        if re.match(r"-?\d", tok):
            self.pos += 1
            if "." in tok:
                return NumberLit(float(tok))
            return NumberLit(int(tok))

        if tok.startswith("["):
            self.pos += 1
            inner = tok[1:-1].strip()
            elements = []
            if inner:
                for part in _split_list(inner):
                    elements.append(ExpressionParser.from_text(part).parse())
            return ListLit(elements)

        if tok.lower() == "true":
            self.pos += 1
            return TruthLit(True)
        if tok.lower() == "false":
            self.pos += 1
            return TruthLit(False)
        if tok.lower() in ("nothing", "null"):
            self.pos += 1
            return NothingLit()

        if tok == "call":
            self.pos += 1
            name = self._expect_word()
            if not (self.pos < len(self.tokens) and self.tokens[self.pos] == "with"):
                raise SyntaxError("Expected 'with' after call")
            self.pos += 1
            args = self._parse_arg_list()
            return CallExpr(name=name, args=args)

        if tok == "item":
            self.pos += 1
            index = self._parse_additive()
            if not (self.pos < len(self.tokens) and self.tokens[self.pos] == "of"):
                raise SyntaxError("Expected 'of' after item index")
            self.pos += 1
            coll = self._parse_primary()
            return IndexExpr(collection=coll, index=index)

        if tok == "key":
            self.pos += 1
            if self.pos >= len(self.tokens):
                raise SyntaxError("Expected key name after 'key'")
            key_tok = self.tokens[self.pos]
            if key_tok.startswith('"'):
                key_name = key_tok[1:-1]
                self.pos += 1
            else:
                key_name = key_tok
                self.pos += 1
            if not (
                self.pos + 1 < len(self.tokens)
                and self.tokens[self.pos] == "is"
                and self.tokens[self.pos + 1] == "pressed"
            ):
                raise SyntaxError('Expected "is pressed" after key name')
            self.pos += 2
            return KeyPressed(key=key_name)

        # variable
        self.pos += 1
        return Var(name=tok)

    def _parse_arg_list(self) -> List[Expr]:
        args: List[Expr] = []
        while self.pos < len(self.tokens):
            if self._is_comp_or_additive_boundary():
                break
            arg_parser = self._subparser_until_and()
            args.append(arg_parser.parse())
            if self.pos < len(self.tokens) and self.tokens[self.pos] == "and":
                self.pos += 1
            else:
                break
        return args

    def _subparser_until_and(self) -> "ExpressionParser":
        end = self.pos
        depth = 0
        while end < len(self.tokens):
            t = self.tokens[end]
            if t.startswith("@"):
                # operator at depth 0 might belong to outer expr — stop for call args
                if depth == 0 and t in (
                    "@equals", "@is not", "@is greater than", "@is less than",
                    "@plus", "@minus", "@joined with",
                ):
                    # only break if we already consumed something
                    if end > self.pos:
                        break
            if t == "and" and depth == 0 and end > self.pos:
                break
            if t in ("with",) and depth == 0 and end > self.pos:
                break
            end += 1
        sub_tokens = self.tokens[self.pos:end]
        sub = ExpressionParser(sub_tokens, 0)
        self.pos = end
        return sub

    def _is_comp_or_additive_boundary(self) -> bool:
        if self.pos >= len(self.tokens):
            return True
        t = self.tokens[self.pos]
        return t.startswith("@") and t not in ("@plus", "@minus", "@times", "@divided by", "@modulo", "@to the power of", "@joined with")

    def _expect_word(self) -> str:
        if self.pos >= len(self.tokens):
            raise SyntaxError("Expected identifier")
        tok = self.tokens[self.pos]
        if tok.startswith(('"', "[", "@")) or re.match(r"-?\d", tok):
            raise SyntaxError(f"Expected identifier, got {tok}")
        self.pos += 1
        return tok

    def _at(self, tok: str) -> bool:
        return self.pos < len(self.tokens) and self.tokens[self.pos] == tok


def _split_list(inner: str) -> List[str]:
    items = []
    current: List[str] = []
    depth = 0
    in_str = False
    i = 0
    while i < len(inner):
        c = inner[i]
        if c == '"' and (i == 0 or inner[i - 1] != "\\"):
            in_str = not in_str
            current.append(c)
        elif not in_str:
            if c == "[":
                depth += 1
                current.append(c)
            elif c == "]":
                depth -= 1
                current.append(c)
            elif c == "," and depth == 0:
                items.append("".join(current).strip())
                current = []
                i += 1
                continue
            else:
                current.append(c)
        else:
            current.append(c)
        i += 1
    if current:
        items.append("".join(current).strip())
    return items


def parse_expression(text: str) -> Expr:
    return ExpressionParser.from_text(text).parse()
