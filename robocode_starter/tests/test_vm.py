import unittest

from compiler import (
    RobotState,
    TACInterpreter,
    TACParseError,
    TACRuntimeError,
    load_tac,
    parse_tac,
    run_tac,
)


class TACTextParserTests(unittest.TestCase):
    def test_parses_all_instruction_families(self):
        source = """\
DECLARE x : int
DECLARE ok : bool
x = 2 + 3
x = -x
ok = !false
IF_TRUE ok GOTO L1
GOTO L2
L1:
PRINT x
MOVE
TURN_LEFT
TURN_RIGHT
L2:
"""
        parsed = parse_tac(source)
        self.assertEqual(
            [item.opcode for item in parsed.instructions],
            ["DECLARE", "DECLARE", "BINARY", "UNARY", "UNARY", "IF_TRUE",
             "GOTO", "LABEL", "PRINT", "MOVE", "TURN_LEFT", "TURN_RIGHT", "LABEL"],
        )

    def test_malformed_line_reports_line_number(self):
        with self.assertRaisesRegex(TACParseError, "line 2"):
            parse_tac("DECLARE x : int\nx := 3")

    def test_blank_lines_and_comments_are_ignored(self):
        parsed = parse_tac("# header\n\n// comment\nMOVE\n")
        self.assertEqual(len(parsed.instructions), 1)

    def test_load_tac_returns_structured_program(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as directory:
            path = Path(directory) / "simple.tac"
            path.write_text("PRINT true\n", encoding="utf-8")
            program = load_tac(path)
        self.assertEqual(program.render(), "PRINT true\n")
        self.assertEqual(run_tac(program).output, ["true"])


class TACExecutionTests(unittest.TestCase):
    def test_arithmetic_precedence_and_print(self):
        result = run_tac("""\
DECLARE total : int
t1 = 2 * 3
t2 = 10 + t1
total = t2
PRINT total
""")
        self.assertEqual(result.variables["total"], 16)
        self.assertEqual(result.output, ["16"])

    def test_integer_division_truncates_toward_zero(self):
        result = run_tac("""\
DECLARE positive : int
DECLARE negative : int
t1 = 7 / 2
positive = t1
t2 = -7 / 2
negative = t2
PRINT positive
PRINT negative
""")
        self.assertEqual(result.output, ["3", "-3"])

    def test_division_by_zero_reports_instruction(self):
        with self.assertRaisesRegex(TACRuntimeError, "division by zero"):
            run_tac("t1 = 8 / 0\n")

    def test_boolean_operations_and_print(self):
        result = run_tac("""\
DECLARE ok : bool
t1 = !false
ok = t1
PRINT ok
""")
        self.assertIs(result.variables["ok"], True)
        self.assertEqual(result.output, ["true"])

    def test_if_false_branch(self):
        result = run_tac("""\
DECLARE x : int
x = 0
IF_FALSE false GOTO L1
x = 100
GOTO L2
L1:
x = 7
L2:
PRINT x
""")
        self.assertEqual(result.output, ["7"])

    def test_if_else_jumps(self):
        result = run_tac("""\
DECLARE x : int
x = 0
IF_TRUE true GOTO L1
GOTO L2
L1:
x = 10
GOTO L3
L2:
x = 20
L3:
PRINT x
""")
        self.assertEqual(result.variables["x"], 10)
        self.assertEqual(result.output, ["10"])

    def test_while_loop_repeats_and_exits(self):
        result = run_tac("""\
DECLARE count : int
count = 0
L1:
t1 = count < 4
IF_TRUE t1 GOTO L2
GOTO L3
L2:
t2 = count + 1
count = t2
GOTO L1
L3:
PRINT count
""")
        self.assertEqual(result.variables["count"], 4)
        self.assertEqual(result.output, ["4"])

    def test_uninitialized_variable_read_is_runtime_error(self):
        with self.assertRaisesRegex(TACRuntimeError, "read before it is assigned"):
            run_tac("DECLARE x : int\nPRINT x\n")

    def test_boolean_and_integer_storage_types_are_checked(self):
        with self.assertRaisesRegex(TACRuntimeError, "integer variable"):
            run_tac("DECLARE x : int\nx = true\n")
        with self.assertRaisesRegex(TACRuntimeError, "Boolean variable"):
            run_tac("DECLARE flag : bool\nflag = 3\n")

    def test_unknown_variable_is_reported(self):
        with self.assertRaisesRegex(TACRuntimeError, "used before declaration"):
            run_tac("PRINT missing\n")

    def test_robot_moves_and_turns(self):
        result = run_tac("MOVE\nTURN_RIGHT\nMOVE\nTURN_LEFT\nMOVE\n")
        self.assertEqual((result.robot.x, result.robot.y), (1, -2))
        self.assertEqual(result.robot.direction, "NORTH")
        self.assertEqual([event.action for event in result.robot_events],
                         ["MOVE", "TURN_RIGHT", "MOVE", "TURN_LEFT", "MOVE"])

    def test_robot_can_start_at_custom_state(self):
        result = run_tac("MOVE\n", robot=RobotState(4, 7, "WEST"))
        self.assertEqual((result.robot.x, result.robot.y), (3, 7))
        self.assertEqual(result.robot.direction, "WEST")

    def test_robot_action_callback_receives_state_snapshots(self):
        events = []
        runtime = TACInterpreter(on_robot_action=events.append)
        result = runtime.run("MOVE\nTURN_RIGHT\n")
        self.assertEqual(events, result.robot_events)
        self.assertEqual((events[0].x, events[0].y), (0, -1))
        self.assertEqual(events[1].direction, "EAST")

    def test_instruction_callback_is_called(self):
        seen = []
        runtime = TACInterpreter(on_instruction=lambda number, instruction, robot: seen.append(number))
        runtime.run("MOVE\nTURN_LEFT\n")
        self.assertEqual(seen, [1, 2])

    def test_max_steps_prevents_infinite_loop(self):
        runtime = TACInterpreter(max_steps=8)
        with self.assertRaisesRegex(TACRuntimeError, "execution limit"):
            runtime.run("L1:\nGOTO L1\n")

    def test_missing_jump_label_is_rejected_before_execution(self):
        with self.assertRaisesRegex(TACParseError, "undefined label"):
            run_tac("GOTO L9\n")

    def test_duplicate_labels_are_rejected(self):
        with self.assertRaisesRegex(TACParseError, "duplicate label"):
            run_tac("L1:\nL1:\n")

    def test_conditional_jump_requires_boolean(self):
        with self.assertRaisesRegex(TACRuntimeError, "requires a Boolean"):
            run_tac("IF_TRUE 1 GOTO L1\nL1:\n")

    def test_nested_shadow_storage_is_independent(self):
        result = run_tac("""\
DECLARE x : int
x = 7
DECLARE x$1 : bool
x$1 = true
PRINT x
PRINT x$1
""")
        self.assertEqual(result.variables["x"], 7)
        self.assertIs(result.variables["x$1"], True)
        self.assertEqual(result.output, ["7", "true"])

    def test_loop_declaration_resets_each_iteration(self):
        result = run_tac("""\
DECLARE count : int
count = 0
L1:
t1 = count < 2
IF_TRUE t1 GOTO L2
GOTO L3
L2:
DECLARE local : int
local = 9
PRINT local
t2 = count + 1
count = t2
GOTO L1
L3:
""")
        self.assertEqual(result.output, ["9", "9"])


if __name__ == "__main__":
    unittest.main()
