"""Run MiniBot's lexer, parser, and semantic analyzer on a .src file."""

import argparse
from pathlib import Path

from compiler import SemanticError, analyze, parse, tokenize


def main() -> int:
    cli = argparse.ArgumentParser(
        description="Tokenize, parse, and semantically analyze a MiniBot source file."
    )
    cli.add_argument("source", nargs="?", default="examples/level_01.src", help="Path to a .src file")
    cli.add_argument("--tokens", action="store_true", help="Print the token stream")
    args = cli.parse_args()

    source_path = Path(args.source)
    if not source_path.is_file():
        cli.error(f"Source file not found: {source_path}")

    source = source_path.read_text(encoding="utf-8")
    try:
        tokens = tokenize(source)
        program = parse(tokens)
        result = analyze(program)
    except Exception as error:
        print(error)
        return 1

    if args.tokens:
        print("=== TOKENS ===")
        for token in tokens:
            print(token)

    print("=== FRONTEND RESULT ===")
    print("Lexical analysis: OK")
    print("Syntax analysis: OK (AST created successfully)")
    print("Semantic analysis: OK")
    print("=== GLOBAL SYMBOL TABLE ===")
    if result.global_symbols:
        for name, var_type in sorted(result.global_symbols.items()):
            print(f"{name}: {var_type}")
    else:
        print("(empty)")
    print(f"Total declarations (including nested scopes): {len(result.symbols)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
