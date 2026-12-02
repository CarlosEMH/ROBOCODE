"""MiniBot compiler components."""

from .lexer import Lexer, LexerError, tokenize
from .parser import Parser, ParserError, parse
from .semantic import SemanticAnalyzer, SemanticError, SemanticResult, Symbol, analyze
from .codegen import CodeGenerationError, TACCodeGenerator, generate_tac
from .tac import Instruction, TACProgram
from .vm import (
    ExecutionResult,
    RobotEvent,
    RobotState,
    TACInterpreter,
    TACParseError,
    TACRuntimeError,
    load_tac,
    parse_tac,
    run_tac,
)

__all__ = [
    "Lexer", "LexerError", "tokenize",
    "Parser", "ParserError", "parse",
    "SemanticAnalyzer", "SemanticError", "SemanticResult", "Symbol", "analyze",
    "CodeGenerationError", "TACCodeGenerator", "generate_tac",
    "Instruction", "TACProgram",
    "ExecutionResult", "RobotEvent", "RobotState", "TACInterpreter",
    "TACParseError", "TACRuntimeError", "load_tac", "parse_tac", "run_tac",
]
