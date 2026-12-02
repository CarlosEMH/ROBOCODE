"""Recursive-descent parser for MiniBot."""

from typing import List, Sequence

from . import ast_nodes as ast
from .tokens import Token, TokenType


class ParserError(Exception):
    """A syntax error with the source location of the unexpected token."""

    def __init__(self, message: str, token: Token) -> None:
        self.message = message
        self.token = token
        super().__init__(str(self))

    def __str__(self) -> str:
        if self.token.type == TokenType.EOF:
            where = "at end of input"
        else:
            where = f"at {self.token.lexeme!r}"
        return (
            f"Parser error at line {self.token.line}, column {self.token.column}: "
            f"{self.message} {where}."
        )


class Parser:
    ROBOT_COMMANDS = {"move", "turn_left", "turn_right"}

    def __init__(self, tokens: Sequence[Token]) -> None:
        if not tokens or tokens[-1].type != TokenType.EOF:
            raise ValueError("Parser requires a token list ending with an EOF token.")
        self.tokens = list(tokens)
        self.current = 0

    def parse(self) -> ast.Program:
        statements = []
        while not self._check(TokenType.EOF):
            statements.append(self._statement())
        return ast.Program(statements)

    def _statement(self) -> ast.Statement:
        if self._match(TokenType.INT, TokenType.BOOL):
            return self._var_declaration(self._previous())
        if self._match(TokenType.IF):
            return self._if_statement(self._previous())
        if self._match(TokenType.WHILE):
            return self._while_statement(self._previous())
        if self._match(TokenType.PRINT):
            return self._print_statement(self._previous())
        if self._check(TokenType.LEFT_BRACE):
            return self._block()
        if self._check(TokenType.IDENTIFIER):
            if self._peek_next().type == TokenType.LEFT_PAREN:
                return self._robot_command()
            return self._assignment()

        raise self._error(self._peek(), "Expected a declaration, assignment, control-flow statement, or robot command")

    def _var_declaration(self, type_token: Token) -> ast.VarDeclaration:
        name = self._consume(TokenType.IDENTIFIER, "Expected a variable name after the type")
        self._consume(TokenType.SEMICOLON, "Expected ';' after variable declaration")
        return ast.VarDeclaration(type_token.lexeme, name.lexeme, type_token.line, type_token.column)

    def _assignment(self) -> ast.Assignment:
        name = self._consume(TokenType.IDENTIFIER, "Expected a variable name")
        self._consume(TokenType.EQUAL, "Expected '=' after variable name")
        expression = self._expression()
        self._consume(TokenType.SEMICOLON, "Expected ';' after assignment")
        return ast.Assignment(name.lexeme, expression, name.line, name.column)

    def _if_statement(self, keyword: Token) -> ast.IfStatement:
        self._consume(TokenType.LEFT_PAREN, "Expected '(' after 'if'")
        condition = self._expression()
        self._consume(TokenType.RIGHT_PAREN, "Expected ')' after if condition")
        then_branch = self._block_required("Expected '{' before the if body")

        else_branch = None
        if self._match(TokenType.ELSE):
            else_branch = self._block_required("Expected '{' before the else body")

        return ast.IfStatement(condition, then_branch, else_branch, keyword.line, keyword.column)

    def _while_statement(self, keyword: Token) -> ast.WhileStatement:
        self._consume(TokenType.LEFT_PAREN, "Expected '(' after 'while'")
        condition = self._expression()
        self._consume(TokenType.RIGHT_PAREN, "Expected ')' after while condition")
        body = self._block_required("Expected '{' before the while body")
        return ast.WhileStatement(condition, body, keyword.line, keyword.column)

    def _print_statement(self, keyword: Token) -> ast.PrintStatement:
        self._consume(TokenType.LEFT_PAREN, "Expected '(' after 'print'")
        expression = self._expression()
        self._consume(TokenType.RIGHT_PAREN, "Expected ')' after print expression")
        self._consume(TokenType.SEMICOLON, "Expected ';' after print statement")
        return ast.PrintStatement(expression, keyword.line, keyword.column)

    def _robot_command(self) -> ast.RobotCommand:
        name = self._consume(TokenType.IDENTIFIER, "Expected a robot command")
        if name.lexeme not in self.ROBOT_COMMANDS:
            raise self._error(name, f"Unknown robot command '{name.lexeme}'")
        self._consume(TokenType.LEFT_PAREN, "Expected '(' after robot command")
        self._consume(TokenType.RIGHT_PAREN, "Robot commands do not take arguments; expected ')'")
        self._consume(TokenType.SEMICOLON, "Expected ';' after robot command")
        return ast.RobotCommand(name.lexeme, name.line, name.column)

    def _block_required(self, message: str) -> ast.Block:
        if not self._check(TokenType.LEFT_BRACE):
            raise self._error(self._peek(), message)
        return self._block()

    def _block(self) -> ast.Block:
        opening = self._consume(TokenType.LEFT_BRACE, "Expected '{'")
        statements = []
        while not self._check(TokenType.RIGHT_BRACE) and not self._check(TokenType.EOF):
            statements.append(self._statement())
        self._consume(TokenType.RIGHT_BRACE, "Expected '}' after block")
        return ast.Block(statements, opening.line, opening.column)

    # Expression grammar, from lowest to highest precedence:
    # or -> and -> equality -> comparison -> term -> factor -> unary -> primary
    def _expression(self) -> ast.Expression:
        return self._logical_or()

    def _logical_or(self) -> ast.Expression:
        expression = self._logical_and()
        while self._match(TokenType.OR_OR):
            operator = self._previous()
            right = self._logical_and()
            expression = ast.BinaryExpr(expression, operator.lexeme, right, operator.line, operator.column)
        return expression

    def _logical_and(self) -> ast.Expression:
        expression = self._equality()
        while self._match(TokenType.AND_AND):
            operator = self._previous()
            right = self._equality()
            expression = ast.BinaryExpr(expression, operator.lexeme, right, operator.line, operator.column)
        return expression

    def _equality(self) -> ast.Expression:
        expression = self._comparison()
        while self._match(TokenType.EQUAL_EQUAL, TokenType.BANG_EQUAL):
            operator = self._previous()
            right = self._comparison()
            expression = ast.BinaryExpr(expression, operator.lexeme, right, operator.line, operator.column)
        return expression

    def _comparison(self) -> ast.Expression:
        expression = self._term()
        while self._match(TokenType.LESS, TokenType.LESS_EQUAL, TokenType.GREATER, TokenType.GREATER_EQUAL):
            operator = self._previous()
            right = self._term()
            expression = ast.BinaryExpr(expression, operator.lexeme, right, operator.line, operator.column)
        return expression

    def _term(self) -> ast.Expression:
        expression = self._factor()
        while self._match(TokenType.PLUS, TokenType.MINUS):
            operator = self._previous()
            right = self._factor()
            expression = ast.BinaryExpr(expression, operator.lexeme, right, operator.line, operator.column)
        return expression

    def _factor(self) -> ast.Expression:
        expression = self._unary()
        while self._match(TokenType.STAR, TokenType.SLASH):
            operator = self._previous()
            right = self._unary()
            expression = ast.BinaryExpr(expression, operator.lexeme, right, operator.line, operator.column)
        return expression

    def _unary(self) -> ast.Expression:
        if self._match(TokenType.BANG, TokenType.MINUS):
            operator = self._previous()
            operand = self._unary()
            return ast.UnaryExpr(operator.lexeme, operand, operator.line, operator.column)
        return self._primary()

    def _primary(self) -> ast.Expression:
        if self._match(TokenType.INTEGER):
            token = self._previous()
            return ast.Literal(token.literal, token.line, token.column)
        if self._match(TokenType.TRUE, TokenType.FALSE):
            token = self._previous()
            return ast.Literal(token.literal, token.line, token.column)
        if self._match(TokenType.IDENTIFIER):
            token = self._previous()
            return ast.Variable(token.lexeme, token.line, token.column)
        if self._match(TokenType.LEFT_PAREN):
            expression = self._expression()
            self._consume(TokenType.RIGHT_PAREN, "Expected ')' after expression")
            return expression
        raise self._error(self._peek(), "Expected an expression")

    def _match(self, *types: TokenType) -> bool:
        for token_type in types:
            if self._check(token_type):
                self._advance()
                return True
        return False

    def _consume(self, token_type: TokenType, message: str) -> Token:
        if self._check(token_type):
            return self._advance()
        raise self._error(self._peek(), message)

    def _check(self, token_type: TokenType) -> bool:
        if self._is_at_end():
            return token_type == TokenType.EOF
        return self._peek().type == token_type

    def _advance(self) -> Token:
        if not self._is_at_end():
            self.current += 1
        return self._previous()

    def _is_at_end(self) -> bool:
        return self._peek().type == TokenType.EOF

    def _peek(self) -> Token:
        return self.tokens[self.current]

    def _peek_next(self) -> Token:
        next_index = min(self.current + 1, len(self.tokens) - 1)
        return self.tokens[next_index]

    def _previous(self) -> Token:
        return self.tokens[self.current - 1]

    @staticmethod
    def _error(token: Token, message: str) -> ParserError:
        return ParserError(message, token)


def parse(tokens: Sequence[Token]) -> ast.Program:
    """Convenience function: parse a token sequence and return an AST."""
    return Parser(tokens).parse()
