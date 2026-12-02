import unittest
from pathlib import Path

from compiler import TACInterpreter, analyze, generate_tac, parse, tokenize


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class CompilerRuntimeIntegrationTests(unittest.TestCase):
    def _compile_source(self, relative_path):
        source_path = PROJECT_ROOT / relative_path
        source = source_path.read_text(encoding="utf-8")
        syntax_tree = parse(tokenize(source))
        analyze(syntax_tree)
        return generate_tac(syntax_tree)

    def test_level_01_source_compiles_and_runs_robot(self):
        tac_program = self._compile_source("examples/level_01.src")
        result = TACInterpreter().run(tac_program)

        self.assertEqual(result.output, ["2"])
        self.assertEqual((result.robot.x, result.robot.y), (2, -3))
        self.assertEqual(result.robot.direction, "EAST")
        self.assertEqual(len(result.robot_events), 6)  # five moves and one turn

    def test_control_flow_example_runs_loop_and_if_else(self):
        tac_program = self._compile_source("examples/tac/control_flow.src")
        result = TACInterpreter().run(tac_program)

        self.assertEqual(result.output, ["3"])
        self.assertEqual((result.robot.x, result.robot.y), (0, -3))
        self.assertEqual(result.robot.direction, "EAST")
        self.assertEqual([event.action for event in result.robot_events],
                         ["MOVE", "MOVE", "MOVE", "TURN_RIGHT"])

    def test_compiled_tac_file_can_be_loaded_and_executed(self):
        tac_program = self._compile_source("examples/tac/arithmetic.src")
        output_path = PROJECT_ROOT / "output" / "test_arithmetic_runtime.tac"
        try:
            tac_program.write(output_path)
            result = TACInterpreter().run(output_path)
        finally:
            output_path.unlink(missing_ok=True)

        self.assertEqual(result.output, ["16", "6"])

    def test_short_circuit_skips_uninitialized_right_operand(self):
        source = """\
bool result;
bool not_initialized;
result = false && not_initialized;
print(result);
result = true || not_initialized;
print(result);
"""
        syntax_tree = parse(tokenize(source))
        analyze(syntax_tree)
        result = TACInterpreter().run(generate_tac(syntax_tree))
        self.assertEqual(result.output, ["false", "true"])

    def test_compiled_unary_minus_runs(self):
        source = "int value; value = -7; print(value);"
        syntax_tree = parse(tokenize(source))
        analyze(syntax_tree)
        result = TACInterpreter().run(generate_tac(syntax_tree))
        self.assertEqual(result.output, ["-7"])


if __name__ == "__main__":
    unittest.main()
