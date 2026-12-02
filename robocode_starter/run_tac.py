"""Run a compiled MiniBot .tac file."""

import argparse
from pathlib import Path

from compiler import RobotState, TACInterpreter, TACParseError, TACRuntimeError


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Execute a MiniBot Three-Address Code (.tac) file."
    )
    parser.add_argument("tac_file", nargs="?", default="output/level_01.tac",
                        help="Path to the TAC file (default: output/level_01.tac)")
    parser.add_argument("--max-steps", type=int, default=100_000,
                        help="Maximum number of TAC instructions to execute")
    parser.add_argument("--x", type=int, default=0, help="Robot starting x coordinate")
    parser.add_argument("--y", type=int, default=0, help="Robot starting y coordinate")
    parser.add_argument("--direction", choices=("NORTH", "EAST", "SOUTH", "WEST"),
                        default="NORTH", help="Robot starting direction")
    parser.add_argument("--trace", action="store_true",
                        help="Print each robot action and its resulting state")
    args = parser.parse_args()

    tac_path = Path(args.tac_file)
    if not tac_path.is_file():
        parser.error(f"TAC file not found: {tac_path}. Compile a .src file first.")

    try:
        runtime = TACInterpreter(
            max_steps=args.max_steps,
            robot=RobotState(args.x, args.y, args.direction),
        )
        result = runtime.run(tac_path)
    except (TACParseError, TACRuntimeError, ValueError) as error:
        print(error)
        return 1

    print("=== TAC EXECUTION RESULT ===")
    print(f"File: {tac_path}")
    print("Program output:")
    if result.output:
        for line in result.output:
            print(f"  {line}")
    else:
        print("  <no output>")
    print(f"Instructions executed: {result.instructions_executed}")
    print(f"Robot position: x={result.robot.x}, y={result.robot.y}")
    print(f"Robot direction: {result.robot.direction}")
    print(f"Robot actions: {len(result.robot_events)}")

    if result.variables:
        print("Variables:")
        for name, value in result.variables.items():
            rendered = "<uninitialized>" if value is None else str(value).lower() if isinstance(value, bool) else str(value)
            print(f"  {name} = {rendered}")

    if args.trace and result.robot_events:
        print("Robot action trace:")
        for event in result.robot_events:
            print(
                f"  TAC #{event.instruction}: {event.action} -> "
                f"(x={event.x}, y={event.y}), facing {event.direction}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
