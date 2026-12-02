"""Compile a MiniBot .src file through semantic analysis and TAC generation."""

import argparse
from pathlib import Path

from compiler import analyze, generate_tac, parse, tokenize


def main() -> int:
    cli = argparse.ArgumentParser(
        description="Compile a MiniBot source file and emit Three-Address Code (TAC)."
    )
    cli.add_argument("source", nargs="?", default="examples/level_01.src",
                     help="Path to a MiniBot .src source file")
    cli.add_argument("-o", "--output", default=None,
                     help="Output .tac path (default: output/<source-name>.tac)")
    cli.add_argument("--tokens", action="store_true", help="Print lexer tokens")
    args = cli.parse_args()

    source_path = Path(args.source)
    if not source_path.is_file():
        cli.error(f"Source file not found: {source_path}")

    output_path = Path(args.output) if args.output else Path("output") / f"{source_path.stem}.tac"
    source = source_path.read_text(encoding="utf-8")

    try:
        tokens = tokenize(source)
        syntax_tree = parse(tokens)
        semantic_result = analyze(syntax_tree)
        tac_program = generate_tac(syntax_tree)
    except Exception as error:
        print(error)
        return 1

    if output_path.suffix.lower() != ".tac":
        cli.error("The output file must use the .tac extension")

    if args.tokens:
        print("=== TOKENS ===")
        for token in tokens:
            print(token)

    written_path = tac_program.write(output_path)
    print("=== COMPILATION RESULT ===")
    print("Lexical analysis: OK")
    print("Syntax analysis: OK")
    print("Semantic analysis: OK")
    print("Code generation: OK")
    print(f"Declared global variables: {len(semantic_result.global_symbols)}")
    print(f"TAC instructions: {len(tac_program)}")
    print(f"Output file: {written_path}")
    print("=== GENERATED TAC ===")
    print(tac_program.render(), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
