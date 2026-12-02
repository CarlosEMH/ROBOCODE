"""Headless tests for game levels and the compiler-to-game bridge."""

import tempfile
import unittest
from pathlib import Path

from compiler import RobotEvent, RobotState
from game.controller import compile_and_prepare
from game.levels import LEVELS, project_root
from game.world import reached_goal, validate_event


class GameBridgeTests(unittest.TestCase):
    def test_all_level_programs_compile_and_reach_their_goals(self):
        root = project_root()
        with tempfile.TemporaryDirectory() as temporary:
            for level in LEVELS:
                with self.subTest(level=level.level_id):
                    source = (root / level.source_file).read_text(encoding="utf-8")
                    output = Path(temporary) / f"level_{level.level_id}.tac"
                    prepared = compile_and_prepare(source, level, output)
                    self.assertTrue(output.exists())
                    self.assertGreater(len(prepared.tac_program), 0)

                    robot = level.initial_robot
                    for event in prepared.result.robot_events:
                        validation = validate_event(level, robot, event)
                        self.assertTrue(validation.valid, validation.reason)
                        robot = RobotState(event.x, event.y, event.direction)
                    self.assertTrue(reached_goal(level, robot))

    def test_wall_collision_is_rejected(self):
        level = LEVELS[0]
        previous = level.initial_robot
        event = RobotEvent("MOVE", 3, 6, "NORTH", 10)
        validation = validate_event(level, previous, event)
        self.assertFalse(validation.valid)
        self.assertIn("wall", validation.reason.lower())

    def test_grid_boundary_is_rejected(self):
        level = LEVELS[0]
        previous = RobotState(0, 0, "NORTH")
        event = RobotEvent("MOVE", 0, -1, "NORTH", 1)
        validation = validate_event(level, previous, event)
        self.assertFalse(validation.valid)
        self.assertIn("edge", validation.reason.lower())

    def test_turn_does_not_change_position(self):
        level = LEVELS[0]
        previous = level.initial_robot
        event = RobotEvent("TURN_RIGHT", previous.x, previous.y, "EAST", 4)
        self.assertTrue(validate_event(level, previous, event).valid)

    def test_move_must_advance_one_cell(self):
        level = LEVELS[0]
        previous = level.initial_robot
        event = RobotEvent("MOVE", previous.x + 2, previous.y, "EAST", 7)
        validation = validate_event(level, previous, event)
        self.assertFalse(validation.valid)
        self.assertIn("exactly one cell", validation.reason)


if __name__ == "__main__":
    unittest.main()
