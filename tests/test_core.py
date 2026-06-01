"""Core language tests for E#."""
import unittest

from esharp.expr_parser import parse_expression
from esharp.interpreter import Interpreter
from esharp.parser import parse_source


class TestExpressions(unittest.TestCase):
    def test_math_precedence(self):
        node = parse_expression("3 plus 4 times 2")
        from esharp.interpreter import Interpreter, Environment
        val = Interpreter().eval_expr(node, Environment())
        self.assertEqual(val, 11)

    def test_join(self):
        from esharp.interpreter import Environment
        node = parse_expression('"a" joined with "b"')
        val = Interpreter().eval_expr(node, Environment())
        self.assertEqual(val, "ab")


class TestInterpreter(unittest.TestCase):
    def run_snippet(self, code: str) -> Interpreter:
        prog = parse_source(code)
        interp = Interpreter()
        interp.run(prog)
        return interp

    def test_variables(self):
        i = self.run_snippet("""
create number x as 5
add 3 to x
display x
""")
        self.assertEqual(i.global_env.get("x"), 8)

    def test_function(self):
        i = self.run_snippet("""
define function double taking n
    give back n times 2
end function
create number r as call double with 7
""")
        self.assertEqual(i.global_env.get("r"), 14)

    def test_if(self):
        i = self.run_snippet("""
create number x as 3
if x is less than 5 then
    set x to 99
end if
""")
        self.assertEqual(i.global_env.get("x"), 99)

    def test_logical_and(self):
        i = self.run_snippet("""
create number x as 3
create number y as 10
if x is less than 5 and y is greater than 5 then
    set x to 42
end if
""")
        self.assertEqual(i.global_env.get("x"), 42)

    def test_contains(self):
        from esharp.interpreter import Environment
        node = parse_expression('"hello" contains "ell"')
        val = Interpreter().eval_expr(node, Environment())
        self.assertTrue(val)

    def test_is_empty(self):
        from esharp.interpreter import Environment
        env = Environment()
        env.define("items", [], "list")
        node = parse_expression("items is empty")
        val = Interpreter().eval_expr(node, env)
        self.assertTrue(val)

    def test_repeat_until(self):
        i = self.run_snippet("""
create number n as 0
repeat until n equals 3
    add 1 to n
end repeat
""")
        self.assertEqual(i.global_env.get("n"), 3)

    def test_show_synonym(self):
        i = self.run_snippet('show "ok"')
        self.assertIsNotNone(i)

    def test_hash_in_variable_names(self):
        i = self.run_snippet("""
create text E# as "GG"
create text C# as "BG"
display E#, C#
""")
        self.assertEqual(i.global_env.get("E#"), "GG")
        self.assertEqual(i.global_env.get("C#"), "BG")

    def test_display_comma_chain(self):
        import io
        import sys
        from esharp import run

        buf = io.StringIO()
        sys.stdout = buf
        try:
            run('display "EG", "EG2"')
        finally:
            sys.stdout = sys.__stdout__
        self.assertEqual(buf.getvalue(), "EGEG2\n")

    def test_display_space_in_quotes(self):
        import io
        import sys
        from esharp import run

        buf = io.StringIO()
        sys.stdout = buf
        try:
            run('display "GG", " ", "BG"')
        finally:
            sys.stdout = sys.__stdout__
        self.assertEqual(buf.getvalue(), "GG BG\n")

    def test_end_line(self):
        import io
        import sys
        from esharp import run

        buf = io.StringIO()
        sys.stdout = buf
        try:
            run('display "a"\nend line\ndisplay "b"')
        finally:
            sys.stdout = sys.__stdout__
        self.assertEqual(buf.getvalue(), "a\n\nb\n")

    def test_camelcase_variable_statements(self):
        i = self.run_snippet("""
create number snakeX as 10
add 5 to snakeX
subtract 2 from snakeX
""")
        self.assertEqual(i.global_env.get("snakeX"), 13)

    def test_ask_preserves_variable_case(self):
        import io
        import sys
        from unittest.mock import patch
        from esharp import run

        buf = io.StringIO()
        sys.stdout = buf
        try:
            with patch("builtins.input", return_value="4"):
                run('ask "Num? " and store in numText\ndisplay numText')
        finally:
            sys.stdout = sys.__stdout__
        self.assertEqual(buf.getvalue(), "4\n")

    def test_endline_alias(self):
        import io
        import sys
        from esharp import run

        buf = io.StringIO()
        sys.stdout = buf
        try:
            run('display "a"\nendline\ndisplay "b"')
        finally:
            sys.stdout = sys.__stdout__
        self.assertEqual(buf.getvalue(), "a\n\nb\n")


if __name__ == "__main__":
    unittest.main()
