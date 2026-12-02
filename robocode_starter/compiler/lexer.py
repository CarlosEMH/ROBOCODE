"""Lexer (scanner) for MiniBot.

Supported comments:
    // line comment
    /* block comment */

Identifiers follow [a-zA-Z_][a-zA-Z0-9_]* and integers follow [0-9]+.
"""

from typing import List

from .tokens import KEYWORDS, Token, TokenType


class LexerError(Exception):
    """An error found while converting source text into tokens."""

    def __init__(self, message: str, line: int, column: int) -> None:
        self.message = message
        self.line = line
        self.column = column
        super().__init__(str(self))

    def __str__(self) -> str:
        return f"Lexer error at line {self.line}, column {self.column}: {self.message}"


class Lexer:
    def __init__(self, source: str) -> None:
        self.source = source
        self.tokens: List[Token] = []
        self.start = 0
        self.current = 0
        self.line = 1
        self.column = 1
        self.start_line = 1
        self.start_column = 1

    def scan_tokens(self) -> List[Token]:
        while not self._is_at_end():
            self.start = self.current
            self.start_line = self.line
            self.start_column = self.column
            self._scan_token()

        self.tokens.append(Token(TokenType.EOF, "", None, self.line, self.column))
        return self.tokens

    def _scan_token(self) -> None:
        char = self._advance()

        single_char_tokens = {
            "+": TokenType.PLUS,
            "-": TokenType.MINUS,
            "*": TokenType.STAR,
            ";": TokenType.SEMICOLON,
            ",": TokenType.COMMA,
            "(": TokenType.LEFT_PAREN,
            ")": TokenType.RIGHT_PAREN,
            "{": TokenType.LEFT_BRACE,
            "}": TokenType.RIGHT_BRACE,
        }
        if char in single_char_tokens:
            self._add_token(single_char_tokens[char])
            return

        if char == "!":
            self._add_token(TokenType.BANG_EQUAL if self._match("=") else TokenType.BANG)
        elif char == "=":
            self._add_token(TokenType.EQUAL_EQUAL if self._match("=") else TokenType.EQUAL)
        elif char == "<":
            self._add_token(TokenType.LESS_EQUAL if self._match("=") else TokenType.LESS)
        elif char == ">":
            self._add_token(TokenType.GREATER_EQUAL if self._match("=") else TokenType.GREATER)
        elif char == "&":
            if not self._match("&"):
                raise LexerError("A single '&' is not supported; use '&&'.", self.start_line, self.start_column)
            self._add_token(TokenType.AND_AND)
        elif char == "|":
            if not self._match("|"):
                raise LexerError("A single '|' is not supported; use '||'.", self.start_line, self.start_column)
            self._add_token(TokenType.OR_OR)
        elif char == "/":
            if self._match("/"):
                self._line_comment()
            elif self._match("*"):
                self._block_comment()
            else:
                self._add_token(TokenType.SLASH)
        elif char in (" ", "\r", "\t", "\n"):
            # _advance already updates line and column.
            return
        elif self._is_ascii_digit(char):
            self._number()
        elif self._is_ascii_alpha(char) or char == "_":
            self._identifier()
        else:
            raise LexerError(f"Unexpected character {char!r}.", self.start_line, self.start_column)

    def _line_comment(self) -> None:
        while not self._is_at_end() and self._peek() != "\n":
            self._advance()

    def _block_comment(self) -> None:
        while not self._is_at_end():
            if self._peek() == "*" and self._peek_next() == "/":
                self._advance()
                self._advance()
                return
            self._advance()

        raise LexerError("Unterminated block comment.", self.start_line, self.start_column)

    def _number(self) -> None:
        while self._is_ascii_digit(self._peek()):
            self._advance()
        text = self.source[self.start:self.current]
        self._add_token(TokenType.INTEGER, int(text))

    def _identifier(self) -> None:
        while self._is_ascii_alpha(self._peek()) or self._is_ascii_digit(self._peek()) or self._peek() == "_":
            self._advance()
        text = self.source[self.start:self.current]
        token_type = KEYWORDS.get(text, TokenType.IDENTIFIER)
        literal = True if token_type == TokenType.TRUE else False if token_type == TokenType.FALSE else None
        self._add_token(token_type, literal)

    def _add_token(self, token_type: TokenType, literal=None) -> None:
        lexeme = self.source[self.start:self.current]
        self.tokens.append(Token(token_type, lexeme, literal, self.start_line, self.start_column))

    def _advance(self) -> str:
        char = self.source[self.current]
        self.current += 1
        if char == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return char

    def _match(self, expected: str) -> bool:
        if self._is_at_end() or self.source[self.current] != expected:
            return False
        self._advance()
        return True

    def _peek(self) -> str:
        if self._is_at_end():
            return "\0"
        return self.source[self.current]

    def _peek_next(self) -> str:
        if self.current + 1 >= len(self.source):
            return "\0"
        return self.source[self.current + 1]

    def _is_at_end(self) -> bool:
        return self.current >= len(self.source)

    @staticmethod
    def _is_ascii_digit(char: str) -> bool:
        return "0" <= char <= "9"

    @staticmethod
    def _is_ascii_alpha(char: str) -> bool:
        return "a" <= char <= "z" or "A" <= char <= "Z"


def tokenize(source: str) -> List[Token]:
    """Convenience function: scan source and return its token list."""
    return Lexer(source).scan_tokens()
