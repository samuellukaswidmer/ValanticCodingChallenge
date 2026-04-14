from __future__ import annotations

import unittest

from src.benchmark.manual_validation import run_manual_validation_benchmark


class ManualValidationBenchmarkTest(unittest.TestCase):
    def test_manual_validation_against_second_sheet(self) -> None:
        benchmark = run_manual_validation_benchmark()
        average_score = benchmark["average_score"]
        print("\nManual validation benchmark results")
        for result in benchmark["results"]:
            print(result)
        print(f"Average score: {average_score:.4f}")
        self.assertGreaterEqual(
            average_score,
            0.70,
            "Manual validation benchmark score is too low against the second sheet ground truth.",
        )
if __name__ == "__main__":
    unittest.main()
