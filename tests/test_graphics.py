"""Graphics engine tests for E#."""
import unittest

from esharp.graphics import resolve_color
from esharp.interpreter import Interpreter
from esharp.parser import parse_source


class TestColors(unittest.TestCase):
    def test_named_css_colors(self):
        self.assertEqual(resolve_color("navy"), (0, 0, 128))
        self.assertEqual(resolve_color("lime"), (0, 255, 0))

    def test_hex_color(self):
        self.assertEqual(resolve_color("#ff0000"), (255, 0, 0))


class TestKeyPressed(unittest.TestCase):
    def test_key_pressed_expression(self):
        from esharp.expr_parser import parse_expression
        from esharp.interpreter import Environment, Interpreter

        node = parse_expression('key "w" is pressed')
        interp = Interpreter()
        self.assertFalse(interp.eval_expr(node, Environment()))
        interp.graphics.keys_held.add("w")
        self.assertTrue(interp.eval_expr(node, Environment()))


class TestGraphicsRun(unittest.TestCase):
    def test_game_snippet_parses_colors(self):
        src = """
open window titled "T" with width 100 and height 100
set background color to "navy"
draw circle at 50, 50 with radius 10 colored "lime"
"""
        prog = parse_source(src)
        interp = Interpreter()
        interp.run(prog)
        self.assertIsNotNone(interp.graphics.screen)


if __name__ == "__main__":
    unittest.main()
