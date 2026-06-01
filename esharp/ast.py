"""AST node definitions for E#."""
from dataclasses import dataclass, field
from typing import Any, List, Optional, Union


# --- Expressions ---

@dataclass
class NumberLit:
    value: Union[int, float]


@dataclass
class TextLit:
    value: str


@dataclass
class TruthLit:
    value: bool


@dataclass
class NothingLit:
    pass


@dataclass
class ListLit:
    elements: List["Expr"]


@dataclass
class Var:
    name: str


@dataclass
class BinOp:
    op: str
    left: "Expr"
    right: "Expr"


@dataclass
class UnaryOp:
    op: str
    operand: "Expr"


@dataclass
class CallExpr:
    name: str
    args: List["Expr"]


@dataclass
class IndexExpr:
    collection: "Expr"
    index: "Expr"


@dataclass
class SliceExpr:
    source: "Expr"
    start: "Expr"
    end: "Expr"


@dataclass
class KeyPressed:
    key: str


Expr = Union[
    NumberLit, TextLit, TruthLit, NothingLit, ListLit,
    Var, BinOp, UnaryOp, CallExpr, IndexExpr, SliceExpr, KeyPressed,
]


# --- Statements ---

@dataclass
class Create:
    type_name: str
    name: str
    value: Expr


@dataclass
class Set:
    name: str
    value: Expr


@dataclass
class AddTo:
    name: str
    value: Expr


@dataclass
class SubtractFrom:
    name: str
    value: Expr


@dataclass
class MultiplyBy:
    name: str
    value: Expr


@dataclass
class DivideBy:
    name: str
    value: Expr


@dataclass
class DivideLiteral:
    left: Expr
    right: Expr


@dataclass
class Display:
    value: Expr


@dataclass
class DisplayBoth:
    values: List[Expr]


@dataclass
class EndLine:
    pass


@dataclass
class Ask:
    prompt: Expr
    var_name: str


@dataclass
class If:
    branches: List[tuple]  # (condition|None, body) None condition = else
    else_body: Optional[List["Stmt"]] = None


@dataclass
class RepeatCount:
    count: Expr
    body: List["Stmt"]


@dataclass
class RepeatWhile:
    condition: Expr
    body: List["Stmt"]


@dataclass
class ForEach:
    item_name: str
    collection: Expr
    body: List["Stmt"]


@dataclass
class Continue:
    pass


@dataclass
class Break:
    pass


@dataclass
class FunctionDef:
    name: str
    params: List[str]
    body: List["Stmt"]


@dataclass
class Call:
    name: str
    args: List[Expr]


@dataclass
class Return:
    value: Optional[Expr]


@dataclass
class ListAdd:
    name: str
    value: Expr


@dataclass
class ListRemove:
    name: str
    value: Expr


@dataclass
class TryCatch:
    try_body: List["Stmt"]
    error_var: str
    catch_body: List["Stmt"]


# Graphics statements
@dataclass
class OpenWindow:
    title: Expr
    width: Expr
    height: Expr


@dataclass
class CloseWindow:
    pass


@dataclass
class SetBackground:
    color: Expr


@dataclass
class DrawCircle:
    x: Expr
    y: Expr
    radius: Expr
    color: Expr


@dataclass
class DrawRectangle:
    x: Expr
    y: Expr
    width: Expr
    height: Expr
    color: Expr


@dataclass
class DrawLine:
    x1: Expr
    y1: Expr
    x2: Expr
    y2: Expr
    color: Expr


@dataclass
class DrawText:
    text: Expr
    x: Expr
    y: Expr
    color: Expr
    size: Optional[Expr] = None


@dataclass
class LoadImage:
    path: Expr
    name: str


@dataclass
class DrawSprite:
    name: str
    x: Expr
    y: Expr


@dataclass
class RefreshScreen:
    pass


@dataclass
class WaitKey:
    pass


@dataclass
class OnKey:
    key: str
    body: List["Stmt"]


@dataclass
class GameLoop:
    body: List["Stmt"]


@dataclass
class StopGameLoop:
    pass


@dataclass
class Open3dWindow:
    title: Expr
    width: Expr
    height: Expr


@dataclass
class Set3dCamera:
    x: Expr
    y: Expr
    z: Expr
    yaw: Expr


@dataclass
class DrawCube3d:
    x: Expr
    y: Expr
    z: Expr
    size: Expr
    color: Expr


@dataclass
class DrawFloor3d:
    size: Expr
    color: Expr


@dataclass
class Program:
    statements: List["Stmt"]


Stmt = Union[
    Create, Set, AddTo, SubtractFrom, MultiplyBy, DivideBy, DivideLiteral,
    Display, DisplayBoth, EndLine, Ask, If, RepeatCount, RepeatWhile, ForEach,
    Continue, Break, FunctionDef, Call, Return,
    ListAdd, ListRemove, TryCatch,
    OpenWindow, CloseWindow, SetBackground,
    DrawCircle, DrawRectangle, DrawLine, DrawText,
    LoadImage, DrawSprite, RefreshScreen, WaitKey, OnKey, GameLoop, StopGameLoop,
    Open3dWindow, Set3dCamera, DrawCube3d, DrawFloor3d,
]
