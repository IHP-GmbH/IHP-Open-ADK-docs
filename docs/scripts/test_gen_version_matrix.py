# Copyright 2026 IHP Open ADK Authors
# SPDX-License-Identifier: Apache-2.0
"""Tests for the version cell of the component table: a tool's own version, and
the release tag of a repository that has none."""

import contextlib
import io
import os
import tempfile
import unittest

from _common import git_or_fail, release_tag, release_tags
from gen_version_matrix import tag_cell, version_cell


@contextlib.contextmanager
def refused():
    """The generator stops, with its message kept off the screen."""
    case = unittest.TestCase()
    with contextlib.redirect_stderr(io.StringIO()), case.assertRaises(SystemExit):
        yield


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


class RepositoryTest(unittest.TestCase):
    """A repository with one commit."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = folder.name
        git_or_fail(self.repo, "init", "-q")
        git_or_fail(self.repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                    "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "-m", "one")

    def tag(self, *names):
        for name in names:
            git_or_fail(self.repo, "-c", "tag.gpgsign=false", "tag", name)


class ReleaseTagsTest(RepositoryTest):
    """A commit that carries a tool's own tag beside the release's."""

    def test_both_kinds_on_one_commit(self):
        self.tag("v0.2.0", "v2027.01")
        self.assertEqual(release_tags(self.repo), ["v2027.01"])
        self.assertEqual(release_tag(self.repo, "a tool"), "v2027.01")

    def test_the_tag_of_a_tool_alone_is_no_release(self):
        self.tag("v0.16.0", "v1.45.0")
        self.assertEqual(release_tags(self.repo), [])


class VersionCellTest(RepositoryTest):
    def cell(self, name):
        return version_cell(name, self.repo)

    def state(self, file, text):
        with open(os.path.join(self.repo, file), "w", encoding="utf-8") as f:
            f.write(text)

    def test_a_repository_that_states_none(self):
        self.tag("v0.2.0", "v2027.01")
        self.assertEqual(self.cell("gds2kicad"), "v2027.01")

    def test_a_version_file_goes_before_the_tag(self):
        self.tag("v2027.01")
        self.state("VERSION", "0.4.0\n")
        self.assertEqual(self.cell("IHP-Open-ADK"), "0.4.0")

    def test_a_version_in_pyproject(self):
        self.state("pyproject.toml", '[project]\nversion = "0.26.0"\n')
        self.assertEqual(self.cell("OpenIntM4TM2"), "0.26.0")

    def test_a_version_that_counts_from_the_citation_file_on(self):
        self.tag("v2026.12.1")
        self.state("pyproject.toml", '[project]\nversion = "0.2.0"\n')
        self.state("CMakeLists.txt", "cmake_minimum_required(VERSION 3.16)\n"
                                     "project(chiplet-studio VERSION 0.3.0 LANGUAGES CXX)\n")
        self.assertEqual(self.cell("gds2kicad"), "v2026.12.1")
        self.assertEqual(self.cell("chiplet-studio"), "v2026.12.1")
        self.state("CITATION.cff", "")
        self.assertEqual(self.cell("gds2kicad"), "0.2.0")
        self.assertEqual(self.cell("chiplet-studio"), "0.3.0")
        self.state("CMakeLists.txt", "project(chiplet-studio LANGUAGES CXX)\n")
        with refused():
            self.cell("chiplet-studio")


if __name__ == "__main__":
    unittest.main()
