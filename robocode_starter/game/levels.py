"""Game level definitions and board rules."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import FrozenSet, Tuple

from compiler import RobotState


@dataclass(frozen=True)
class Level:
    level_id: str
    title: str
    subtitle: str
    objective: str
    width: int
    height: int
    start: Tuple[int, int]
    direction: str
    goal: Tuple[int, int]
    walls: FrozenSet[Tuple[int, int]]
    source_file: str

    def contains(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height

    def is_wall(self, x: int, y: int) -> bool:
        return (x, y) in self.walls

    def is_goal(self, x: int, y: int) -> bool:
        return (x, y) == self.goal

    @property
    def initial_robot(self) -> RobotState:
        return RobotState(self.start[0], self.start[1], self.direction)


LEVELS = (
    Level(
        level_id="01",
        title="First Steps",
        subtitle="Have Fun !!!!!",
        objective="Guide the robot to the yellow energy tile.",
        width=9,
        height=9,
        start=(1, 7),
        direction="NORTH",
        goal=(3, 4),
        walls=frozenset({(3, 6), (4, 6), (4, 5), (0, 4), (2, 2), (6, 7), (6, 6), (7, 6)}),
        source_file="examples/level_01.src",
    ),
    Level(
        level_id="02",
        title="Turn & Navigate",
        subtitle="Read the map, plan the turns",
        objective="Move north, turn east, then face north again.",
        width=9,
        height=9,
        start=(1, 7),
        direction="NORTH",
        goal=(3, 4),
        walls=frozenset({(2, 7), (4, 5), (3, 6), (5, 6), (6, 2), (0, 2), (7, 7)}),
        source_file="examples/levels/level_02.src",
    ),
    Level(
        level_id="03",
        title="Loop Master",
        subtitle="Use repetition to write less code",
        objective="Use a while loop to reach the upper-right energy tile.",
        width=9,
        height=9,
        start=(1, 7),
        direction="NORTH",
        goal=(4, 3),
        walls=frozenset({(2, 6), (3, 6), (1, 2), (5, 4), (6, 4), (7, 7), (0, 3)}),
        source_file="examples/levels/level_03.src",
    ),
)


def get_level(level_id: str) -> Level:
    for level in LEVELS:
        if level.level_id == level_id:
            return level
    raise KeyError(f"Unknown level: {level_id}")


def project_root() -> Path:
    return Path(__file__).resolve().parent.parent
