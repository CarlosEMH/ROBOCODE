"""Abstract Syntax Tree (AST) node definitions for MiniBot."""

from dataclasses import dataclass
from typing import List, Optional, Union


# Statements
@dataclass
class Program:
    statements: List["Statement"]


@dataclass
class VarDeclaration:
    var_type: str
    name: str
    line: int
    column: int


@dataclass
class Assignment:
    name: str
    expression: "Expression"
    line: int
    column: int


@dataclass
class Block:
    statements: List["Statement"]
    line: int
    column: int


@dataclass
class IfStatement:
    condition: "Expression"
    then_branch: Block
    else_branch: Optional[Block]
    line: int
    column: int


@dataclass
class WhileStatement:
    condition: "Expression"
    body: Block
    line: int
    column: int


@dataclass
class RobotCommand:
    command: str
    line: int
    column: int


@dataclass
class PrintStatement:
    expression: "Expression"
    line: int
    column: int


# Expressions
@dataclass
class BinaryExpr:
    left: "Expression"
    operator: str
    right: "Expression"
    line: int
    column: int


@dataclass
class UnaryExpr:
    operator: str
    operand: "Expression"
    line: int
    column: int


@dataclass
class Literal:
    value: object
    line: int
    column: int


@dataclass
class Variable:
    name: str
    line: int
    column: int


Statement = Union[
    VarDeclaration,
    Assignment,
    Block,
    IfStatement,
    WhileStatement,
    RobotCommand,
    PrintStatement,
]

Expression = Union[BinaryExpr, UnaryExpr, Literal, Variable]
