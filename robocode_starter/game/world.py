"""Small, UI-independent helpers for validating robot movement on a level."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

from compiler import RobotEvent, RobotState

from .levels import Level


@dataclass(frozen=True)
class MoveValidation:
    valid: bool
    reason: str = ""


def validate_event(level: Level, previous: RobotState, event: RobotEvent) -> MoveValidation:
    """Check an interpreter event against board boundaries and walls."""
    if not level.contains(event.x, event.y):
        return MoveValidation(False, f"The robot reached the edge of the grid at ({event.x}, {event.y}).")
    if level.is_wall(event.x, event.y):
        return MoveValidation(False, f"The robot hit a wall at ({event.x}, {event.y}).")
    if event.action == "MOVE":
        if (event.x, event.y) == (previous.x, previous.y):
            return MoveValidation(False, "MOVE did not change the robot position.")
        distance = abs(event.x - previous.x) + abs(event.y - previous.y)
        if distance != 1:
            return MoveValidation(False, "A MOVE instruction must advance exactly one cell.")
    elif (event.x, event.y) != (previous.x, previous.y):
        return MoveValidation(False, "A turn instruction must not change the robot position.")
    return MoveValidation(True)


def reached_goal(level: Level, robot: RobotState) -> bool:
    return level.is_goal(robot.x, robot.y)
