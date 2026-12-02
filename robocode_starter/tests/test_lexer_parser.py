import unittest

from compiler import LexerError, ParserError, parse, tokenize
from compiler import ast_nodes as ast
from compiler.tokens import TokenType


class LexerTests(unittest.TestCase):
    def test_keywords_identifiers_numbers_and_operators(self):
        tokens = tokenize("int count_2; count_2 = 42 >= 10 && true;")
        types = [token.type for token in tokens]
        self.assertEqual(
            types,
            [
                TokenType.INT,
                TokenType.IDENTIFIER,
                TokenType.SEMICOLON,
                TokenType.IDENTIFIER,
                TokenType.EQUAL,
                TokenType.INTEGER,
                TokenType.GREATER_EQUAL,
                TokenType.INTEGER,
                TokenType.AND_AND,
                TokenType.TRUE,
                TokenType.SEMICOLON,
                TokenType.EOF,
            ],
        )
        self.assertEqual(tokens[5].literal, 42)

    def test_comments_and_line_tracking(self):
        tokens = tokenize("// comment\nint x; /* block\ncomment */ move();")
        move_token = next(token for token in tokens if token.lexeme == "move")
        self.assertEqual(move_token.line, 3)

    def test_unexpected_character_reports_location(self):
        with self.assertRaises(LexerError) as context:
            tokenize("int x;\n@")
        self.assertEqual(context.exception.line, 2)
        self.assertEqual(context.exception.column, 1)

    def test_unterminated_block_comment(self):
        with self.assertRaisesRegex(LexerError, "Unterminated block comment"):
            tokenize("int x; /* never closed")


class ParserTests(unittest.TestCase):
    def test_parses_complete_minibot_program(self):
        source = """
        int steps;
        bool ready;
        steps = 0;
        ready = true;
        while (steps < 3 && ready) {
            move();
            steps = steps + 1;
        }
        if (steps == 3) {
            turn_right();
        } else {
            turn_left();
        }
        print(steps);
        """
        program = parse(tokenize(source))
        self.assertIsInstance(program, ast.Program)
        self.assertEqual(len(program.statements), 7)
        self.assertIsInstance(program.statements[0], ast.VarDeclaration)
        self.assertIsInstance(program.statements[4], ast.WhileStatement)
        self.assertIsInstance(program.statements[5], ast.IfStatement)
        self.assertIsInstance(program.statements[6], ast.PrintStatement)

    def test_operator_precedence(self):
        program = parse(tokenize("int x; x = 1 + 2 * 3;") )
        expression = program.statements[1].expression
        self.assertIsInstance(expression, ast.BinaryExpr)
        self.assertEqual(expression.operator, "+")
        self.assertEqual(expression.right.operator, "*")

    def test_missing_semicolon_reports_syntax_error(self):
        with self.assertRaises(ParserError) as context:
            parse(tokenize("int x\nx = 1;"))
        self.assertIn("Expected ';'", str(context.exception))
        self.assertEqual(context.exception.token.line, 2)

    def test_unknown_robot_command_is_rejected(self):
        with self.assertRaisesRegex(ParserError, "Unknown robot command"):
            parse(tokenize("fly();"))

    def test_robot_command_arguments_are_rejected(self):
        with self.assertRaisesRegex(ParserError, "do not take arguments"):
            parse(tokenize("move(2);"))

    def test_missing_closing_brace_is_reported(self):
        with self.assertRaisesRegex(ParserError, "Expected '}'"):
            parse(tokenize("while (true) { move();"))


if __name__ == "__main__":
    unittest.main()
