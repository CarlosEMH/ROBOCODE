# MiniBot Language Specification

**Project:** ROBOCODE — Grid Adventures  
**Status:** Frozen subset for the current compiler version  
**Source extension:** `.src`  
**Supported value types:** `int`, `bool`

## 1. Language overview

MiniBot is a small, imperative teaching language. A program is a sequence of declarations, assignments, control-flow statements, print statements, and robot commands. The compiler translates MiniBot source code into Three-Address Code (TAC), which is executed by the project interpreter. The graphical game displays the robot actions produced by that execution.

## 2. Lexical conventions

- The language is case-sensitive.
- Identifiers follow `[a-zA-Z_][a-zA-Z0-9_]*`.
- Integer literals follow `[0-9]+` (decimal notation).
- Whitespace separates tokens and is otherwise ignored.
- `//` begins a line comment; `/* ... */` delimits a block comment.
- Tokens retain their source line and column for diagnostics.

### 2.1 Reserved words

`int`, `bool`, `if`, `else`, `while`, `print`, `true`, `false`.

### 2.2 Operators and delimiters

| Group | Symbols |
|---|---|
| Arithmetic | `+`, `-`, `*`, `/` |
| Relational | `<`, `<=`, `>`, `>=` |
| Equality | `==`, `!=` |
| Logical | `&&`, `||`, `!` |
| Assignment | `=` |
| Delimiters | `;`, `,`, `(`, `)`, `{`, `}` |

## 3. Grammar excerpt (EBNF-style)

```text
program          -> statement*
statement        -> declaration
                  | assignment
                  | if_statement
                  | while_statement
                  | robot_command
                  | print_statement
                  | block

declaration      -> type IDENTIFIER ";"
type             -> "int" | "bool"
assignment       -> IDENTIFIER "=" expression ";"
if_statement     -> "if" "(" expression ")" block
                    ("else" block)?
while_statement  -> "while" "(" expression ")" block
robot_command    -> ("move" | "turn_left" | "turn_right") "(" ")" ";"
print_statement  -> "print" "(" expression ")" ";"
block            -> "{" statement* "}"

expression       -> logical_or
logical_or       -> logical_and ("||" logical_and)*
logical_and      -> equality ("&&" equality)*
equality         -> comparison (("==" | "!=") comparison)*
comparison       -> term (("<" | "<=" | ">" | ">=") term)*
term             -> factor (("+" | "-") factor)*
factor           -> unary (("*" | "/") unary)*
unary            -> ("!" | "-") unary | primary
primary          -> INTEGER | "true" | "false" | IDENTIFIER
                  | "(" expression ")"
```

Binary operators at the same precedence level are left-associative. Parentheses override the normal precedence order. The precedence order, from highest to lowest, is unary, multiplicative, additive, relational, equality, logical AND, and logical OR.

## 4. Types and semantic rules

MiniBot has two types only: `int` and `bool`.

| Construct | Required operand type(s) | Result |
|---|---|---|
| Integer literal | — | `int` |
| `true`, `false` | — | `bool` |
| Unary `-x` | `int` | `int` |
| Unary `!x` | `bool` | `bool` |
| `+`, `-`, `*`, `/` | `int`, `int` | `int` |
| `<`, `<=`, `>`, `>=` | `int`, `int` | `bool` |
| `&&`, `||` | `bool`, `bool` | `bool` |
| `==`, `!=` | Same type on both sides | `bool` |

Additional rules:

1. A variable must be declared before it is used.
2. A variable cannot be declared twice in the same lexical scope.
3. Each block creates a nested scope; an inner declaration may shadow an outer declaration.
4. Assignments require the expression type to match the declared variable type.
5. Conditions in `if` and `while` must have type `bool`.
6. `print` accepts either an integer or Boolean expression.
7. Robot commands are parameterless statements and do not produce a value.

## 5. Robot command semantics

| Command | Effect |
|---|---|
| `move();` | Move forward one cell in the current heading. |
| `turn_left();` | Rotate 90 degrees counterclockwise. |
| `turn_right();` | Rotate 90 degrees clockwise. |

The interpreter tracks logical coordinates and heading. The game layer checks the resulting positions against the selected level's boundaries and walls.

## 6. Runtime and limitations

- Integer division truncates toward zero.
- Division by zero is a runtime error.
- Declared variables begin uninitialized; reading them before assignment is a runtime error.
- The interpreter uses an instruction budget (default 100,000 instructions) to stop non-terminating executions.
- The lexer, parser, and semantic analyzer report the first error; recovery and multiple-diagnostic reporting are not implemented.
- Definite-assignment analysis is not implemented in the semantic phase.
- Variable initializers in declarations, floating-point values, arrays, functions, object-oriented features, and advanced optimization are outside the current subset.
