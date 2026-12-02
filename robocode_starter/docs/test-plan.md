# ROBOCODE Test Plan and Results

## Required 12-program corpus

The assignment requires at least 12 source programs distributed across four categories. The `tests/programs/` directory provides the following set:

| Category | Program | Main coverage | Expected result |
|---|---|---|---|
| Basic (1/4) | `basic/01_declaration_assignment.src` | Declaration, assignment, print | TAC golden file |
| Basic (2/4) | `basic/02_arithmetic_precedence.src` | Multiplication before addition | TAC golden file |
| Basic (3/4) | `basic/03_parentheses_unary.src` | Parentheses, division, unary minus | TAC golden file |
| Basic (4/4) | `basic/04_boolean_logic.src` | Boolean values, `!`, `&&` | TAC golden file |
| Control flow (1/4) | `control_flow/01_if_true.src` | True `if` branch | TAC golden file |
| Control flow (2/4) | `control_flow/02_if_else.src` | `if/else` false branch | TAC golden file |
| Control flow (3/4) | `control_flow/03_while_counter.src` | `while` repetition | TAC golden file |
| Control flow (4/4) | `control_flow/04_nested_short_circuit.src` | Nested branch, loop, short-circuit logic | TAC golden file |
| Semantic error (1/2) | `semantic_errors/01_undeclared_identifier.src` | Undeclared identifier | Expected semantic diagnostic |
| Semantic error (2/2) | `semantic_errors/02_assignment_type_mismatch.src` | Assignment type mismatch | Expected semantic diagnostic |
| Integration (1/2) | `integration/01_robot_route.src` | Compile, TAC, VM, robot route | TAC + runtime golden files |
| Integration (2/2) | `integration/02_nested_scope_robot.src` | Nested scope, loop, branch, robot | TAC + runtime golden files |

Every valid source program has a neighboring `.expected.tac` file. The two integration programs also have `.expected.runtime.txt` files. The semantic-error tests verify that compilation is rejected and that the diagnostic identifies the expected semantic problem and source location.

## Test execution

Run the complete unit and regression suite from the repository root:

```bash
python -m unittest discover -s tests -v
```

Run only the rubric-aligned program corpus:

```bash
python -m unittest tests.test_required_program_suite -v
```

The test suite checks the golden TAC outputs exactly, not only whether generation completes. Integration tests also execute the generated TAC and compare program output, final robot coordinates, heading, and action sequence.

## Interpreting results

A passing golden-file test shows that the compiler emitted the expected intermediate representation for the test input. A passing integration test adds evidence that the interpreter executes the generated control flow and robot actions consistently. Negative semantic tests show that invalid programs are rejected before TAC generation. These tests do not constitute formal proof of compiler correctness; they provide regression evidence for the supported MiniBot subset.
