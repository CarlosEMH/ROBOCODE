import unittest

from compiler import analyze, generate_tac, parse, tokenize


def compile_source(source):
    tree = parse(tokenize(source))
    analyze(tree)  # Code generation is intentionally tested after semantic checks.
    return generate_tac(tree)


class TACCodeGenerationTests(unittest.TestCase):
    def test_arithmetic_respects_ast_precedence(self):
        tac = compile_source("int x; x = 1 + 2 * 3;")
        lines = tac.render().splitlines()
        self.assertEqual(lines[0], "DECLARE x : int")
        self.assertEqual(lines[1], "t1 = 2 * 3")
        self.assertEqual(lines[2], "t2 = 1 + t1")
        self.assertEqual(lines[3], "x = t2")

    def test_unary_operators_generate_temporary_values(self):
        tac = compile_source("int n; bool ok; n = -4; ok = !false;")
        rendered = tac.render()
        self.assertIn("t1 = -4", rendered)
        self.assertIn("t2 = !false", rendered)
        self.assertIn("n = t1", rendered)
        self.assertIn("ok = t2", rendered)

    def test_print_and_robot_commands_are_emitted(self):
        tac = compile_source("print(7); move(); turn_left(); turn_right();")
        self.assertEqual(
            tac.render().splitlines(),
            ["PRINT 7", "MOVE", "TURN_LEFT", "TURN_RIGHT"],
        )

    def test_if_else_uses_conditional_and_unconditional_jumps(self):
        tac = compile_source(
            "int x; x = 1; if (x < 2) { move(); } else { turn_left(); }"
        )
        lines = tac.render().splitlines()
        self.assertTrue(any(line.startswith("IF_TRUE ") for line in lines))
        self.assertTrue(any(line.startswith("GOTO ") for line in lines))
        self.assertIn("MOVE", lines)
        self.assertIn("TURN_LEFT", lines)
        labels = [line[:-1] for line in lines if line.endswith(":")]
        self.assertEqual(len(labels), len(set(labels)))

    def test_if_without_else_does_not_emit_an_else_branch(self):
        tac = compile_source("bool ready; ready = true; if (ready) { move(); }")
        lines = tac.render().splitlines()
        self.assertIn("MOVE", lines)
        self.assertEqual(sum(line.endswith(":") for line in lines), 2)

    def test_while_emits_back_edge_to_condition_label(self):
        tac = compile_source(
            "int i; i = 0; while (i < 3) { move(); i = i + 1; }"
        )
        lines = tac.render().splitlines()
        labels = [line[:-1] for line in lines if line.endswith(":")]
        self.assertEqual(len(labels), 3)
        condition_label = labels[0]
        self.assertIn(f"GOTO {condition_label}", lines)
        self.assertIn("MOVE", lines)

    def test_logical_and_uses_short_circuit_control_flow(self):
        tac = compile_source(
            "bool a; bool b; if (a && b) { move(); }"
        )
        lines = tac.render().splitlines()
        first_test = next(i for i, line in enumerate(lines) if line.startswith("IF_TRUE a "))
        right_test = next(i for i, line in enumerate(lines) if line.startswith("IF_TRUE b "))
        right_label = lines[first_test + 2]
        self.assertTrue(right_label.startswith("L") and right_label.endswith(":"))
        self.assertGreater(right_test, first_test)
        self.assertIn(right_label, lines[:right_test])

    def test_logical_or_and_not_are_lowered_to_branches(self):
        tac = compile_source(
            "bool a; bool b; if (!(a || b)) { move(); } else { turn_right(); }"
        )
        lines = tac.render().splitlines()
        self.assertTrue(any(line.startswith("IF_TRUE a ") for line in lines))
        self.assertTrue(any(line.startswith("IF_TRUE b ") for line in lines))
        self.assertIn("MOVE", lines)
        self.assertIn("TURN_RIGHT", lines)

    def test_boolean_expression_assignment_materializes_true_or_false(self):
        tac = compile_source("bool a; bool b; bool result; result = a && b;")
        lines = tac.render().splitlines()
        self.assertIn("result = t1", lines)
        self.assertIn("t1 = true", lines)
        self.assertIn("t1 = false", lines)

    def test_shadowed_variables_receive_distinct_storage_names(self):
        tac = compile_source(
            "int x; x = 4; { bool x; x = true; print(x); } print(x);"
        )
        lines = tac.render().splitlines()
        self.assertIn("DECLARE x : int", lines)
        self.assertIn("DECLARE x$1 : bool", lines)
        self.assertIn("x$1 = true", lines)
        self.assertIn("PRINT x$1", lines)
        self.assertIn("PRINT x", lines)

    def test_temporary_names_do_not_collide_with_source_variables(self):
        tac = compile_source("int t1; int result; t1 = 9; result = 1 + 2;")
        lines = tac.render().splitlines()
        self.assertIn("DECLARE t1 : int", lines)
        self.assertIn("t2 = 1 + 2", lines)
        self.assertIn("result = t2", lines)

    def test_reusing_generator_resets_temporary_and_label_numbers(self):
        tree = parse(tokenize("int n; n = 1 + 2; while (n < 4) { n = n + 1; }"))
        analyze(tree)
        from compiler import TACCodeGenerator
        generator = TACCodeGenerator()
        first = generator.generate(tree).render()
        second = generator.generate(tree).render()
        self.assertEqual(first, second)
        self.assertIn("t1 = 1 + 2", first)
        self.assertIn("L1:", first)


if __name__ == "__main__":
    unittest.main()
