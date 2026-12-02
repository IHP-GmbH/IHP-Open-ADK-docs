# Copyright 2026 IHP Open ADK Authors
# SPDX-License-Identifier: Apache-2.0
"""Tests for the version cell of a repository that versions by release tag."""

import unittest

from gen_version_matrix import tag_cell


class TagCellTest(unittest.TestCase):
    def test_no_tag(self):
        self.assertEqual(tag_cell([]), "by commit")

    def test_one_tag(self):
        self.assertEqual(tag_cell(["v2026.11.4"]), "v2026.11.4")

    def test_two_tags(self):
        self.assertEqual(tag_cell(["v2026.11.5", "v2026.11.4"]),
                         "v2026.11.5, unchanged since v2026.11.4")

    def test_three_tags_in_numeric_order(self):
        self.assertEqual(tag_cell(["v2026.11.10", "v2026.11.9", "v2026.11.8"]),
                         "v2026.11.10, unchanged since v2026.11.8")


if __name__ == "__main__":
    unittest.main()
