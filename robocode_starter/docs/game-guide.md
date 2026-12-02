# ROBOCODE — Graphical Game Guide

## Launch the game

From the project root, run:

```bash
python play_robocode.py
```

ROBOCODE uses Python's Tkinter GUI toolkit and has no third-party Python package dependencies. On some Linux distributions, Tkinter may need to be installed through the operating system package manager (for example, `python3-tk`).

## Interface

- **Level selector:** switches between the three included grid puzzles.
- **Game World:** shows the robot, walls, starting tile, destination, and the robot's movement trail.
- **MiniBot Editor:** edit the current level's `.src` program. The editor includes basic syntax coloring and line numbers.
- **Check & Compile:** runs lexical analysis, parsing, semantic analysis, and TAC generation. The generated program is saved under `output/` and can be viewed in the Generated TAC tab.
- **Run:** replays the robot actions automatically. Select Run again to pause or resume playback.
- **Step:** advances one robot action in the visual replay.
- **Reset:** returns the robot to the level's starting position and clears the current execution display without replacing the editor contents.
- **Output Console:** shows compiler stages, robot actions, runtime output, collisions, and mission results.

Keyboard shortcuts: `F5` runs or pauses playback, `F6` advances one robot action, and `Ctrl+Enter` compiles the current editor contents.

## Included levels

| Level | Main idea | Goal |
|---|---|---|
| 01 — First Steps | `while`, counter, turns | Reach the gold tile after moving north and east |
| 02 — Turn & Navigate | Basic movement and direction changes | Navigate a short route with two turns |
| 03 — Loop Master | Repeated movement with `while` | Reach the upper-right destination using loops |

Each level has a 9 × 9 grid, a starting coordinate and direction, a destination, and fixed wall tiles. The robot starts at the level-defined state; MiniBot coordinates use x increasing east and y increasing south.

## Execution model

The graphical layer calls the existing compiler pipeline (`tokenize`, `parse`, `analyze`, `generate_tac`) and then uses `TACInterpreter` to evaluate the TAC program from the selected level's starting robot state. The interpreter returns `RobotEvent` snapshots. The game replays those robot events at a readable animation speed and checks each event against the current board's boundaries and walls before displaying it.

The **Step** button advances one recorded robot action in this visual replay. The current version evaluates the TAC program before replay begins; it does not yet suspend the interpreter after each individual TAC instruction. The game engine is separate from the compiler and does not change MiniBot or TAC semantics.

A mission is complete when the program finishes all robot actions and the robot ends on the destination tile. Moving outside the grid or into a wall stops the visual replay and reports a collision.

## Tests

Run all compiler, runtime, and headless game-bridge tests from the project root:

```bash
python -m unittest discover -s tests -v
```

The game tests verify that all included level programs compile, their robot paths avoid walls and boundaries, and invalid movement events are rejected. The Tkinter window itself requires a graphical desktop session.
