#!/usr/bin/env python3
# Copyright 2026 IHP Open ADK Authors
# SPDX-License-Identifier: Apache-2.0
"""How gen_build_recipe.py cuts a README block into steps."""

import contextlib
import io
import unittest

import gen_build_recipe as recipe

STEPS = (("paths", "export A="), ("clone", "git clone "), ("build", "./build.sh"))
BLOCK = "# why\nexport A=1\ngit clone x \\\n    y\n\n# ~1 h\n./build.sh    # cached\n"


class Cut(unittest.TestCase):
    def refused(self, block):
        with contextlib.redirect_stderr(io.StringIO()) as said, self.assertRaises(SystemExit) as end:
            recipe.cut(block, STEPS, "build")
        return said.getvalue() + str(end.exception)

    def test_each_step_has_its_lines_and_no_comment(self):
        self.assertEqual(recipe.cut(BLOCK, STEPS, "build"), {
            "paths": ["export A=1"], "clone": ["git clone x \\", "    y"],
            "build": ["./build.sh"]})

    def test_a_new_command_lands_in_a_step(self):
        new = BLOCK.replace("    y\n", "    y \\\n    z\ncd x\n")
        self.assertEqual(recipe.cut(new, STEPS, "build")["clone"],
                         ["git clone x \\", "    y \\", "    z", "cd x"])

    def test_a_command_before_the_first_step_is_refused(self):
        self.assertIn("order", self.refused("umask 022\n" + BLOCK))

    def test_a_step_that_is_gone_or_twice_is_refused(self):
        self.assertIn("found 0", self.refused(BLOCK.replace("git clone", "git fetch")))
        self.assertIn("found 2", self.refused(BLOCK + "./build.sh\n"))


if __name__ == "__main__":
    unittest.main()
