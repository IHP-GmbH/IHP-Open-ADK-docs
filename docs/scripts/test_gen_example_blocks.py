# Copyright 2026 IHP Open ADK Authors
# SPDX-License-Identifier: Apache-2.0
"""Tests for the check that every example folder the examples page names exists."""

import unittest

from gen_example_blocks import FOLDERS, PIN, folder_problems

COMMIT = "0123456789abcdef0123456789abcdef01234567"
FILES = {PIN: "f" * 40 + "\n",
         FOLDERS: "adk-examples " + COMMIT + "\nci\ntypical_01_minimal\nconverter_01_buck\n"}


class FolderProblemsTest(unittest.TestCase):
    def test_every_named_folder_exists(self):
        page = "``typical_01_minimal`` and ``converter_01_buck``"
        self.assertEqual(folder_problems(FILES, page), [])

    def test_a_missing_folder_is_named(self):
        problems = folder_problems(FILES, "``typical_01_minimal``, ``typical_04_pll``")
        self.assertEqual(len(problems), 1)
        self.assertIn("typical_04_pll", problems[0])
        self.assertIn("0123456789ab", problems[0])

    def test_a_new_kind_of_example_is_checked(self):
        self.assertEqual(len(folder_problems(FILES, "``converter_02_boost``")), 1)

    def test_a_page_without_folders_is_a_problem(self):
        self.assertEqual(len(folder_problems(FILES, "no folder here")), 1)

    def test_a_missing_record_is_a_problem(self):
        self.assertEqual(len(folder_problems({PIN: FILES[PIN]}, "``typical_01_minimal``")), 1)

    def test_a_list_without_its_commit_is_refused(self):
        with self.assertRaises(SystemExit):
            folder_problems({FOLDERS: "ci\ntypical_01_minimal\n"}, "``typical_01_minimal``")


if __name__ == "__main__":
    unittest.main()
