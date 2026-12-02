"""Token definitions for the MiniBot programming language."""

from dataclasses import dataclass
from enum import Enum, auto
from typing import Any, Optional


class TokenType(Enum):
    # Single-character tokens
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    LESS = auto()
    GREATER = auto()
    BANG = auto()
    EQUAL = auto()
    SEMICOLON = auto()
    COMMA = auto()
    LEFT_PAREN = auto()
    RIGHT_PAREN = auto()
    LEFT_BRACE = auto()
    RIGHT_BRACE = auto()

    # One- or two-character operators
    LESS_EQUAL = auto()
    GREATER_EQUAL = auto()
    EQUAL_EQUAL = auto()
    BANG_EQUAL = auto()
    AND_AND = auto()
    OR_OR = auto()

    # Literals and identifiers
    IDENTIFIER = auto()
    INTEGER = auto()

    # Keywords
    INT = auto()
    BOOL = auto()
    IF = auto()
    ELSE = auto()
    WHILE = auto()
    PRINT = auto()
    TRUE = auto()
    FALSE = auto()

    EOF = auto()


@dataclass(frozen=True)
class Token:
    """A lexical token and its source location."""

    type: TokenType
    lexeme: str
    literal: Optional[Any]
    line: int
    column: int

    def __str__(self) -> str:
        return (
            f"Token({self.type.name}, {self.lexeme!r}, "
            f"literal={self.literal!r}, line={self.line}, column={self.column})"
        )


KEYWORDS = {
    "int": TokenType.INT,
    "bool": TokenType.BOOL,
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "while": TokenType.WHILE,
    "print": TokenType.PRINT,
    "true": TokenType.TRUE,
    "false": TokenType.FALSE,
}
