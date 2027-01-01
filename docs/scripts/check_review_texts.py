#!/usr/bin/env python3
# Copyright 2026 IHP Open ADK Authors
# SPDX-License-Identifier: Apache-2.0
"""Check the review texts file the packaging-flow page shows as an example.

packaging-flow refuses a texts file that answers an old rev of one of its
texts, so an example left behind by a changed text fails for every reader who
copies it. Each entry of the example must name a text packaging-flow has, at
that text's present rev. Both are read from packaging-flow at the commit
docs/tools/tables/staged_engines.json records, in a checkout beside this
repository or in STAGE_SIBLINGS.

The public build has no such checkout. There the example is left unchecked. A
checkout that does not hold the staged commit fails, and so does a missing one
when STAGE_SIBLINGS is set, as for the release regeneration.
"""

import json
import os
import re
import textwrap

from _common import DOCS_DIR, fail, read_json, read_text, run_git, stage_siblings

ENGINE = "packaging-flow"
REVIEW = "src/packaging_flow/verification/review/"
SOURCES = {"checklist.json": "packaging_flow.checklist",
           "shown_texts.json": "packaging_flow.shown_texts"}
STAGED_RECORD = os.path.join(DOCS_DIR, "tools", "tables", "staged_engines.json")
PAGE = os.path.join(DOCS_DIR, "tools", "10_packaging_flow.rst")
FORMAT = "packaging_flow.review_texts"
JSON_BLOCK = re.compile(r"^\.\. code-block:: json\n\n((?:    .*\n|\n)+)", re.MULTILINE)


def revs(value):
    """(id, rev) of every text in a review file, at any depth."""
    if isinstance(value, dict):
        if "id" in value and "rev" in value:
            yield value["id"], value["rev"]
        value = list(value.values())
    if isinstance(value, list):
        for part in value:
            yield from revs(part)


def flow_revs(checkout, ref):
    """id -> rev of every text packaging-flow has at ref."""
    known = {}
    for name, form in SOURCES.items():
        code, out, err = run_git(checkout, "show", "{}:{}{}".format(ref, REVIEW, name))
        if code != 0:
            fail("{} at {} has no {}{}: {}".format(ENGINE, ref[:12], REVIEW, name, err))
        document = json.loads(out)
        if document.get("format") != form:
            fail("{} at {}: {} is not of the format {}".format(ENGINE, ref[:12], name, form))
        for text, rev in revs(document):
            if known.setdefault(text, rev) != rev:
                fail("{} at {} gives {} two revs".format(ENGINE, ref[:12], text))
    return known


def example(page):
    """The entries of the page's one review texts file."""
    found = []
    for block in JSON_BLOCK.findall(page):
        try:
            document = json.loads(textwrap.dedent(block))
        except ValueError:
            continue
        if isinstance(document, dict) and document.get("format") == FORMAT:
            found.append(document)
    if len(found) != 1 or not found[0].get("texts"):
        fail("the packaging-flow page does not show one review texts file with entries")
    return found[0]["texts"]


def main():
    entries = example(read_text(PAGE))
    ref = read_json(STAGED_RECORD)[ENGINE]["ref"]
    checkout = os.path.join(stage_siblings(), ENGINE)
    if not os.path.isdir(checkout):
        if os.environ.get("STAGE_SIBLINGS"):
            fail("{} holds no checkout of {}".format(stage_siblings(), ENGINE))
        print("{}: no checkout of {} at {}; the example is left unchecked".format(
            os.path.basename(__file__), ENGINE, ref[:12]))
        return
    if run_git(checkout, "cat-file", "-e", ref + "^{commit}")[0] != 0:
        fail("the checkout {} does not hold the staged commit {}; fetch it".format(
            checkout, ref[:12]))
    known = flow_revs(checkout, ref)
    problems = []
    for entry in entries:
        if entry["id"] not in known:
            problems.append("{} is no text of the flow".format(entry["id"]))
        elif entry["rev"] != known[entry["id"]]:
            problems.append("{} is shown at rev {}, and its rev is {}; read the new text "
                            "first".format(entry["id"], entry["rev"], known[entry["id"]]))
    if problems:
        fail("the review texts example of {} at {}: {}".format(
            ENGINE, ref[:12], "; ".join(problems)))
    print("{}: {} entries, each at the rev of the flow".format(
        os.path.basename(__file__), len(entries)))


if __name__ == "__main__":
    main()
