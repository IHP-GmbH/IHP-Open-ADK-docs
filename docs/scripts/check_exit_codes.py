#!/usr/bin/env python3
# Copyright 2026 IHP Open ADK Authors
# SPDX-License-Identifier: Apache-2.0
"""Check that the packaging-flow page lists every exit code of the tool.

The codes are read from packaging-flow's message catalog at the commit
docs/tools/tables/staged_engines.json records, in a checkout beside this
repository or in STAGE_SIBLINGS, and written with that commit to
docs/tools/tables/packaging_flow_exit_codes.json. The table under "Exit codes
and messages" must then hold exactly those codes, each once.

The public build has no such checkout. There the page is held to the committed
record, which must be of the staged commit.
"""

import json
import os
import re

from _common import (
    DOCS_DIR,
    REPO_ROOT,
    fail,
    read_json,
    read_text,
    run_git,
    stage_siblings,
    write_text,
)

ENGINE = "packaging-flow"
CATALOG = "src/packaging_flow/messages/catalog.json"
STAGED_RECORD = os.path.join(DOCS_DIR, "tools", "tables", "staged_engines.json")
RECORD = os.path.join(DOCS_DIR, "tools", "tables", "packaging_flow_exit_codes.json")
PAGE = os.path.join(DOCS_DIR, "tools", "10_packaging_flow.rst")
TITLE = "Exit codes and messages\n-----------------------\n"
ROW = re.compile(r"^    \* - (.*)$", re.MULTILINE)
CODES = re.compile(r"\d+(, \d+)*")


def catalog_codes(checkout, ref):
    code, out, err = run_git(checkout, "show", "{}:{}".format(ref, CATALOG))
    if code != 0:
        fail("{} at {} has no {}: {}".format(ENGINE, ref[:12], CATALOG, err))
    codes = {message["exit"] for message in json.loads(out)["messages"]}
    return sorted(codes - {None})


def page_codes(text):
    """Every code in the first column of the section's table, in page order."""
    if text.count(TITLE) != 1:
        fail("the packaging-flow page has no one section 'Exit codes and messages'")
    cells = ROW.findall(text.split(TITLE)[1])
    if not cells or cells[0] != "Code":
        fail("the exit-code table does not start with the heading 'Code'")
    codes = []
    for cell in cells[1:]:
        if not CODES.fullmatch(cell):
            fail("the exit-code table has a first column that is no code: {!r}".format(cell))
        codes += [int(code) for code in cell.split(", ")]
    return codes


def main():
    ref = read_json(STAGED_RECORD)[ENGINE]["ref"]
    checkout = os.path.join(stage_siblings(), ENGINE)
    if os.path.isdir(checkout):
        if run_git(checkout, "cat-file", "-e", ref + "^{commit}")[0] != 0:
            fail("the checkout {} does not hold the staged commit {}; fetch it".format(
                checkout, ref[:12]))
        codes = catalog_codes(checkout, ref)
        write_text(RECORD, json.dumps({"ref": ref, "codes": codes}) + "\n")
    elif os.environ.get("STAGE_SIBLINGS"):
        fail("{} holds no checkout of {}".format(stage_siblings(), ENGINE))
    else:
        record = read_json(RECORD)
        if record["ref"] != ref:
            fail("{} is of {}, and the staged commit is {}; run this script beside a "
                 "checkout of {}".format(os.path.relpath(RECORD, REPO_ROOT),
                                         record["ref"][:12], ref[:12], ENGINE))
        codes = record["codes"]

    listed = page_codes(read_text(PAGE))
    problems = []
    for text, found in (
            ("missing from the page", sorted(set(codes) - set(listed))),
            ("on the page but not in the catalog", sorted(set(listed) - set(codes))),
            ("listed twice", sorted({code for code in listed if listed.count(code) > 1}))):
        if found:
            problems.append("{}: {}".format(text, ", ".join(map(str, found))))
    if problems:
        fail("exit codes of {} at {}: {}".format(ENGINE, ref[:12], "; ".join(problems)))
    print("{}: {} exit codes, all on the page".format(os.path.basename(__file__), len(codes)))


if __name__ == "__main__":
    main()
