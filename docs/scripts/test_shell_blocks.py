#!/usr/bin/env python3
# Copyright 2026 IHP Open ADK Authors
# SPDX-License-Identifier: Apache-2.0
"""The rules of shell_blocks.py on planted blocks, built by Sphinx itself."""

import io
import os
import tempfile
import unittest

from sphinx.application import Sphinx
from sphinx.util.docutils import docutils_namespace

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
CONF = "import sys\nsys.path.insert(0, {!r})\nextensions = ['shell_blocks']\n".format(SCRIPTS)
PAGE = "Page\n====\n\n"


def shell(count, line="true", language="bash", indent=""):
    body = "".join("{}    {}\n".format(indent, line) for _ in range(count))
    return "{0}.. code-block:: {1}\n\n{2}\n".format(indent, language, body)


def build(page, allowed=None, files=None):
    """(the warnings, the HTML) of a site with the one page."""
    with tempfile.TemporaryDirectory() as root:
        texts = {"conf.py": CONF + "shell_blocks_folded = {!r}\n".format(allowed or {}),
                 "index.rst": PAGE + page}
        texts.update(files or {})
        for name, text in texts.items():
            path = os.path.join(root, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as out:
                out.write(text)
        warnings = io.StringIO()
        html = os.path.join(root, "_build")
        with docutils_namespace():
            Sphinx(root, root, html, os.path.join(root, "_trees"), "html",
                   status=None, warning=warnings).build()
        with open(os.path.join(html, "index.html")) as page_html:
            return warnings.getvalue(), page_html.read()


class ShellBlocks(unittest.TestCase):
    def test_the_limit(self):
        self.assertEqual(build(shell(8))[0], "")
        self.assertIn("a shell block of 9 lines", build(shell(9))[0])

    def test_an_included_file_counts(self):
        page = ".. literalinclude:: long.sh\n    :language: bash\n"
        self.assertIn("a shell block of 9 lines",
                      build(page, files={"long.sh": "true\n" * 9})[0])

    def test_other_languages_are_not_shell(self):
        self.assertEqual(build(shell(20, language="text"))[0], "")

    def test_comments_belong_in_the_text(self):
        self.assertEqual(build(shell(1, "# one"))[0], "")
        self.assertIn("2 comment lines", build(shell(2, "# one"))[0])

    def test_an_example_keeps_its_comments_but_not_its_length(self):
        page = ".. include:: /_blocks/e/readme-1.inc\n"
        self.assertEqual(build(page, files={"_blocks/e/readme-1.inc": shell(3, "# out")})[0], "")
        self.assertIn("a shell block of 9 lines",
                      build(page, files={"_blocks/e/readme-1.inc": shell(9, "# out")})[0])

    def test_a_folded_block_needs_its_entry(self):
        page = ".. folded:: The <long> one\n\n" + shell(9, indent="    ")
        self.assertIn("a shell block of 9 lines", build(page)[0])
        warnings, html = build(page, {"index": ["The <long> one"]})
        self.assertEqual(warnings, "")
        self.assertIn("<summary>The &lt;long&gt; one</summary>", html)

    def test_an_entry_covers_one_block(self):
        page = ".. folded:: Long\n\n" + 2 * shell(9, indent="    ")
        self.assertEqual(build(page, {"index": ["Long"]})[0].count("a shell block of 9 lines"), 1)

    def test_an_entry_nothing_needs(self):
        self.assertIn("no long block is folded", build(shell(1), {"index": ["Gone"]})[0])
        self.assertIn("does not exist", build(shell(1), {"gone": ["Gone"]})[0])


if __name__ == "__main__":
    unittest.main()
