# MiniBot Three-Address Code (TAC) Specification — Draft

## 1. Purpose

The MiniBot compiler translates a semantically valid source program into a linear sequence of Three-Address Code (TAC) instructions. TAC makes expression evaluation and control flow explicit and provides the input format for the next stage: the TAC interpreter.

The generator must be called after lexical, syntax, and semantic analysis have succeeded.

## 2. Operand conventions

- Source variables keep their source names when no shadowing is needed (for example, `steps`).
- A declaration that shadows another variable receives unique storage, such as `steps$1`.
- Temporary values use `t1`, `t2`, `t3`, and so on.
- Control-flow labels use `L1`, `L2`, `L3`, and so on.
- Boolean literals are written as `true` and `false`.
- Integer literals are written in decimal notation.

The generator resets temporary and label numbering for every compilation.

## 3. Instruction set

| Form | Meaning |
|---|---|
| `DECLARE name : int` | Allocate integer variable storage. |
| `DECLARE name : bool` | Allocate Boolean variable storage. |
| `destination = source` | Copy a literal, variable, or temporary. |
| `t = left op right` | Apply a binary arithmetic or comparison operator. |
| `t = op operand` | Apply unary `-` or `!`. |
| `IF_TRUE value GOTO L` | Jump when `value` is true. |
| `IF_FALSE value GOTO L` | Jump when `value` is false. |
| `GOTO L` | Unconditional jump. |
| `L:` | Label target. |
| `PRINT value` | Send a value to program output. |
| `MOVE` | Ask the game runtime to move the robot one cell forward. |
| `TURN_LEFT` | Ask the game runtime to rotate the robot left. |
| `TURN_RIGHT` | Ask the game runtime to rotate the robot right. |

Operators emitted by the binary form are `+`, `-`, `*`, `/`, `<`, `<=`, `>`, `>=`, `==`, and `!=`.

## 4. Expression translation

For an expression such as:

```text
x = 1 + 2 * 3;
```

The AST preserves operator precedence, so multiplication is generated first:

```text
DECLARE x : int
t1 = 2 * 3
t2 = 1 + t1
x = t2
```

Unary operators use a temporary as well:

```text
 t1 = -4
 t2 = !false
```

Logical `&&` and `||` use conditional jumps and labels. This implements short-circuit evaluation: the right-hand side of `&&` is skipped if the left side is false, and the right-hand side of `||` is skipped if the left side is true. When a Boolean expression is assigned to a variable, the generator materializes the result as `true` or `false` in a temporary.

## 5. Control-flow translation

A `while` loop uses a condition label, a body label, and an exit label:

```text
L1:
 t1 = steps < 3
IF_TRUE t1 GOTO L2
GOTO L3
L2:
MOVE
GOTO L1
L3:
```

An `if/else` statement branches to one of two labeled blocks and uses an unconditional jump to skip the `else` block after executing the `then` block.

Nested control-flow statements receive unique labels because the label counter is shared by the complete compilation.

## 6. Scope and storage

The generator maintains a stack of lexical scopes while traversing the AST. Each declaration receives a storage name. If a nested declaration shadows an existing name, a suffix is added (`x$1`, `x$2`, etc.). References resolve to the nearest declaration in the active scope. This preserves the shadowing behavior accepted by semantic analysis.

## 7. Runtime conventions

- Integer division truncates toward zero; division by zero is a runtime error.
- Declared variables begin uninitialized; reading before assignment is a runtime error.
- The interpreter enforces a configurable instruction limit to stop infinite loops.
- Robot coordinates use `x` increasing east and `y` increasing south; the default heading is north.
- `MOVE`, `TURN_LEFT`, and `TURN_RIGHT` update a logical robot state and emit action events. Board collisions and boundaries belong to the graphical game engine.

## 8. Limitations

- TAC execution is provided by the separate interpreter module; it is not machine code.
- There is no optimization, SSA conversion, register allocation, or machine-code emission.
- The current source language has integer and Boolean values only.
- Division behavior and runtime error handling will be defined by the TAC interpreter.
