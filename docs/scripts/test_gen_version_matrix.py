# Copyright 2026 IHP Open ADK Authors
# SPDX-License-Identifier: Apache-2.0
"""Tests for the version cell of the component table: a tool's own version, and
the release tag of a repository that has none."""

import contextlib
import io
import json
import os
import tempfile
import unittest
from unittest import mock

from _common import git_or_fail, release_tag, release_tags
from gen_version_matrix import current_versions, read_tool_versions, tag_cell, version_cell

HEAD = "a" * 40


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
        self.head = git_or_fail(self.repo, "rev-parse", "HEAD")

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
    def cell(self, name, version=""):
        return version_cell(name, self.repo, version)

    def state(self, file, text):
        with open(os.path.join(self.repo, file), "w", encoding="utf-8") as f:
            f.write(text)

    def test_the_listed_version_goes_before_the_tag(self):
        self.tag("v0.2.0", "v2027.01")
        self.assertEqual(self.cell("gds2kicad", "0.2.0"), "0.2.0")

    def test_without_a_listed_version_the_release_tag(self):
        self.tag("v0.2.0", "v2027.01")
        self.assertEqual(self.cell("gds2kicad"), "v2027.01")

    def test_the_list_and_the_repository_have_to_agree(self):
        self.state("VERSION", "0.4.0\n")
        self.assertEqual(self.cell("IHP-Open-ADK"), "0.4.0")
        self.assertEqual(self.cell("IHP-Open-ADK", "0.4.0"), "0.4.0")
        with refused():
            self.cell("IHP-Open-ADK", "0.3.0")

    def test_a_version_in_pyproject(self):
        self.state("pyproject.toml", '[project]\nversion = "0.26.0"\n')
        self.assertEqual(self.cell("OpenIntM4TM2"), "0.26.0 (pyproject.toml)")
        self.assertEqual(self.cell("OpenIntM4TM2", "0.26.0"), "0.26.0")
        self.assertEqual(self.cell("gds2kicad", "0.2.0"), "0.2.0")


class ReadToolVersionsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tools = folder.name
        os.makedirs(os.path.join(self.tools, "ci"))

    def read(self, record):
        with open(os.path.join(self.tools, "ci", "tool-versions.json"), "w",
                  encoding="utf-8") as f:
            json.dump(record, f)
        return read_tool_versions(self.tools)

    def record(self, entry=None, schema="adk-tool-versions", version="1.0.0"):
        return {"schema": schema, "version": version,
                "tools": {"gds2kicad": entry or {"version": "0.2.0", "commit": HEAD}}}

    def test_a_release_from_before_the_file(self):
        self.assertEqual(read_tool_versions(self.tools), {})

    def test_a_version_and_its_commit(self):
        for version in ("1.0.0", "1.1.0"):
            self.assertEqual(self.read(self.record(version=version)), {"gds2kicad": ("0.2.0", HEAD)})

    def test_a_key_the_table_does_not_know(self):
        entry = {"version": "1.45.0", "commit": HEAD, "description": "1.4.0"}
        self.assertEqual(self.read(self.record(entry)), {"gds2kicad": ("1.45.0", HEAD)})

    def test_what_is_refused(self):
        for bad in (self.record(schema="another"), self.record(version="2.0.0"), [],
                    dict(self.record(), tools={}), dict(self.record(), tools={"gds2kicad": "0.2.0"}),
                    self.record({"version": "0.2.0", "commit": HEAD[:7]}),
                    self.record({"version": "v0.2.0", "commit": HEAD}),
                    self.record({"version": "0.2", "commit": HEAD})):
            with self.subTest(bad), refused():
                self.read(bad)


class CurrentVersionsTest(unittest.TestCase):
    """A version ADK-Tools lists for another commit than the pinned one."""

    OTHER = "b" * 40
    LISTED = {"gds2kicad": ("0.2.0", HEAD), "chiplet-system-spec": ("1.45.0", HEAD)}
    BEHIND = {"gds2kicad": HEAD, "chiplet-system-spec": OTHER}
    LAG = {"chiplet-system-spec": {"listed": HEAD, "pinned": OTHER}}

    def versions(self, heads, kept=None, accept=""):
        with mock.patch.dict(os.environ, {"STAGE_ACCEPT_LAG": accept}), \
                contextlib.redirect_stdout(io.StringIO()):
            return current_versions(self.LISTED, heads, kept or {})

    def test_at_the_pinned_commits(self):
        self.assertEqual(self.versions({name: HEAD for name in self.LISTED}, self.LAG),
                         ({"gds2kicad": "0.2.0", "chiplet-system-spec": "1.45.0"}, {}))

    def test_another_commit_is_refused(self):
        with refused():
            self.versions(self.BEHIND)
        with refused():
            self.versions(self.BEHIND, accept="gds2kicad")

    def test_another_commit_accepted_by_its_path(self):
        self.assertEqual(self.versions(self.BEHIND, accept="chiplet-spec"),
                         ({"gds2kicad": "0.2.0"}, self.LAG))

    def test_the_record_accepts_its_own_pair_only(self):
        self.assertEqual(self.versions(self.BEHIND, self.LAG), ({"gds2kicad": "0.2.0"}, self.LAG))
        with refused():
            self.versions(dict(self.BEHIND, **{"chiplet-system-spec": "c" * 40}), self.LAG)

    def test_a_repository_the_file_leaves_out(self):
        with refused():
            self.versions({"chiplet-studio": HEAD})


if __name__ == "__main__":
    unittest.main()
