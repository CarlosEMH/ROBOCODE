"""Three-Address Code (TAC) data structures for MiniBot.

The structured Instruction objects are the canonical representation. Their
text rendering is deterministic and is suitable for writing .tac artifacts.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Tuple, Union


@dataclass(frozen=True)
class Instruction:
    """One TAC instruction, represented by an opcode and string operands."""

    opcode: str
    operands: Tuple[str, ...] = ()

    def render(self) -> str:
        op = self.opcode
        args = self.operands

        if op == "DECLARE":
            return f"DECLARE {args[0]} : {args[1]}"
        if op == "ASSIGN":
            return f"{args[0]} = {args[1]}"
        if op == "BINARY":
            return f"{args[0]} = {args[1]} {args[2]} {args[3]}"
        if op == "UNARY":
            return f"{args[0]} = {args[1]}{args[2]}"
        if op == "LABEL":
            return f"{args[0]}:"
        if op == "GOTO":
            return f"GOTO {args[0]}"
        if op in ("IF_TRUE", "IF_FALSE"):
            return f"{op} {args[0]} GOTO {args[1]}"
        if op == "PRINT":
            return f"PRINT {args[0]}"
        if op in ("MOVE", "TURN_LEFT", "TURN_RIGHT"):
            return op

        raise ValueError(f"Cannot render unknown TAC opcode: {op}")


@dataclass
class TACProgram:
    """A complete sequence of TAC instructions."""

    instructions: Tuple[Instruction, ...]

    def render(self) -> str:
        """Return the complete TAC program as plain text."""
        if not self.instructions:
            return ""
        return "\n".join(instruction.render() for instruction in self.instructions) + "\n"

    def write(self, path: Union[str, Path]) -> Path:
        """Write the TAC program to a UTF-8 .tac file and return its path."""
        output_path = Path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(self.render(), encoding="utf-8")
        return output_path

    def __iter__(self) -> Iterable[Instruction]:
        return iter(self.instructions)

    def __len__(self) -> int:
        return len(self.instructions)
