#!/usr/bin/env python3
# Copyright 2026 IHP Open ADK Authors
# SPDX-License-Identifier: Apache-2.0
"""Write the KiCad export's refusal-id table from the plugin's own catalog.

The catalog is Chiplets-KiCad-Plugin ``plugins/chiplet_export/refusals.json``,
read at the commit this site pins the plugin at. The plugin's own test holds
the catalog to the ids its source raises, so the table lists what a run can
print. A row with a ``meaning`` is printed as it stands. A row without one
takes its wording from chiplet-spec's package validator, ``MESSAGE_IDS`` in
``reference/python/chiplet_format_io/technology_package.py``, read at the
chiplet-spec commit the plugin vendors that reader from
(``plugins/chiplet_export/vendor/chiplet_format_io.SOURCE``).

The build stops when the catalog is not the format this script reads, when a
row without a meaning names an id the validator does not, and when the export
page names an id, with one of the catalog's prefixes, that the catalog does not
hold: the page's prose cannot keep an id the plugin no longer raises.

Writes docs/tools/tables/export_refusals.csv. CI regenerates it and fails on
any difference, so a table edited by hand does not survive.
"""

import ast
import json
import os
import re
import sys

from _common import (
    DOCS_DIR,
    SPEC,
    SRC_DIR,
    fail,
    git_text,
    pinned_commit,
    read_text,
    require_submodule,
    run_git,
    write_csv,
)

PLUGIN = os.path.join(SRC_DIR, "Chiplets-KiCad-Plugin")
CATALOG = "plugins/chiplet_export/refusals.json"
VENDOR_SOURCE = "plugins/chiplet_export/vendor/chiplet_format_io.SOURCE"
VALIDATOR = "reference/python/chiplet_format_io/technology_package.py"
FORMAT = ("chiplet-export-refusals", 1)
PAGE = os.path.join(DOCS_DIR, "tools", "02_chiplet_export_plugin.rst")
OUT = os.path.join(DOCS_DIR, "tools", "tables", "export_refusals.csv")
ID = re.compile(r"``([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)``")


def catalog_rows(plugin_commit):
    data = json.loads(git_text(PLUGIN, "show", "{}:{}".format(plugin_commit, CATALOG)))
    if (data.get("format"), data.get("version")) != FORMAT:
        fail("{} is {} {}; this script reads {} {}".format(
            CATALOG, data.get("format"), data.get("version"), *FORMAT))
    rows = data["refusals"]
    ids = [row["id"] for row in rows]
    if len(set(ids)) != len(ids):
        fail("{} lists an id twice".format(CATALOG))
    return rows


def validator_meanings(plugin_commit):
    """MESSAGE_IDS of the validator, at the commit the plugin vendors from."""
    head = git_text(PLUGIN, "show", "{}:{}".format(plugin_commit, VENDOR_SOURCE)).splitlines()[0]
    fields = head.split()
    if len(fields) != 4 or fields[:2] != ["#", "chiplet-spec"]:
        fail("{}: line one must read '# chiplet-spec <commit> <dir>'".format(VENDOR_SOURCE))
    commit = fields[2]
    if run_git(SPEC, "cat-file", "-e", commit + "^{commit}")[0] != 0:
        fail("the plugin vendors chiplet-spec {}, which src/chiplet-spec does not hold; "
             "move the chiplet-spec pin to it".format(commit[:12]))
    tree = ast.parse(git_text(SPEC, "show", "{}:{}".format(commit, VALIDATOR)))
    for node in tree.body:
        target = node.target if isinstance(node, ast.AnnAssign) else (
            node.targets[0] if isinstance(node, ast.Assign) and len(node.targets) == 1 else None)
        if isinstance(target, ast.Name) and target.id == "MESSAGE_IDS":
            return {key: value[1] for key, value in ast.literal_eval(node.value).items()}
    fail("chiplet-spec {} {} no longer defines MESSAGE_IDS".format(commit[:12], VALIDATOR))


def table(rows, meanings):
    out = []
    for row in rows:
        meaning = row.get("meaning")
        if meaning is None:
            if row["id"] not in meanings:
                fail("{} gives {} no meaning, and chiplet-spec's validator does not name it".format(
                    CATALOG, row["id"]))
            meaning = meanings[row["id"]]
            meaning = meaning[0].upper() + meaning[1:]
            if not meaning.endswith("."):
                meaning += "."
        out.append(["``{}``".format(row["id"]), meaning])
    return out


def check_page(ids):
    prefixes = {i.split("_", 1)[0] + "_" for i in ids}
    stale = sorted({i for i in ID.findall(read_text(PAGE))
                    if i.startswith(tuple(prefixes)) and i not in ids})
    if stale:
        fail("{} names {}, which {} does not hold".format(
            os.path.relpath(PAGE, DOCS_DIR), ", ".join(stale), CATALOG))


def main():
    require_submodule(PLUGIN, "src/Chiplets-KiCad-Plugin")
    require_submodule(SPEC, "src/chiplet-spec")
    plugin_commit = pinned_commit(PLUGIN, "src/Chiplets-KiCad-Plugin")
    rows = catalog_rows(plugin_commit)
    check_page({row["id"] for row in rows})
    write_csv(OUT, table(rows, validator_meanings(plugin_commit)))


if __name__ == "__main__":
    sys.exit(main())
