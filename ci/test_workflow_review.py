"""Regression tests for the CI routing policy and review classifier."""

import unittest

from workflow_review import classify, trigger_errors

TEMPLATE = """name: example
on:
  pull_request:
    branches: [main]
    paths:
      - 'apps/**'
      - 'licenses/runtime/**'
  workflow_dispatch:

permissions:
  contents: read
"""


class ReviewTests(unittest.TestCase):
    def test_product_and_dispatch_paths(self) -> None:
        self.assertEqual(trigger_errors(TEMPLATE), [])

    def test_workflow_only_rebuild_rejected(self) -> None:
        self.assertTrue(trigger_errors(TEMPLATE.replace("'apps/**'", "'.github/workflows/example.yml'")))

    def test_broad_paths_rejected(self) -> None:
        self.assertTrue(trigger_errors(TEMPLATE.replace("'apps/**'", "'**'")))

    def test_missing_manual_route(self) -> None:
        self.assertTrue(trigger_errors(TEMPLATE.replace("  workflow_dispatch:\n", "")))

    def test_routine_action_change(self) -> None:
        self.assertTrue(classify("      - uses: actions/checkout@v7\n", "      - uses: actions/checkout@abc # v7.0.1\n").startswith("Action references only"))

    def test_action_and_logic_change(self) -> None:
        self.assertTrue(classify("- uses: actions/checkout@v7\n- run: build\n", "- uses: actions/checkout@v8\n- run: other\n").startswith("Other workflow change"))

    def test_third_party_action_change_requires_review(self) -> None:
        self.assertTrue(classify("uses: vendor/work@v1\n", "uses: vendor/work@v2\n").startswith("Other workflow change"))

    def test_new_workflow_requires_review(self) -> None:
        self.assertTrue(classify(None, TEMPLATE).startswith("Added or removed"))


if __name__ == "__main__":
    unittest.main()
