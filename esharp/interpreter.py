"""Tree-walking interpreter for E#."""
from typing import Any, Callable, Dict, List, Optional

from esharp import ast
import math

from esharp.graphics import GraphicsEngine, normalize_key_name
from esharp.graphics3d import Graphics3DEngine


class ReturnSignal(Exception):
    def __init__(self, value: Any):
        self.value = value


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass


class ESharpRuntimeError(Exception):
    pass


class Environment:
    def __init__(self, parent: Optional["Environment"] = None):
        self.parent = parent
        self.vars: Dict[str, Any] = {}
        self.types: Dict[str, str] = {}

    def get(self, name: str) -> Any:
        if name in self.vars:
            return self.vars[name]
        if self.parent:
            return self.parent.get(name)
        raise ESharpRuntimeError(f"Undefined variable: {name}")

    def set(self, name: str, value: Any, type_name: Optional[str] = None):
        if name in self.vars:
            self.vars[name] = value
            if type_name:
                self.types[name] = type_name
            return
        if self.parent and name in self.parent.vars:
            self.parent.set(name, value, type_name)
            return
        self.vars[name] = value
        if type_name:
            self.types[name] = type_name

    def define(self, name: str, value: Any, type_name: str):
        if name in self.vars:
            raise ESharpRuntimeError(f"Variable already defined: {name}")
        self.vars[name] = value
        self.types[name] = type_name


class Function:
    def __init__(self, name: str, params: List[str], body: List[ast.Stmt], closure: Environment):
        self.name = name
        self.params = params
        self.body = body
        self.closure = closure


class Interpreter:
    def __init__(self):
        self.global_env = Environment()
        self.functions: Dict[str, Function] = {}
        self.graphics = GraphicsEngine()
        self.graphics3d = Graphics3DEngine()
        self.use_3d = False
        self._in_game_loop = False
        self._key_handler_stmts: List[ast.OnKey] = []

    def _gfx(self):
        return self.graphics3d if self.use_3d else self.graphics

    def run(self, program: ast.Program):
        for stmt in program.statements:
            self.execute(stmt, self.global_env)

    def execute(self, stmt: ast.Stmt, env: Environment) -> Any:
        if isinstance(stmt, ast.Create):
            val = self.eval_expr(stmt.value, env)
            val = self._coerce_type(stmt.type_name, val)
            env.define(stmt.name, val, stmt.type_name)
            return val

        if isinstance(stmt, ast.Set):
            val = self.eval_expr(stmt.value, env)
            env.set(stmt.name, val)
            return val

        if isinstance(stmt, ast.AddTo):
            val = self.eval_expr(stmt.value, env)
            current = env.get(stmt.name)
            if isinstance(current, list):
                current.append(val)
                env.set(stmt.name, current)
            else:
                env.set(stmt.name, current + val)
            return val

        if isinstance(stmt, ast.SubtractFrom):
            val = self.eval_expr(stmt.value, env)
            env.set(stmt.name, env.get(stmt.name) - val)

        if isinstance(stmt, ast.MultiplyBy):
            val = self.eval_expr(stmt.value, env)
            env.set(stmt.name, env.get(stmt.name) * val)

        if isinstance(stmt, ast.DivideBy):
            val = self.eval_expr(stmt.value, env)
            env.set(stmt.name, env.get(stmt.name) / val)

        if isinstance(stmt, ast.DivideLiteral):
            left = self.eval_expr(stmt.left, env)
            right = self.eval_expr(stmt.right, env)
            if right == 0:
                raise ZeroDivisionError("division by zero")
            _ = left / right

        if isinstance(stmt, ast.Display):
            val = self.eval_expr(stmt.value, env)
            print(val)
            return val

        if isinstance(stmt, ast.DisplayBoth):
            parts = [str(self.eval_expr(expr, env)) for expr in stmt.values]
            print("".join(parts))
            return parts

        if isinstance(stmt, ast.EndLine):
            print()
            return None

        if isinstance(stmt, ast.Ask):
            prompt = self.eval_expr(stmt.prompt, env)
            result = input(str(prompt))
            env.set(stmt.var_name, result)
            return result

        if isinstance(stmt, ast.If):
            for cond, body in stmt.branches:
                if self._truthy(self.eval_expr(cond, env)):
                    return self._run_block(body, env)
            if stmt.else_body:
                return self._run_block(stmt.else_body, env)

        if isinstance(stmt, ast.RepeatCount):
            n = int(self.eval_expr(stmt.count, env))
            for _ in range(n):
                try:
                    self._run_block(stmt.body, env)
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break

        if isinstance(stmt, ast.RepeatWhile):
            while self._truthy(self.eval_expr(stmt.condition, env)):
                try:
                    self._run_block(stmt.body, env)
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break

        if isinstance(stmt, ast.ForEach):
            collection = self.eval_expr(stmt.collection, env)
            if not isinstance(collection, list):
                raise ESharpRuntimeError("for each requires a list")
            for item in collection:
                env.set(stmt.item_name, item)
                try:
                    self._run_block(stmt.body, env)
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break

        if isinstance(stmt, ast.Continue):
            raise ContinueSignal()

        if isinstance(stmt, ast.Break):
            raise BreakSignal()

        if isinstance(stmt, ast.FunctionDef):
            self.functions[stmt.name] = Function(
                stmt.name, stmt.params, stmt.body, env
            )

        if isinstance(stmt, ast.Call):
            self._call_function(stmt.name, stmt.args, env)

        if isinstance(stmt, ast.Return):
            val = None
            if stmt.value is not None:
                val = self.eval_expr(stmt.value, env)
            raise ReturnSignal(val)

        if isinstance(stmt, ast.ListRemove):
            val = self.eval_expr(stmt.value, env)
            lst = env.get(stmt.name)
            if val in lst:
                lst.remove(val)
            env.set(stmt.name, lst)

        if isinstance(stmt, ast.TryCatch):
            try:
                self._run_block(stmt.try_body, env)
            except Exception as e:
                err_env = Environment(parent=env)
                err_env.set(stmt.error_var, str(e))
                self._run_block(stmt.catch_body, err_env)

        # Graphics
        if isinstance(stmt, ast.Open3dWindow):
            self.use_3d = True
            title = self.eval_expr(stmt.title, env)
            w = self.eval_expr(stmt.width, env)
            h = self.eval_expr(stmt.height, env)
            self.graphics3d.open_window(title, w, h)

        if isinstance(stmt, ast.Set3dCamera):
            self.graphics3d.set_camera(
                float(self.eval_expr(stmt.x, env)),
                float(self.eval_expr(stmt.y, env)),
                float(self.eval_expr(stmt.z, env)),
                float(self.eval_expr(stmt.yaw, env)),
            )

        if isinstance(stmt, ast.DrawCube3d):
            self.graphics3d.draw_cube(
                float(self.eval_expr(stmt.x, env)),
                float(self.eval_expr(stmt.y, env)),
                float(self.eval_expr(stmt.z, env)),
                float(self.eval_expr(stmt.size, env)),
                str(self.eval_expr(stmt.color, env)),
            )

        if isinstance(stmt, ast.DrawFloor3d):
            self.graphics3d.draw_floor(
                float(self.eval_expr(stmt.size, env)),
                str(self.eval_expr(stmt.color, env)),
            )

        if isinstance(stmt, ast.OpenWindow):
            self.use_3d = False
            title = self.eval_expr(stmt.title, env)
            w = self.eval_expr(stmt.width, env)
            h = self.eval_expr(stmt.height, env)
            self.graphics.open_window(title, w, h)

        if isinstance(stmt, ast.CloseWindow):
            if self.use_3d:
                self.graphics3d.close_window()
            else:
                self.graphics.close_window()
            self.use_3d = False

        if isinstance(stmt, ast.SetBackground):
            self.graphics.set_background(str(self.eval_expr(stmt.color, env)))

        if isinstance(stmt, ast.DrawCircle):
            self.graphics.draw_circle(
                float(self.eval_expr(stmt.x, env)),
                float(self.eval_expr(stmt.y, env)),
                float(self.eval_expr(stmt.radius, env)),
                str(self.eval_expr(stmt.color, env)),
            )

        if isinstance(stmt, ast.DrawRectangle):
            self.graphics.draw_rectangle(
                float(self.eval_expr(stmt.x, env)),
                float(self.eval_expr(stmt.y, env)),
                float(self.eval_expr(stmt.width, env)),
                float(self.eval_expr(stmt.height, env)),
                str(self.eval_expr(stmt.color, env)),
            )

        if isinstance(stmt, ast.DrawLine):
            self.graphics.draw_line(
                float(self.eval_expr(stmt.x1, env)),
                float(self.eval_expr(stmt.y1, env)),
                float(self.eval_expr(stmt.x2, env)),
                float(self.eval_expr(stmt.y2, env)),
                str(self.eval_expr(stmt.color, env)),
            )

        if isinstance(stmt, ast.DrawText):
            text = self.eval_expr(stmt.text, env)
            x = float(self.eval_expr(stmt.x, env))
            y = float(self.eval_expr(stmt.y, env))
            color = str(self.eval_expr(stmt.color, env))
            size = 24
            if stmt.size:
                size = int(self.eval_expr(stmt.size, env))
            self.graphics.draw_text(str(text), x, y, color, size)

        if isinstance(stmt, ast.LoadImage):
            path = str(self.eval_expr(stmt.path, env))
            self.graphics.load_image(path, stmt.name)

        if isinstance(stmt, ast.DrawSprite):
            self.graphics.draw_sprite(
                stmt.name,
                float(self.eval_expr(stmt.x, env)),
                float(self.eval_expr(stmt.y, env)),
            )

        if isinstance(stmt, ast.RefreshScreen):
            self.graphics.refresh()

        if isinstance(stmt, ast.WaitKey):
            self.graphics.wait_for_key()

        if isinstance(stmt, ast.OnKey):
            key = normalize_key_name(stmt.key)

            def handler(s=stmt, e=env):
                self._run_block(s.body, e)

            self._gfx().register_key_handler(key, handler)

        if isinstance(stmt, ast.GameLoop):
            loop_env = env
            frame_stmts: List[ast.Stmt] = []
            for s in stmt.body:
                if isinstance(s, ast.OnKey):
                    key = normalize_key_name(s.key)

                    def handler(body=s.body, le=loop_env):
                        self._run_block(body, le)

                    self._gfx().register_key_handler(key, handler)
                else:
                    frame_stmts.append(s)

            def frame():
                for s in frame_stmts:
                    try:
                        self.execute(s, loop_env)
                    except ReturnSignal:
                        raise
                    except (BreakSignal, ContinueSignal):
                        raise
                    except Exception as e:
                        print(f"Game error: {e}", flush=True)
                        self._gfx().stop_loop()
                        return

            self._gfx().run_loop(frame)

        if isinstance(stmt, ast.StopGameLoop):
            self._gfx().stop_loop()

        return None

    def _run_block(self, stmts: List[ast.Stmt], env: Environment) -> Any:
        result = None
        for s in stmts:
            result = self.execute(s, env)
        return result

    def _call_function(self, name: str, args: List[ast.Expr], env: Environment) -> Any:
        if name not in self.functions:
            raise ESharpRuntimeError(f"Undefined function: {name}")
        fn = self.functions[name]
        if len(args) != len(fn.params):
            raise ESharpRuntimeError(
                f"Function {name} expects {len(fn.params)} arguments, got {len(args)}"
            )
        call_env = Environment(parent=fn.closure)
        for param, arg_expr in zip(fn.params, args):
            call_env.vars[param] = self.eval_expr(arg_expr, env)
        try:
            self._run_block(fn.body, call_env)
        except ReturnSignal as rs:
            return rs.value
        return None

    def _coerce_type(self, type_name: str, value: Any) -> Any:
        if type_name == "number":
            if isinstance(value, bool):
                return int(value)
            return float(value) if isinstance(value, float) else (
                int(value) if isinstance(value, (int, float)) else float(value)
            )
        if type_name == "text":
            return str(value)
        if type_name == "truth":
            return bool(value)
        if type_name == "list":
            if not isinstance(value, list):
                raise ESharpRuntimeError("Expected a list value")
            return value
        if type_name == "nothing":
            return None
        return value

    def _truthy(self, val: Any) -> bool:
        if val is None:
            return False
        if isinstance(val, (int, float)):
            return val != 0
        if isinstance(val, str):
            return len(val) > 0
        if isinstance(val, list):
            return len(val) > 0
        return bool(val)

    def eval_expr(self, node: ast.Expr, env: Environment) -> Any:
        if isinstance(node, ast.NumberLit):
            return node.value
        if isinstance(node, ast.TextLit):
            return node.value
        if isinstance(node, ast.TruthLit):
            return node.value
        if isinstance(node, ast.NothingLit):
            return None
        if isinstance(node, ast.ListLit):
            return [self.eval_expr(e, env) for e in node.elements]
        if isinstance(node, ast.Var):
            return env.get(node.name)

        if isinstance(node, ast.BinOp):
            left = self.eval_expr(node.left, env)
            right = self.eval_expr(node.right, env)
            op = node.op
            if op == "+":
                return left + right
            if op == "-":
                return left - right
            if op == "*":
                return left * right
            if op == "/":
                if right == 0:
                    raise ZeroDivisionError("division by zero")
                return left / right
            if op == "%":
                return left % right
            if op == "pow":
                return left ** right
            if op == "join":
                return str(left) + str(right)
            if op == "equals":
                return left == right
            if op == "is not":
                return left != right
            if op == "is greater than":
                return left > right
            if op == "is less than":
                return left < right
            if op == "is greater than or equal to":
                return left >= right
            if op == "is less than or equal to":
                return left <= right
            if op == "and":
                return self._truthy(left) and self._truthy(right)
            if op == "or":
                return self._truthy(left) or self._truthy(right)
            if op == "contains":
                if isinstance(left, str):
                    return str(right) in left
                if isinstance(left, list):
                    return right in left
                raise ESharpRuntimeError("contains requires text or list on the left")
            raise ESharpRuntimeError(f"Unknown operator: {op}")

        if isinstance(node, ast.UnaryOp):
            val = self.eval_expr(node.operand, env)
            if node.op == "not":
                return not self._truthy(val)
            if node.op == "empty":
                if isinstance(val, str):
                    return len(val) == 0
                if isinstance(val, list):
                    return len(val) == 0
                if val is None:
                    return True
                return not self._truthy(val)
            if node.op == "len":
                return len(val)
            if node.op == "upper":
                return str(val).upper()
            if node.op == "lower":
                return str(val).lower()
            raise ESharpRuntimeError(f"Unknown unary op: {node.op}")

        if isinstance(node, ast.CallExpr):
            if node.name in ("sin", "cos") and len(node.args) == 1:
                deg = float(self.eval_expr(node.args[0], env))
                rad = math.radians(deg)
                return math.sin(rad) if node.name == "sin" else math.cos(rad)
            return self._call_function(node.name, node.args, env)

        if isinstance(node, ast.IndexExpr):
            coll = self.eval_expr(node.collection, env)
            idx = self.eval_expr(node.index, env)
            return coll[int(idx)]

        if isinstance(node, ast.SliceExpr):
            src = str(self.eval_expr(node.source, env))
            start = int(self.eval_expr(node.start, env))
            end = int(self.eval_expr(node.end, env))
            return src[start:end]

        if isinstance(node, ast.KeyPressed):
            return self._gfx().is_key_pressed(node.key)

        raise ESharpRuntimeError(f"Unknown expression node: {type(node)}")
