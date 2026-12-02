"""Bridge between the MiniBot compiler/runtime and the graphical game."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from compiler import (
    ExecutionResult,
    RobotState,
    TACProgram,
    TACInterpreter,
    analyze,
    generate_tac,
    parse,
    tokenize,
)

from .levels import Level, project_root


@dataclass
class PreparedRun:
    """A verified TAC program and its recorded execution effects."""

    tac_program: TACProgram
    result: ExecutionResult
    output_path: Path
    token_count: int
    declaration_count: int


def compile_and_prepare(source: str, level: Level, output_path: Optional[Path] = None) -> PreparedRun:
    """Compile source and execute it in a virtual robot state.

    The interpreter is run independently from Tkinter. The GUI then replays
    the resulting RobotEvent snapshots at a human-friendly pace, while
    checking board boundaries and obstacles before displaying each move.
    """
    tokens = tokenize(source)
    syntax_tree = parse(tokens)
    semantic_result = analyze(syntax_tree)
    tac_program = generate_tac(syntax_tree)

    destination = output_path or (project_root() / "output" / f"level_{level.level_id}.tac")
    tac_program.write(destination)

    result = TACInterpreter(robot=level.initial_robot).run(tac_program)
    return PreparedRun(
        tac_program=tac_program,
        result=result,
        output_path=destination,
        token_count=len(tokens) - 1,  # Exclude EOF.
        declaration_count=len(semantic_result.symbols),
    )
