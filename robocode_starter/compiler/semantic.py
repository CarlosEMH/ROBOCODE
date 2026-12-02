"""Semantic analysis and static type checking for MiniBot."""

from dataclasses import dataclass
from typing import Dict, List, Optional

from . import ast_nodes as ast


INT = "int"
BOOL = "bool"


class SemanticError(Exception):
    """A semantic error with its source location."""

    def __init__(self, message: str, line: int, column: int) -> None:
        self.message = message
        self.line = line
        self.column = column
        super().__init__(str(self))

    def __str__(self) -> str:
        return (
            f"Semantic error at line {self.line}, column {self.column}: "
            f"{self.message}."
        )


@dataclass(frozen=True)
class Symbol:
    """A declared variable and the scope in which it was declared."""

    name: str
    var_type: str
    scope_depth: int
    line: int
    column: int


@dataclass
class SemanticResult:
    """Information produced by a successful semantic analysis.

    expression_types maps id(AST expression) to its inferred type. The list of
    symbols includes declarations from nested scopes; global_symbols contains
    only declarations in the outermost program scope.
    """

    global_symbols: Dict[str, str]
    symbols: List[Symbol]
    expression_types: Dict[int, str]


class SemanticAnalyzer:
    """Checks declarations, scope rules, assignments, operators, and conditions."""

    def __init__(self) -> None:
        # Each dictionary represents one lexical scope. The first is global.
        self._scopes: List[Dict[str, Symbol]] = []
        self._symbols: List[Symbol] = []
        self._expression_types: Dict[int, str] = {}

    def analyze(self, program: ast.Program) -> SemanticResult:
        """Analyze a parsed program or raise the first SemanticError."""
        self._scopes = [{}]
        self._symbols = []
        self._expression_types = {}

        for statement in program.statements:
            self._analyze_statement(statement)

        global_symbols = {
            name: symbol.var_type for name, symbol in self._scopes[0].items()
        }
        return SemanticResult(
            global_symbols=global_symbols,
            symbols=list(self._symbols),
            expression_types=dict(self._expression_types),
        )

    def _analyze_statement(self, statement: ast.Statement) -> None:
        if isinstance(statement, ast.VarDeclaration):
            self._declare(statement)
            return

        if isinstance(statement, ast.Assignment):
            symbol = self._resolve(statement.name)
            if symbol is None:
                self._error(
                    f"Variable '{statement.name}' is not declared", statement.line, statement.column
                )
            expression_type = self._infer_expression(statement.expression)
            if expression_type != symbol.var_type:
                self._error(
                    f"Cannot assign a value of type '{expression_type}' to variable "
                    f"'{statement.name}' of type '{symbol.var_type}'",
                    statement.line,
                    statement.column,
                )
            return

        if isinstance(statement, ast.Block):
            self._analyze_block(statement)
            return

        if isinstance(statement, ast.IfStatement):
            condition_type = self._infer_expression(statement.condition)
            self._require_type(condition_type, BOOL, "if condition", statement.line, statement.column)
            self._analyze_block(statement.then_branch)
            if statement.else_branch is not None:
                self._analyze_block(statement.else_branch)
            return

        if isinstance(statement, ast.WhileStatement):
            condition_type = self._infer_expression(statement.condition)
            self._require_type(condition_type, BOOL, "while condition", statement.line, statement.column)
            self._analyze_block(statement.body)
            return

        if isinstance(statement, ast.RobotCommand):
            # The parser already restricts this node to supported robot commands.
            return

        if isinstance(statement, ast.PrintStatement):
            # MiniBot print accepts either an integer or a Boolean expression.
            self._infer_expression(statement.expression)
            return

        raise TypeError(f"Unsupported AST statement: {type(statement).__name__}")

    def _declare(self, declaration: ast.VarDeclaration) -> None:
        current_scope = self._scopes[-1]
        if declaration.name in current_scope:
            previous = current_scope[declaration.name]
            self._error(
                f"Variable '{declaration.name}' is already declared in this scope "
                f"(first declaration at line {previous.line}, column {previous.column})",
                declaration.line,
                declaration.column,
            )

        if declaration.var_type not in (INT, BOOL):
            self._error(
                f"Unsupported variable type '{declaration.var_type}'",
                declaration.line,
                declaration.column,
            )

        symbol = Symbol(
            name=declaration.name,
            var_type=declaration.var_type,
            scope_depth=len(self._scopes) - 1,
            line=declaration.line,
            column=declaration.column,
        )
        current_scope[declaration.name] = symbol
        self._symbols.append(symbol)

    def _analyze_block(self, block: ast.Block) -> None:
        self._scopes.append({})
        try:
            for statement in block.statements:
                self._analyze_statement(statement)
        finally:
            self._scopes.pop()

    def _resolve(self, name: str) -> Optional[Symbol]:
        for scope in reversed(self._scopes):
            if name in scope:
                return scope[name]
        return None

    def _infer_expression(self, expression: ast.Expression) -> str:
        if isinstance(expression, ast.Literal):
            # bool is a subclass of int in Python, so test it first.
            inferred = BOOL if isinstance(expression.value, bool) else INT
            self._expression_types[id(expression)] = inferred
            return inferred

        if isinstance(expression, ast.Variable):
            symbol = self._resolve(expression.name)
            if symbol is None:
                self._error(
                    f"Variable '{expression.name}' is not declared",
                    expression.line,
                    expression.column,
                )
            self._expression_types[id(expression)] = symbol.var_type
            return symbol.var_type

        if isinstance(expression, ast.UnaryExpr):
            operand_type = self._infer_expression(expression.operand)
            if expression.operator == "!":
                self._require_type(
                    operand_type, BOOL, "operand of '!'", expression.line, expression.column
                )
                inferred = BOOL
            elif expression.operator == "-":
                self._require_type(
                    operand_type, INT, "operand of unary '-'", expression.line, expression.column
                )
                inferred = INT
            else:
                self._error(
                    f"Unsupported unary operator '{expression.operator}'",
                    expression.line,
                    expression.column,
                )
            self._expression_types[id(expression)] = inferred
            return inferred

        if isinstance(expression, ast.BinaryExpr):
            left_type = self._infer_expression(expression.left)
            right_type = self._infer_expression(expression.right)
            operator = expression.operator

            if operator in ("+", "-", "*", "/"):
                self._require_type(left_type, INT, f"left operand of '{operator}'", expression.line, expression.column)
                self._require_type(right_type, INT, f"right operand of '{operator}'", expression.line, expression.column)
                inferred = INT
            elif operator in ("<", "<=", ">", ">="):
                self._require_type(left_type, INT, f"left operand of '{operator}'", expression.line, expression.column)
                self._require_type(right_type, INT, f"right operand of '{operator}'", expression.line, expression.column)
                inferred = BOOL
            elif operator in ("&&", "||"):
                self._require_type(left_type, BOOL, f"left operand of '{operator}'", expression.line, expression.column)
                self._require_type(right_type, BOOL, f"right operand of '{operator}'", expression.line, expression.column)
                inferred = BOOL
            elif operator in ("==", "!="):
                if left_type != right_type:
                    self._error(
                        f"Operator '{operator}' requires operands of the same type, "
                        f"but received '{left_type}' and '{right_type}'",
                        expression.line,
                        expression.column,
                    )
                inferred = BOOL
            else:
                self._error(
                    f"Unsupported binary operator '{operator}'",
                    expression.line,
                    expression.column,
                )

            self._expression_types[id(expression)] = inferred
            return inferred

        raise TypeError(f"Unsupported AST expression: {type(expression).__name__}")

    def _require_type(
        self, actual: str, expected: str, context: str, line: int, column: int
    ) -> None:
        if actual != expected:
            self._error(
                f"Expected type '{expected}' for {context}, but received '{actual}'",
                line,
                column,
            )

    @staticmethod
    def _error(message: str, line: int, column: int) -> None:
        raise SemanticError(message, line, column)


def analyze(program: ast.Program) -> SemanticResult:
    """Convenience function: analyze a parsed program."""
    return SemanticAnalyzer().analyze(program)
