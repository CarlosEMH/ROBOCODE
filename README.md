# ROBOCODE — MiniBot Compiler

ROBOCODE is an educational compiler project built around **MiniBot**, a small imperative language whose robot commands control a logical robot state. A Tkinter game displays that state in a graphical 2D grid puzzle.

![ROBOCODE game preview](docs/game-preview.png)

This version contains the complete compiler pipeline and a graphical game:

1. **Lexer:** converts source text into tokens and reports invalid characters or unterminated comments with line and column information.
2. **Parser:** validates syntax using recursive descent and creates an Abstract Syntax Tree (AST).
3. **Semantic analyzer:** checks declarations, lexical scopes, variable usage, expression types, assignments, and Boolean control-flow conditions.
4. **TAC code generator:** translates a semantically valid AST into Three-Address Code, including arithmetic, Boolean expressions, branches, loops, output, and robot commands.
5. **TAC interpreter:** parses `.tac` files, executes arithmetic and control flow, captures `print` output, and updates a logical robot position and direction.
6. **Tkinter game:** provides a MiniBot editor, three grid levels, robot rendering and animation, collision checks, an execution console, and generated TAC viewing.

The interpreter remains independent of the graphical interface. The game uses its recorded robot-action events to animate the same execution and to enforce level-specific walls and boundaries.

## Requirements

- Python 3.9 or newer
- No third-party dependencies

## Project structure

```text
robocode_starter/
├── compiler/
│   ├── __init__.py
│   ├── tokens.py
│   ├── lexer.py
│   ├── ast_nodes.py
│   ├── parser.py
│   ├── semantic.py
│   ├── tac.py
│   ├── codegen.py
│   └── vm.py
├── game/
│   ├── __init__.py
│   ├── controller.py
│   ├── levels.py
│   ├── window.py
│   └── world.py
├── tests/
│   ├── test_lexer_parser.py
│   ├── test_semantic.py
│   ├── test_codegen.py
│   ├── test_tac_examples.py
│   ├── test_vm.py
│   └── test_vm_integration.py
├── examples/
│   ├── level_01.src
│   ├── levels/
│   ├── semantic_errors/
│   └── tac/
├── docs/
│   ├── language-spec.md
│   ├── tac-spec.md
│   ├── interpreter-spec.md
│   ├── game-guide.md
│   └── game-preview.png
├── output/
├── run_frontend.py
├── compile_minibot.py
├── run_tac.py
├── play_robocode.py
└── run_game.bat
```

## Launch the graphical game

From the project root, run:

```bash
python play_robocode.py
```

On Windows, you can also double-click `run_game.bat`.

The window includes three playable levels, a syntax-colored MiniBot editor, a 9 × 9 grid, a robot with direction and movement trail, collision detection, and Compile / Run / Step / Reset controls. `F5` runs or pauses, `F6` advances one robot action, and `Ctrl+Enter` compiles. See [docs/game-guide.md](docs/game-guide.md) for the full interface and execution guide.

The game uses Tkinter from the Python standard library. No third-party Python packages are required. On some Linux systems, install the OS package `python3-tk` if Tkinter is not present.

## Run all tests

From the project root:

```bash
python -m unittest discover -s tests -v
```

The current suite contains 91 automated tests covering lexical analysis, parsing, semantic checks, TAC generation, TAC parsing and execution, robot state updates, end-to-end compiler/runtime integration, and headless game-level validation. It also includes the rubric-aligned 12-program corpus (4 basic, 4 control-flow, 2 semantic-error, and 2 integration programs) under `tests/programs/`; see [docs/test-plan.md](docs/test-plan.md).

## Compile a MiniBot program

Compile the included robot level:

```bash
python compile_minibot.py examples/level_01.src
```

By default, the compiler writes `output/level_01.tac`. Choose a different output path with `-o`:

```bash
python compile_minibot.py examples/tac/arithmetic.src -o output/arithmetic.tac
```

Print the token stream in addition to the compilation summary and generated TAC:

```bash
python compile_minibot.py examples/level_01.src --tokens
```

## Run a compiled TAC program

After compiling a source file, execute the generated `.tac` file:

```bash
python run_tac.py output/level_01.tac
```

Show each robot action and the resulting coordinates:

```bash
python run_tac.py output/level_01.tac --trace
```

You can also set a custom starting position and heading:

```bash
python run_tac.py output/level_01.tac --x 2 --y 5 --direction EAST
```

The interpreter captures `print` statements, reports the final robot state, and stops programs that exceed the instruction limit. Integer division truncates toward zero. Variables begin uninitialized and produce a runtime error if read before assignment. The default robot starts at `(0, 0)` facing north; `x` increases east and `y` increases south.

If the source contains a lexical, syntax, or semantic error, compilation stops and the diagnostic is printed. No TAC output is generated for an invalid program.

## Inspect the frontend only

The earlier frontend-only runner is still available:

```bash
python run_frontend.py examples/level_01.src
python run_frontend.py examples/level_01.src --tokens
```

## MiniBot syntax currently supported

- Declarations: `int name;`, `bool name;`
- Assignments: `name = expression;`
- Integer and Boolean literals: `12`, `true`, `false`
- Arithmetic: `+`, `-`, `*`, `/`
- Comparisons: `<`, `<=`, `>`, `>=`, `==`, `!=`
- Logic: `&&`, `||`, `!`
- Control flow: `if (...) { ... }`, optional `else { ... }`, and `while (...) { ... }`
- Output: `print(expression);`
- Robot commands: `move();`, `turn_left();`, `turn_right();`
- Comments: `// line comment` and `/* block comment */`

Robot commands are recognized by the parser, accepted by semantic analysis, emitted as TAC opcodes, and executed by the interpreter as changes to the logical robot state. The graphical game renders and animates those state changes on the selected level.

## Semantic rules

- A variable must be declared before it is used.
- An identifier cannot be declared twice in the same scope.
- Nested blocks create scopes. An inner scope may shadow an outer variable; the inner declaration is visible only inside its block.
- Assignments require the expression type to match the declared variable type.
- `+`, `-`, `*`, and `/` require two integers and produce an integer.
- `<`, `<=`, `>`, and `>=` require two integers and produce a Boolean.
- `&&` and `||` require two Booleans and produce a Boolean.
- `!` requires a Boolean and produces a Boolean; unary `-` requires an integer and produces an integer.
- `==` and `!=` require operands of the same type and produce a Boolean.
- `if` and `while` conditions must be Boolean.
- `print` accepts either an integer or a Boolean expression.

The analyzer checks declaration and type correctness, but does not perform definite-assignment analysis. The interpreter therefore reports a runtime error if a declared variable is read before it receives a value.

## TAC instruction set

The generator emits these instruction forms:

| Instruction | Purpose |
|---|---|
| `DECLARE x : int` / `DECLARE x : bool` | Declare storage |
| `x = value` | Copy a value |
| `t1 = a + b` | Binary arithmetic or comparison |
| `t1 = !a` / `t1 = -a` | Unary operation |
| `IF_TRUE value GOTO L1` | Conditional branch |
| `IF_FALSE value GOTO L1` | Conditional branch |
| `GOTO L1` / `L1:` | Unconditional jump and label |
| `PRINT value` | Output |
| `MOVE`, `TURN_LEFT`, `TURN_RIGHT` | Robot actions |

Logical `&&` and `||` use branches to preserve short-circuit evaluation. Variables declared in nested scopes receive unique TAC storage names when shadowing occurs. See [docs/tac-spec.md](docs/tac-spec.md) for the complete instruction specification and worked examples.

## Frontend and compiler API

```python
from pathlib import Path
from compiler import tokenize, parse, analyze, generate_tac

source = Path("examples/level_01.src").read_text(encoding="utf-8")
tokens = tokenize(source)
ast_root = parse(tokens)
semantic_result = analyze(ast_root)  # Must succeed before code generation.
tac_program = generate_tac(ast_root)
tac_program.write("output/level_01.tac")

print(tac_program.render())
print(semantic_result.global_symbols)
```

`generate_tac()` returns a `TACProgram` containing structured instructions. `render()` returns the text representation and `write()` saves it to a file.

To execute a TAC file from Python:

```python
from pathlib import Path
from compiler import TACInterpreter

result = TACInterpreter().run(Path("output/level_01.tac"))
print(result.output)
print(result.robot.x, result.robot.y, result.robot.direction)
```

The result also includes final variables, temporaries, the instruction count, and a sequence of `RobotEvent` snapshots. `TACInterpreter` accepts optional callbacks for robot actions and instruction tracing.

## Tests and expected outputs

The `tests/` directory contains unit tests for each compiler stage and the required 12-program corpus under `tests/programs/`. The `.expected.tac` files are golden outputs; tests compare generated TAC against them to catch unintended changes in the code generator. Integration cases also compare VM output and final robot state. See [docs/test-plan.md](docs/test-plan.md).

Included examples:

- `examples/level_01.src`: robot movement with two `while` loops and `print`.
- `examples/tac/arithmetic.src`: arithmetic precedence and output.
- `examples/tac/control_flow.src`: logical conditions, a loop, `if/else`, and robot commands.
- `examples/semantic_errors/`: intentionally invalid programs for semantic diagnostics.

## Current limitations

- The current Step control advances one recorded robot action in the visual replay. The TAC program is evaluated by the interpreter before the replay begins; true instruction-by-instruction suspension of the VM is not implemented yet.
- The game currently includes three fixed 9 × 9 levels. There is no custom level editor yet.
- No optimizations, SSA, register allocation, object-oriented features, exceptions, or floating-point arithmetic are implemented.
- Variables must be declared separately from assignments (no initializer in a declaration yet).
- `if` and `while` bodies must use braces; robot commands take no arguments.
- The lexer, parser, and semantic analyzer stop at the first error; error recovery and multiple diagnostics are not implemented.
- Definite-assignment checks are not implemented in the semantic analyzer; the interpreter catches reads before assignment at runtime.
- Integer division truncates toward zero, and division by zero is a runtime error.

## Development roadmap

1. Lexer, parser, semantic analyzer, and TAC generation — completed.
2. TAC interpreter with variable storage, arithmetic, jumps, output, and robot action events — completed.
3. Tkinter game window, grid, robot animation, three levels, collision checks, and execution controls — completed.
4. Rubric-aligned 12-program test corpus and golden outputs — completed.
5. Remaining project work: finalize the English language specification, compiler flow diagram, presentation, repository metadata, and release tag.
