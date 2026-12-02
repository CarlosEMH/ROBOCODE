"""Rubric-aligned 12-program suite: 4 basic, 4 control-flow, 2 semantic-error, 2 integration."""

import unittest
from pathlib import Path

from compiler import (
    TACInterpreter,
    SemanticError,
    analyze,
    generate_tac,
    parse,
    tokenize,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROGRAM_ROOT = PROJECT_ROOT / "tests" / "programs"


class RequiredProgramSuite(unittest.TestCase):
    def _compile(self, source_path: Path):
        source = source_path.read_text(encoding="utf-8")
        tree = parse(tokenize(source))
        analyze(tree)
        return generate_tac(tree)

    def _check_valid_program(self, relative_path: str, run_runtime: bool = False):
        source_path = PROGRAM_ROOT / relative_path
        tac = self._compile(source_path)
        expected_path = source_path.with_suffix(".expected.tac")
        expected = expected_path.read_text(encoding="utf-8")
        self.assertEqual(tac.render(), expected)

        if run_runtime:
            result = TACInterpreter().run(tac)
            expected_runtime = source_path.with_suffix(".expected.runtime.txt").read_text(
                encoding="utf-8"
            )
            actual_runtime = (
                f"output={','.join(result.output)}\n"
                f"robot=({result.robot.x},{result.robot.y},{result.robot.direction})\n"
                f"actions={','.join(event.action for event in result.robot_events)}\n"
            )
            self.assertEqual(actual_runtime, expected_runtime)

    def _check_semantic_error(self, relative_path: str, expected_fragment: str):
        source_path = PROGRAM_ROOT / relative_path
        source = source_path.read_text(encoding="utf-8")
        tree = parse(tokenize(source))
        with self.assertRaises(SemanticError) as raised:
            analyze(tree)
        self.assertIn(expected_fragment, str(raised.exception))
        self.assertIn("line", str(raised.exception))
        self.assertIn("column", str(raised.exception))


def _valid_test(relative_path: str, run_runtime: bool = False):
    def test(self):
        self._check_valid_program(relative_path, run_runtime=run_runtime)
    test.__name__ = "test_" + relative_path.replace("/", "_").replace(".src", "")
    test.__doc__ = f"Compile {relative_path} and compare it with its golden TAC output."
    return test


def _semantic_test(relative_path: str, expected_fragment: str):
    def test(self):
        self._check_semantic_error(relative_path, expected_fragment)
    test.__name__ = "test_" + relative_path.replace("/", "_").replace(".src", "")
    test.__doc__ = f"Confirm that {relative_path} is rejected with a semantic diagnostic."
    return test


# Four basic programs.
setattr(RequiredProgramSuite, "test_basic_01_declaration_assignment",
        _valid_test("basic/01_declaration_assignment.src"))
setattr(RequiredProgramSuite, "test_basic_02_arithmetic_precedence",
        _valid_test("basic/02_arithmetic_precedence.src"))
setattr(RequiredProgramSuite, "test_basic_03_parentheses_unary",
        _valid_test("basic/03_parentheses_unary.src"))
setattr(RequiredProgramSuite, "test_basic_04_boolean_logic",
        _valid_test("basic/04_boolean_logic.src"))

# Four control-flow programs.
setattr(RequiredProgramSuite, "test_control_01_if_true",
        _valid_test("control_flow/01_if_true.src"))
setattr(RequiredProgramSuite, "test_control_02_if_else",
        _valid_test("control_flow/02_if_else.src"))
setattr(RequiredProgramSuite, "test_control_03_while_counter",
        _valid_test("control_flow/03_while_counter.src"))
setattr(RequiredProgramSuite, "test_control_04_nested_short_circuit",
        _valid_test("control_flow/04_nested_short_circuit.src"))

# Two required negative semantic cases.
setattr(RequiredProgramSuite, "test_semantic_01_undeclared_identifier",
        _semantic_test("semantic_errors/01_undeclared_identifier.src", "distance"))
setattr(RequiredProgramSuite, "test_semantic_02_assignment_type_mismatch",
        _semantic_test("semantic_errors/02_assignment_type_mismatch.src", "Cannot assign"))

# Two end-to-end integration programs; each is also executed by the TAC VM.
setattr(RequiredProgramSuite, "test_integration_01_robot_route",
        _valid_test("integration/01_robot_route.src", run_runtime=True))
setattr(RequiredProgramSuite, "test_integration_02_nested_scope_robot",
        _valid_test("integration/02_nested_scope_robot.src", run_runtime=True))


if __name__ == "__main__":
    unittest.main()
