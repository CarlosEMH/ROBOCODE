import unittest
from pathlib import Path

from compiler import analyze, generate_tac, parse, tokenize


ROOT = Path(__file__).resolve().parents[1]


class TACGoldenExampleTests(unittest.TestCase):
    def _check_example(self, source_relative, expected_relative):
        source = (ROOT / source_relative).read_text(encoding="utf-8")
        expected = (ROOT / expected_relative).read_text(encoding="utf-8")
        tree = parse(tokenize(source))
        analyze(tree)
        actual = generate_tac(tree).render()
        self.assertEqual(actual, expected)

    def test_robot_level_matches_expected_tac(self):
        self._check_example(
            "examples/level_01.src", "examples/tac/level_01.expected.tac"
        )

    def test_arithmetic_example_matches_expected_tac(self):
        self._check_example(
            "examples/tac/arithmetic.src", "examples/tac/arithmetic.expected.tac"
        )

    def test_control_flow_example_matches_expected_tac(self):
        self._check_example(
            "examples/tac/control_flow.src", "examples/tac/control_flow.expected.tac"
        )


if __name__ == "__main__":
    unittest.main()
