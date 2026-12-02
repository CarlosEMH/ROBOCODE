"""Three-Address Code generator for the MiniBot abstract syntax tree."""

from typing import Dict, List, Optional

from . import ast_nodes as ast
from .tac import Instruction, TACProgram


class CodeGenerationError(Exception):
    """Raised when the code generator receives an unsupported AST node."""


class TACCodeGenerator:
    """Translate a semantically valid MiniBot AST into three-address code.

    The generator expects the caller to run semantic analysis first. It still
    resolves variable names itself so that nested scopes and shadowed names
    receive distinct TAC storage names.
    """

    def __init__(self) -> None:
        self._instructions: List[Instruction] = []
        self._temp_counter = 0
        self._label_counter = 0
        self._scopes: List[Dict[str, str]] = []
        self._storage_counts: Dict[str, int] = {}
        self._reserved_source_names: set[str] = set()

    def generate(self, program: ast.Program) -> TACProgram:
        """Generate TAC from a Program AST, resetting state on every call."""
        self._instructions = []
        self._temp_counter = 0
        self._label_counter = 0
        self._scopes = [{}]
        self._storage_counts = {}
        self._reserved_source_names = self._collect_declared_names(program)

        for statement in program.statements:
            self._emit_statement(statement)

        return TACProgram(tuple(self._instructions))

    def _emit_statement(self, statement: ast.Statement) -> None:
        if isinstance(statement, ast.VarDeclaration):
            storage_name = self._allocate_storage_name(statement.name)
            self._scopes[-1][statement.name] = storage_name
            self._emit("DECLARE", storage_name, statement.var_type)
            return

        if isinstance(statement, ast.Assignment):
            destination = self._resolve_variable(statement.name)
            source = self._emit_expression(statement.expression)
            self._emit("ASSIGN", destination, source)
            return

        if isinstance(statement, ast.Block):
            self._emit_block(statement)
            return

        if isinstance(statement, ast.IfStatement):
            self._emit_if(statement)
            return

        if isinstance(statement, ast.WhileStatement):
            self._emit_while(statement)
            return

        if isinstance(statement, ast.RobotCommand):
            command_opcodes = {
                "move": "MOVE",
                "turn_left": "TURN_LEFT",
                "turn_right": "TURN_RIGHT",
            }
            try:
                self._emit(command_opcodes[statement.command])
            except KeyError as error:
                raise CodeGenerationError(
                    f"Unsupported robot command '{statement.command}'"
                ) from error
            return

        if isinstance(statement, ast.PrintStatement):
            value = self._emit_expression(statement.expression)
            self._emit("PRINT", value)
            return

        raise CodeGenerationError(
            f"Unsupported AST statement: {type(statement).__name__}"
        )

    def _emit_block(self, block: ast.Block) -> None:
        self._scopes.append({})
        try:
            for statement in block.statements:
                self._emit_statement(statement)
        finally:
            self._scopes.pop()

    def _emit_if(self, statement: ast.IfStatement) -> None:
        then_label = self._new_label()
        if statement.else_branch is None:
            end_label = self._new_label()
            self._emit_condition(statement.condition, then_label, end_label)
            self._emit("LABEL", then_label)
            self._emit_block(statement.then_branch)
            self._emit("LABEL", end_label)
            return

        else_label = self._new_label()
        end_label = self._new_label()
        self._emit_condition(statement.condition, then_label, else_label)
        self._emit("LABEL", then_label)
        self._emit_block(statement.then_branch)
        self._emit("GOTO", end_label)
        self._emit("LABEL", else_label)
        self._emit_block(statement.else_branch)
        self._emit("LABEL", end_label)

    def _emit_while(self, statement: ast.WhileStatement) -> None:
        condition_label = self._new_label()
        body_label = self._new_label()
        end_label = self._new_label()

        self._emit("LABEL", condition_label)
        self._emit_condition(statement.condition, body_label, end_label)
        self._emit("LABEL", body_label)
        self._emit_block(statement.body)
        self._emit("GOTO", condition_label)
        self._emit("LABEL", end_label)

    def _emit_condition(
        self, expression: ast.Expression, true_label: str, false_label: str
    ) -> None:
        """Emit branches with short-circuit behavior for &&, ||, and !."""
        if isinstance(expression, ast.BinaryExpr) and expression.operator == "&&":
            right_label = self._new_label()
            self._emit_condition(expression.left, right_label, false_label)
            self._emit("LABEL", right_label)
            self._emit_condition(expression.right, true_label, false_label)
            return

        if isinstance(expression, ast.BinaryExpr) and expression.operator == "||":
            right_label = self._new_label()
            self._emit_condition(expression.left, true_label, right_label)
            self._emit("LABEL", right_label)
            self._emit_condition(expression.right, true_label, false_label)
            return

        if isinstance(expression, ast.UnaryExpr) and expression.operator == "!":
            self._emit_condition(expression.operand, false_label, true_label)
            return

        value = self._emit_expression(expression)
        self._emit("IF_TRUE", value, true_label)
        self._emit("GOTO", false_label)

    def _emit_expression(self, expression: ast.Expression) -> str:
        if isinstance(expression, ast.Literal):
            if isinstance(expression.value, bool):
                return "true" if expression.value else "false"
            return str(expression.value)

        if isinstance(expression, ast.Variable):
            return self._resolve_variable(expression.name)

        if isinstance(expression, ast.UnaryExpr):
            operand = self._emit_expression(expression.operand)
            temporary = self._new_temp()
            self._emit("UNARY", temporary, expression.operator, operand)
            return temporary

        if isinstance(expression, ast.BinaryExpr):
            if expression.operator in ("&&", "||"):
                return self._materialize_boolean(expression)

            left = self._emit_expression(expression.left)
            right = self._emit_expression(expression.right)
            temporary = self._new_temp()
            self._emit("BINARY", temporary, left, expression.operator, right)
            return temporary

        raise CodeGenerationError(
            f"Unsupported AST expression: {type(expression).__name__}"
        )

    def _materialize_boolean(self, expression: ast.Expression) -> str:
        """Turn a branch-based Boolean expression into true/false TAC value."""
        result = self._new_temp()
        true_label = self._new_label()
        false_label = self._new_label()
        end_label = self._new_label()

        self._emit_condition(expression, true_label, false_label)
        self._emit("LABEL", true_label)
        self._emit("ASSIGN", result, "true")
        self._emit("GOTO", end_label)
        self._emit("LABEL", false_label)
        self._emit("ASSIGN", result, "false")
        self._emit("LABEL", end_label)
        return result

    def _allocate_storage_name(self, source_name: str) -> str:
        count = self._storage_counts.get(source_name, 0)
        self._storage_counts[source_name] = count + 1
        return source_name if count == 0 else f"{source_name}${count}"

    def _resolve_variable(self, source_name: str) -> str:
        for scope in reversed(self._scopes):
            if source_name in scope:
                return scope[source_name]
        # A valid program should never reach this point because semantic
        # analysis runs first. Keep a clear failure if codegen is used alone.
        raise CodeGenerationError(
            f"Variable '{source_name}' has no storage mapping; run semantic analysis first"
        )

    def _new_temp(self) -> str:
        # Avoid collisions with legal source identifiers such as `t1`.
        while True:
            self._temp_counter += 1
            candidate = f"t{self._temp_counter}"
            if candidate not in self._reserved_source_names:
                return candidate

    def _collect_declared_names(self, program: ast.Program) -> set[str]:
        names: set[str] = set()

        def visit_statement(statement: ast.Statement) -> None:
            if isinstance(statement, ast.VarDeclaration):
                names.add(statement.name)
            elif isinstance(statement, ast.Block):
                for child in statement.statements:
                    visit_statement(child)
            elif isinstance(statement, ast.IfStatement):
                visit_statement(statement.then_branch)
                if statement.else_branch is not None:
                    visit_statement(statement.else_branch)
            elif isinstance(statement, ast.WhileStatement):
                visit_statement(statement.body)

        for top_level_statement in program.statements:
            visit_statement(top_level_statement)
        return names

    def _new_label(self) -> str:
        self._label_counter += 1
        return f"L{self._label_counter}"

    def _emit(self, opcode: str, *operands: str) -> None:
        self._instructions.append(Instruction(opcode, tuple(operands)))


def generate_tac(program: ast.Program) -> TACProgram:
    """Convenience function to generate TAC from a parsed AST."""
    return TACCodeGenerator().generate(program)
