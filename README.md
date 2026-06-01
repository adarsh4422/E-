# E# (E-Sharp)

**E#** is an interpreted programming language that uses **plain English** as its syntax. Programs read like natural sentences, and the runtime includes a built-in **pygame** graphics engine (plus optional 3D via PyOpenGL).

## Requirements

- Python 3.9 or newer
- Dependencies listed in `requirements.txt` (pygame, PyOpenGL)

## Installation

From a clone of this repository:

```bash
pip install -r requirements.txt
```

Optional — install the `esh` command on your PATH:

```bash
pip install .
```

You can also run without installing:

```bash
python esh.py examples/hello.esh
python -m esharp examples/hello.esh
```

## Quick start

```bash
python esh.py examples/hello.esh
python esh.py examples/graphics_demo.esh
python esh.py examples/game.esh
python esh.py examples/pong.esh
python esh.py examples/snake.esh
python esh.py examples/world3d.esh
```

Run a one-liner:

```bash
python esh.py -e "display \"Hello from E#\""
```

## Example program

```esh
create number x as 10
create number y as 20

if x is less than y then
    display "X is smaller"
end if

repeat 5 times
    display x
    add 1 to x
end repeat

define function greet taking name
    display "Hello, " joined with name
end function

call greet with "Alice"
```

## Language features

| Feature | Example |
|---------|---------|
| Types | `number`, `text`, `truth`, `list`, `nothing` |
| Variables | `create number score as 0`, `set score to 100` |
| Math | `3 plus 4 times 2`, `10 divided by 2`, `2 to the power of 8` |
| Logic | `x equals 1 and y equals 2`, `ready or active`, `not done`, `items is empty` |
| Strings | `"Hi" joined with " there"`, `uppercase of name`, `"abc" contains "b"` |
| Conditionals | `if x equals 10 then` … `else if` … `else` … `end if` |
| Loops | `repeat 10 times`, `repeat while`, `repeat until`, `for each item in list` |
| Output | `display`, `show`, or `print` (all equivalent) |
| Functions | `define function f taking a and b` … `give back` … `end function` |
| Lists | `add "x" to items`, `remove "y" from items`, `item 0 of items` |
| Errors | `try` … `catch error as e` … `end try` |
| Comments | `# comment` |
| Graphics | `open window`, `draw circle`, `on key`, `start game loop` |
| 3D | `open 3d window`, `draw cube`, `draw floor`, `set 3d camera`, `call sin with angle` |

## Graphics (pygame)

```esh
open window titled "My App" with width 800 and height 600
set background color to "black"
draw circle at 400, 300 with radius 50 colored "red"
draw rectangle at 100, 100 with width 200 and height 100 colored "blue"
draw text "Score: 10" at 10, 10 colored "white" with size 24
refresh screen
wait for key press
close window
```

Interactive input:

```esh
on key "left" do
    subtract 5 from playerX
end on

start game loop
    draw circle at playerX, playerY with radius 25 colored "lime"
    refresh screen
end game loop
```

## Project layout

```
esh.py              # CLI entry point (also: esh / python -m esharp)
esharp/
  cli.py            # Argument parsing
  lexer.py          # Comments and line tokenization
  parser.py         # Statement parser
  expr_parser.py    # Natural-language expression parser
  ast.py            # AST node types
  interpreter.py    # Tree-walking interpreter
  graphics.py       # Pygame graphics engine
  graphics3d.py     # PyOpenGL 3D helpers
examples/           # Sample programs
tests/              # Unit tests
```

## Tests

```bash
python -m unittest discover -s tests -v
python esh.py examples/test_all.esh
python esh.py examples/test_input.esh
```

`test_all.esh` exercises variables, math, logic, loops, lists, functions, display, and errors (no graphics).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT — see [LICENSE](LICENSE).
