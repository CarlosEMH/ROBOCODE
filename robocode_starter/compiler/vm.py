"""TAC parser and interpreter for MiniBot.

The interpreter is deliberately independent of the graphical game. Robot
commands update an in-memory RobotState and optionally notify a callback, so a
future Tkinter game can reuse this runtime without changing the compiler.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple, Union

from .tac import Instruction, TACProgram


Value = Union[int, bool]
_IDENTIFIER = r"[A-Za-z_][A-Za-z0-9_$]*"
_OPERAND = rf"(?:true|false|-?\d+|{_IDENTIFIER})"
_VALID_BINARY_OPERATORS = {"+", "-", "*", "/", "<", "<=", ">", ">=", "==", "!="}
_VALID_UNARY_OPERATORS = {"-", "!"}
_TEMPORARY_RE = re.compile(r"t\d+\Z")
_IDENTIFIER_RE = re.compile(rf"{_IDENTIFIER}\Z")


class TACParseError(Exception):
    """Raised when a text .tac file contains an invalid instruction."""

    def __init__(self, message: str, line: int) -> None:
        self.message = message
        self.line = line
        super().__init__(f"TAC parse error at line {line}: {message}")


class TACRuntimeError(Exception):
    """A runtime failure annotated with the TAC instruction number."""

    def __init__(self, message: str, instruction: Optional[int] = None) -> None:
        self.message = message
        self.instruction = instruction
        if instruction is None:
            rendered = f"TAC runtime error: {message}"
        else:
            rendered = f"TAC runtime error at instruction {instruction}: {message}"
        super().__init__(rendered)


@dataclass
class RobotState:
    """Logical robot position; x grows east and y grows south."""

    x: int = 0
    y: int = 0
    direction: str = "NORTH"

    def __post_init__(self) -> None:
        self.direction = self.direction.upper()
        if self.direction not in ("NORTH", "EAST", "SOUTH", "WEST"):
            raise ValueError(
                "Robot direction must be NORTH, EAST, SOUTH, or WEST"
            )

    def copy(self) -> "RobotState":
        return RobotState(self.x, self.y, self.direction)


@dataclass(frozen=True)
class RobotEvent:
    """Snapshot emitted after one robot action."""

    action: str
    x: int
    y: int
    direction: str
    instruction: int


@dataclass
class ExecutionResult:
    """Values and observable effects produced by one TAC execution."""

    variables: Dict[str, Optional[Value]]
    temporaries: Dict[str, Value]
    output: List[str]
    robot: RobotState
    robot_events: List[RobotEvent]
    instructions_executed: int

    @property
    def output_text(self) -> str:
        return "\n".join(self.output)


@dataclass(frozen=True)
class _ParsedInstruction:
    instruction: Instruction
    line: int


class TACInterpreter:
    """Execute a MiniBot TAC program with bounded execution.

    Integer division truncates toward zero. Declared variables begin
    uninitialized; reading one before assignment raises TACRuntimeError. The
    max_steps limit prevents accidental infinite loops.

    The optional on_robot_action callback receives a RobotEvent after each
    MOVE, TURN_LEFT, or TURN_RIGHT instruction. The optional on_instruction
    callback receives (instruction_number, Instruction, RobotState snapshot)
    after every executed instruction; this is useful for tracing or a future
    step-by-step graphical runner.
    """

    def __init__(
        self,
        max_steps: int = 100_000,
        robot: Optional[RobotState] = None,
        on_robot_action: Optional[Callable[[RobotEvent], None]] = None,
        on_instruction: Optional[Callable[[int, Instruction, RobotState], None]] = None,
    ) -> None:
        if not isinstance(max_steps, int) or isinstance(max_steps, bool) or max_steps < 1:
            raise ValueError("max_steps must be a positive integer")
        self.max_steps = max_steps
        self.initial_robot = robot.copy() if robot is not None else RobotState()
        self.on_robot_action = on_robot_action
        self.on_instruction = on_instruction

    def run(
        self,
        program: Union[TACProgram, str, Path, Iterable[Instruction]],
    ) -> ExecutionResult:
        """Run a TACProgram, TAC text string, .tac path, or instruction iterable."""
        instructions = self._normalize_program(program)
        self._validate_instructions(instructions)
        labels = self._build_label_table(instructions)
        self._validate_jump_targets(instructions, labels)

        values: Dict[str, Optional[Value]] = {}
        declared_types: Dict[str, str] = {}
        output: List[str] = []
        robot = self.initial_robot.copy()
        events: List[RobotEvent] = []
        pc = 0
        executed = 0

        while pc < len(instructions):
            if executed >= self.max_steps:
                raise TACRuntimeError(
                    f"execution limit of {self.max_steps} instructions exceeded; "
                    "the program may contain an infinite loop",
                    pc + 1,
                )

            current = instructions[pc]
            instruction = current.instruction
            op = instruction.opcode
            args = instruction.operands
            instruction_number = pc + 1
            executed += 1
            next_pc = pc + 1

            try:
                if op == "DECLARE":
                    name, var_type = args
                    previous_type = declared_types.get(name)
                    if previous_type is not None and previous_type != var_type:
                        raise TACRuntimeError(
                            f"storage '{name}' was declared with conflicting types",
                            instruction_number,
                        )
                    # A declaration inside a loop is reached on every
                    # iteration; re-entry resets that lexical storage slot.
                    declared_types[name] = var_type
                    values[name] = None

                elif op == "ASSIGN":
                    destination, source = args
                    value = self._read_operand(source, values, instruction_number)
                    self._write_destination(destination, value, values, declared_types, instruction_number)

                elif op == "BINARY":
                    destination, left_operand, operator, right_operand = args
                    left = self._read_operand(left_operand, values, instruction_number)
                    right = self._read_operand(right_operand, values, instruction_number)
                    value = self._evaluate_binary(left, operator, right, instruction_number)
                    self._write_destination(destination, value, values, declared_types, instruction_number)

                elif op == "UNARY":
                    destination, operator, operand = args
                    value = self._read_operand(operand, values, instruction_number)
                    result = self._evaluate_unary(operator, value, instruction_number)
                    self._write_destination(destination, result, values, declared_types, instruction_number)

                elif op == "LABEL":
                    pass

                elif op == "GOTO":
                    next_pc = labels[args[0]]

                elif op in ("IF_TRUE", "IF_FALSE"):
                    condition = self._read_operand(args[0], values, instruction_number)
                    if not isinstance(condition, bool):
                        raise TACRuntimeError(
                            f"{op} requires a Boolean value, received {self._type_name(condition)}",
                            instruction_number,
                        )
                    should_jump = condition if op == "IF_TRUE" else not condition
                    if should_jump:
                        next_pc = labels[args[1]]

                elif op == "PRINT":
                    value = self._read_operand(args[0], values, instruction_number)
                    output.append(self._format_value(value))

                elif op in ("MOVE", "TURN_LEFT", "TURN_RIGHT"):
                    self._apply_robot_action(op, robot)
                    event = RobotEvent(
                        action=op,
                        x=robot.x,
                        y=robot.y,
                        direction=robot.direction,
                        instruction=instruction_number,
                    )
                    events.append(event)
                    if self.on_robot_action is not None:
                        self.on_robot_action(event)

                else:  # Defensive: validation should have caught this first.
                    raise TACRuntimeError(f"unsupported opcode '{op}'", instruction_number)

            except TACRuntimeError:
                raise
            except (ArithmeticError, TypeError, ValueError) as error:
                raise TACRuntimeError(str(error), instruction_number) from error

            if self.on_instruction is not None:
                self.on_instruction(instruction_number, instruction, robot.copy())
            pc = next_pc

        variables = {name: values.get(name) for name in declared_types}
        temporaries = {
            name: value
            for name, value in values.items()
            if _TEMPORARY_RE.fullmatch(name) and name not in declared_types and value is not None
        }
        return ExecutionResult(
            variables=variables,
            temporaries=temporaries,
            output=output,
            robot=robot,
            robot_events=events,
            instructions_executed=executed,
        )

    @staticmethod
    def _normalize_program(
        program: Union[TACProgram, str, Path, Iterable[Instruction]],
    ) -> Tuple[_ParsedInstruction, ...]:
        if isinstance(program, TACProgram):
            return tuple(_ParsedInstruction(item, index + 1) for index, item in enumerate(program.instructions))
        if isinstance(program, Path):
            try:
                text = program.read_text(encoding="utf-8")
            except OSError as error:
                raise TACParseError(f"cannot read '{program}': {error}", 1) from error
            return _parse_tac_with_lines(text)
        if isinstance(program, str):
            # A string is treated as TAC source, not as a filename. Use Path
            # explicitly for file execution to avoid ambiguous behavior.
            return _parse_tac_with_lines(program)
        try:
            return tuple(_ParsedInstruction(item, index + 1) for index, item in enumerate(program))
        except TypeError as error:
            raise TypeError("program must be TACProgram, TAC text, Path, or Instruction iterable") from error

    @staticmethod
    def _validate_instructions(instructions: Sequence[_ParsedInstruction]) -> None:
        arities = {
            "DECLARE": 2,
            "ASSIGN": 2,
            "BINARY": 4,
            "UNARY": 3,
            "LABEL": 1,
            "GOTO": 1,
            "IF_TRUE": 2,
            "IF_FALSE": 2,
            "PRINT": 1,
            "MOVE": 0,
            "TURN_LEFT": 0,
            "TURN_RIGHT": 0,
        }
        for item in instructions:
            instruction = item.instruction
            op, args, line = instruction.opcode, instruction.operands, item.line
            if op not in arities:
                raise TACParseError(f"unknown instruction '{op}'", line)
            if len(args) != arities[op]:
                raise TACParseError(
                    f"instruction '{op}' expects {arities[op]} operand(s), received {len(args)}",
                    line,
                )
            if op == "DECLARE":
                if not _IDENTIFIER_RE.fullmatch(args[0]):
                    raise TACParseError(f"invalid storage name '{args[0]}'", line)
                if args[1] not in ("int", "bool"):
                    raise TACParseError(f"unsupported declared type '{args[1]}'", line)
            elif op in ("ASSIGN",):
                TACInterpreter._require_identifier(args[0], "destination", line)
                TACInterpreter._require_operand(args[1], line)
            elif op == "BINARY":
                TACInterpreter._require_identifier(args[0], "destination", line)
                TACInterpreter._require_operand(args[1], line)
                TACInterpreter._require_operand(args[3], line)
                if args[2] not in _VALID_BINARY_OPERATORS:
                    raise TACParseError(f"unsupported binary operator '{args[2]}'", line)
            elif op == "UNARY":
                TACInterpreter._require_identifier(args[0], "destination", line)
                if args[1] not in _VALID_UNARY_OPERATORS:
                    raise TACParseError(f"unsupported unary operator '{args[1]}'", line)
                TACInterpreter._require_operand(args[2], line)
            elif op in ("LABEL", "GOTO"):
                TACInterpreter._require_identifier(args[0], "label", line)
            elif op in ("IF_TRUE", "IF_FALSE"):
                TACInterpreter._require_operand(args[0], line)
                TACInterpreter._require_identifier(args[1], "label", line)
            elif op == "PRINT":
                TACInterpreter._require_operand(args[0], line)

    @staticmethod
    def _require_identifier(value: str, role: str, line: int) -> None:
        if not _IDENTIFIER_RE.fullmatch(value):
            raise TACParseError(f"invalid {role} '{value}'", line)

    @staticmethod
    def _require_operand(value: str, line: int) -> None:
        if value not in ("true", "false") and not re.fullmatch(r"-?\d+", value) and not _IDENTIFIER_RE.fullmatch(value):
            raise TACParseError(f"invalid operand '{value}'", line)

    @staticmethod
    def _build_label_table(instructions: Sequence[_ParsedInstruction]) -> Dict[str, int]:
        labels: Dict[str, int] = {}
        for index, item in enumerate(instructions):
            if item.instruction.opcode == "LABEL":
                name = item.instruction.operands[0]
                if name in labels:
                    raise TACParseError(f"duplicate label '{name}'", item.line)
                labels[name] = index
        return labels

    @staticmethod
    def _validate_jump_targets(
        instructions: Sequence[_ParsedInstruction], labels: Dict[str, int]
    ) -> None:
        for item in instructions:
            instruction = item.instruction
            if instruction.opcode == "GOTO":
                target = instruction.operands[0]
            elif instruction.opcode in ("IF_TRUE", "IF_FALSE"):
                target = instruction.operands[1]
            else:
                continue
            if target not in labels:
                raise TACParseError(f"jump references undefined label '{target}'", item.line)

    @staticmethod
    def _read_operand(operand: str, values: Dict[str, Optional[Value]], instruction: int) -> Value:
        if operand == "true":
            return True
        if operand == "false":
            return False
        if re.fullmatch(r"-?\d+", operand):
            return int(operand)
        if operand not in values:
            raise TACRuntimeError(f"storage '{operand}' is used before declaration or assignment", instruction)
        value = values[operand]
        if value is None:
            raise TACRuntimeError(f"variable '{operand}' is read before it is assigned", instruction)
        return value

    @staticmethod
    def _write_destination(
        destination: str,
        value: Value,
        values: Dict[str, Optional[Value]],
        declared_types: Dict[str, str],
        instruction: int,
    ) -> None:
        expected = declared_types.get(destination)
        if expected is None and not _TEMPORARY_RE.fullmatch(destination):
            raise TACRuntimeError(
                f"destination '{destination}' is neither declared storage nor a temporary",
                instruction,
            )
        if expected == "int" and (not isinstance(value, int) or isinstance(value, bool)):
            raise TACRuntimeError(f"cannot store Boolean value in integer variable '{destination}'", instruction)
        if expected == "bool" and not isinstance(value, bool):
            raise TACRuntimeError(f"cannot store integer value in Boolean variable '{destination}'", instruction)
        values[destination] = value

    @staticmethod
    def _evaluate_binary(left: Value, operator: str, right: Value, instruction: int) -> Value:
        if operator in ("+", "-", "*", "/", "<", "<=", ">", ">="):
            if not TACInterpreter._is_int(left) or not TACInterpreter._is_int(right):
                raise TACRuntimeError(f"operator '{operator}' requires integer operands", instruction)
            if operator == "+":
                return left + right
            if operator == "-":
                return left - right
            if operator == "*":
                return left * right
            if operator == "/":
                if right == 0:
                    raise TACRuntimeError("division by zero", instruction)
                quotient = abs(left) // abs(right)
                return -quotient if (left < 0) != (right < 0) else quotient
            if operator == "<":
                return left < right
            if operator == "<=":
                return left <= right
            if operator == ">":
                return left > right
            return left >= right

        if operator in ("==", "!="):
            if type(left) is not type(right):
                raise TACRuntimeError(f"operator '{operator}' requires operands of the same type", instruction)
            equal = left == right
            return equal if operator == "==" else not equal

        raise TACRuntimeError(f"unsupported binary operator '{operator}'", instruction)

    @staticmethod
    def _evaluate_unary(operator: str, value: Value, instruction: int) -> Value:
        if operator == "-":
            if not TACInterpreter._is_int(value):
                raise TACRuntimeError("unary '-' requires an integer operand", instruction)
            return -value
        if operator == "!":
            if not isinstance(value, bool):
                raise TACRuntimeError("unary '!' requires a Boolean operand", instruction)
            return not value
        raise TACRuntimeError(f"unsupported unary operator '{operator}'", instruction)

    @staticmethod
    def _is_int(value: Value) -> bool:
        return isinstance(value, int) and not isinstance(value, bool)

    @staticmethod
    def _type_name(value: Value) -> str:
        return "bool" if isinstance(value, bool) else "int"

    @staticmethod
    def _format_value(value: Value) -> str:
        if isinstance(value, bool):
            return "true" if value else "false"
        return str(value)

    @staticmethod
    def _apply_robot_action(opcode: str, robot: RobotState) -> None:
        directions = ("NORTH", "EAST", "SOUTH", "WEST")
        index = directions.index(robot.direction)
        if opcode == "TURN_LEFT":
            robot.direction = directions[(index - 1) % 4]
        elif opcode == "TURN_RIGHT":
            robot.direction = directions[(index + 1) % 4]
        elif opcode == "MOVE":
            offsets = {
                "NORTH": (0, -1),
                "EAST": (1, 0),
                "SOUTH": (0, 1),
                "WEST": (-1, 0),
            }
            dx, dy = offsets[robot.direction]
            robot.x += dx
            robot.y += dy


def parse_tac(source: str) -> TACProgram:
    """Parse TAC text and return its structured TACProgram representation."""
    parsed = _parse_tac_with_lines(source)
    return TACProgram(tuple(item.instruction for item in parsed))


def _parse_tac_with_lines(source: str) -> Tuple[_ParsedInstruction, ...]:
    """Internal line-preserving parser used to produce precise diagnostics."""
    if not isinstance(source, str):
        raise TypeError("TAC source must be a string")

    parsed: List[_ParsedInstruction] = []
    for line_number, raw_line in enumerate(source.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith("//"):
            continue

        instruction: Optional[Instruction] = None
        match = re.fullmatch(rf"DECLARE\s+({_IDENTIFIER})\s*:\s*(int|bool)", line)
        if match:
            instruction = Instruction("DECLARE", match.groups())

        if instruction is None:
            match = re.fullmatch(rf"({_IDENTIFIER})\s*=\s*({_OPERAND})\s*({_VALID_OPERATOR_PATTERN})\s*({_OPERAND})", line)
            if match:
                destination, left, operator, right = match.groups()
                instruction = Instruction("BINARY", (destination, left, operator, right))

        if instruction is None:
            match = re.fullmatch(rf"({_IDENTIFIER})\s*=\s*([!-])\s*({_OPERAND})", line)
            if match:
                destination, operator, operand = match.groups()
                instruction = Instruction("UNARY", (destination, operator, operand))

        if instruction is None:
            match = re.fullmatch(rf"({_IDENTIFIER})\s*=\s*({_OPERAND})", line)
            if match:
                instruction = Instruction("ASSIGN", match.groups())

        if instruction is None:
            match = re.fullmatch(rf"({_IDENTIFIER}):", line)
            if match:
                instruction = Instruction("LABEL", match.groups())

        if instruction is None:
            match = re.fullmatch(rf"GOTO\s+({_IDENTIFIER})", line)
            if match:
                instruction = Instruction("GOTO", match.groups())

        if instruction is None:
            match = re.fullmatch(rf"(IF_TRUE|IF_FALSE)\s+({_OPERAND})\s+GOTO\s+({_IDENTIFIER})", line)
            if match:
                instruction = Instruction(match.group(1), (match.group(2), match.group(3)))

        if instruction is None:
            match = re.fullmatch(rf"PRINT\s+({_OPERAND})", line)
            if match:
                instruction = Instruction("PRINT", match.groups())

        if instruction is None and line in ("MOVE", "TURN_LEFT", "TURN_RIGHT"):
            instruction = Instruction(line)

        if instruction is None:
            raise TACParseError(f"unrecognized or malformed instruction: {line!r}", line_number)
        parsed.append(_ParsedInstruction(instruction, line_number))

    return tuple(parsed)


def load_tac(path: Union[str, Path]) -> TACProgram:
    """Read a .tac file and return its structured TACProgram representation."""
    tac_path = Path(path)
    try:
        source = tac_path.read_text(encoding="utf-8")
    except OSError as error:
        raise TACParseError(f"cannot read '{tac_path}': {error}", 1) from error
    return parse_tac(source)


def run_tac(
    program: Union[TACProgram, str, Path, Iterable[Instruction]],
    max_steps: int = 100_000,
    robot: Optional[RobotState] = None,
) -> ExecutionResult:
    """Convenience function for one TAC execution."""
    return TACInterpreter(max_steps=max_steps, robot=robot).run(program)


# Operators are ordered longest-first so <=, >=, ==, and != are not split.
_VALID_OPERATOR_PATTERN = r"(?:<=|>=|==|!=|<|>|\+|-|\*|/)"
