import unittest

from compiler import SemanticError, analyze, parse, tokenize


def analyze_source(source):
    return analyze(parse(tokenize(source)))


class SemanticValidProgramTests(unittest.TestCase):
    def test_example_program_passes_and_exports_global_symbols(self):
        source = """
        int steps;
        bool ready;
        steps = 0;
        ready = true;
        while (steps < 3 && ready) {
            move();
            steps = steps + 1;
        }
        if (steps == 3) { turn_right(); } else { turn_left(); }
        print(steps);
        print(ready);
        """
        result = analyze_source(source)
        self.assertEqual(result.global_symbols, {"steps": "int", "ready": "bool"})
        self.assertEqual(len(result.symbols), 2)
        self.assertTrue(result.expression_types)

    def test_int_arithmetic_and_unary_minus(self):
        analyze_source("int x; x = -((4 + 2) * 3) / 2;")

    def test_boolean_logic_and_unary_not(self):
        analyze_source("bool a; bool b; a = true; b = !(a || false) && (a == true);")

    def test_equality_allows_same_type_operands(self):
        analyze_source("bool a; bool b; a = true == false; b = 3 != 4;")

    def test_nested_scope_can_shadow_outer_variable(self):
        result = analyze_source("int x; x = 1; { bool x; x = true; }")
        self.assertEqual(result.global_symbols, {"x": "int"})
        self.assertEqual([(s.name, s.var_type, s.scope_depth) for s in result.symbols],
                         [("x", "int", 0), ("x", "bool", 1)])

    def test_nested_scope_variable_is_not_visible_outside(self):
        with self.assertRaisesRegex(SemanticError, "Variable 'inside' is not declared"):
            analyze_source("{ int inside; inside = 2; } inside = 3;")

    def test_print_accepts_int_and_bool(self):
        analyze_source("int n; bool ok; n = 5; ok = false; print(n); print(ok);")


class SemanticErrorTests(unittest.TestCase):
    def test_assignment_to_undeclared_variable(self):
        with self.assertRaisesRegex(SemanticError, "Variable 'missing' is not declared"):
            analyze_source("missing = 3;")

    def test_use_of_undeclared_variable_in_expression(self):
        with self.assertRaisesRegex(SemanticError, "Variable 'unknown' is not declared"):
            analyze_source("int x; x = unknown + 1;")

    def test_duplicate_declaration_in_same_scope(self):
        with self.assertRaisesRegex(SemanticError, "already declared in this scope"):
            analyze_source("int x; bool x;")

    def test_duplicate_declaration_inside_same_nested_scope(self):
        with self.assertRaisesRegex(SemanticError, "already declared in this scope"):
            analyze_source("{ int x; int x; }")

    def test_assignment_type_mismatch(self):
        with self.assertRaisesRegex(SemanticError, "Cannot assign a value of type 'bool'"):
            analyze_source("int x; x = true;")

    def test_arithmetic_requires_integer_operands(self):
        with self.assertRaisesRegex(SemanticError, "Expected type 'int'"):
            analyze_source("bool ready; int x; ready = true; x = ready + 1;")

    def test_logical_operator_requires_boolean_operands(self):
        with self.assertRaisesRegex(SemanticError, "Expected type 'bool'"):
            analyze_source("bool result; result = true && 1;")

    def test_not_operator_requires_boolean_operand(self):
        with self.assertRaisesRegex(SemanticError, "operand of '!'"):
            analyze_source("bool result; result = !3;")

    def test_relational_operator_requires_integer_operands(self):
        with self.assertRaisesRegex(SemanticError, "left operand of '<'"):
            analyze_source("bool a; bool result; a = true; result = a < false;")

    def test_equality_requires_matching_types(self):
        with self.assertRaisesRegex(SemanticError, "same type"):
            analyze_source("bool result; result = 1 == true;")

    def test_if_condition_must_be_boolean(self):
        with self.assertRaisesRegex(SemanticError, "if condition"):
            analyze_source("int x; x = 1; if (x) { move(); }")

    def test_while_condition_must_be_boolean(self):
        with self.assertRaisesRegex(SemanticError, "while condition"):
            analyze_source("while (5) { move(); }")

    def test_error_contains_source_location(self):
        with self.assertRaises(SemanticError) as context:
            analyze_source("int x;\nx = true;")
        self.assertEqual(context.exception.line, 2)
        self.assertGreater(context.exception.column, 0)


if __name__ == "__main__":
    unittest.main()
