#!/usr/bin/env python3
# Copyright 2026 IHP Open ADK Authors
# SPDX-License-Identifier: Apache-2.0
"""Copy the image build recipe out of the pinned ADK-Tools checkout.

The README's Build section is the one place the build sequence is maintained.
The install pages include these copies of it instead of retyping it, so a
changed step in ADK-Tools shows up as a diff here rather than as a page that
quietly stops matching the build.

The page shows one step at a time, so each step is a file of its own. A step
runs from its first command to the next step's, so a command the README adds
lands in a step and no command can fall between two. Comments stay behind: the
page says in its text what a step does.

The README writes the release tag as ``vYYYY.MM``. When ADK-Tools is pinned
exactly at a release tag, that tag replaces the placeholder; when it is pinned
at an untagged commit, as on a development branch, the placeholder stays, which
is what the README itself tells a reader to fill in. A point release of a
month, ``vYYYY.MM.N`` (v2026.11.1), is a release tag too. A release tag (``v``
and a digit) of any other shape is an error; local tags (not release tags)
are ignored. The README's "(see below)" pointers are dropped, since they point
nowhere here; any other "(see ...)" is an error rather than a dangling pointer.

Writes, under docs/install/:

- ``_recipe/<step>.sh``: the steps of BUILD_STEPS but the last, the run line;
- ``_recipe/update-<step>.sh``: the steps of UPDATE_STEPS, from the README's
  "Updating an existing clone" section, up to the new tag. What follows there is
  the check and the build again, so the page points at those steps. It is an
  error when the README's block ends in anything else;
- ``_recipe/nix.conf``: the binary cache that flake.nix names, as the lines a
  host's Nix configuration takes. Nix ignores the setting in flake.nix for a
  user it does not trust;
- ``_release_tag.inc``: defines |release-tag|.
"""

import os
import re

from _common import (
    DOCS_DIR,
    GENERATED_BANNER,
    RELEASE_PLACEHOLDER,
    TOOLS,
    fail,
    read_text,
    release_tag,
    require_submodule,
    write_text,
)

INSTALL_DIR = os.path.join(DOCS_DIR, "install")

RECIPE_LICENCE = "# Copyright 2026 IHP Open ADK Authors\n# SPDX-License-Identifier: Apache-2.0\n"


def section_block(readme, heading):
    """The text of the first bash block of the README section under heading,
    a whole heading line such as "### Build"."""
    section = re.search(
        r"^{}\n(.*?)(?=^#{{2,3}} |\Z)".format(re.escape(heading)),
        readme, re.MULTILINE | re.DOTALL)
    if not section:
        fail("ADK-Tools README has no {!r} section".format(heading))
    block = re.search(r"^```bash\n(.*?)^```", section.group(1), re.MULTILINE | re.DOTALL)
    if not block:
        fail("the {!r} section of the ADK-Tools README has no bash block".format(heading))
    return block.group(1)


# (file, how the step's first command starts), in the order of the README's block.
BUILD_STEPS = (
    ("paths", "export ADK_TOOLS_ROOT="),
    ("die-views-shipped", "export STAGE_DIE_VIEWS_SHIPPED="),
    ("clone", "git clone "),
    ("check", "./stage-sources.sh --check"),
    ("nix-packages", "nix build "),
    ("build", "./build.sh"),
    ("image-id", "export ADK_TOOLS_IMAGE="),
    ("run", '"$ADK_TOOLS_ROOT/run.sh"'),
)
UPDATE_STEPS = (
    ("update-paths", "export ADK_TOOLS_ROOT="),
    ("update-tag", "git fetch --tags"),
    ("check", "./stage-sources.sh --check"),
    ("build", "./build.sh"),
)


def resolve(text, tag):
    """The block with the release tag filled in and its pointers dropped."""
    text = text.replace(" (see below)", "").replace(RELEASE_PLACEHOLDER, tag)
    if "(see " in text:
        fail("a README block points at another README section: {}".format(
            re.search(r"\(see [^)]*\)?", text).group(0)))
    return text


def commands(block):
    """The block's lines without comments and blank lines."""
    lines = [re.sub(r"\s{2,}# .*$", "", line.rstrip()) for line in block.splitlines()]
    return [line for line in lines if line and not line.lstrip().startswith("#")]


def cut(block, steps, name):
    """{step: its lines} for the README block called name."""
    lines = commands(block)
    starts = []
    for step, prefix in steps:
        found = [n for n, line in enumerate(lines) if line.startswith(prefix)]
        if len(found) != 1:
            fail("expected one line starting {!r} in the README {} block, found {}".format(
                prefix, name, len(found)))
        starts += found
    if starts != sorted(starts) or starts[0] != 0:
        fail("the README {} block does not run in the order {}".format(
            name, ", ".join(step for step, _ in steps)))
    ends = starts[1:] + [len(lines)]
    return {step: lines[a:b] for (step, _), a, b in zip(steps, starts, ends)}


def nix_cache_settings(flake):
    """The settings of flake.nix's nixConfig, one nix.conf line each."""
    block = re.search(r"^  nixConfig = \{\n(.*?)^  \};", flake, re.MULTILINE | re.DOTALL)
    if not block:
        fail("ADK-Tools flake.nix has no nixConfig block")
    settings = re.findall(r"^    ([a-z-]+) = \[(.*?)\];", block.group(1),
                          re.MULTILINE | re.DOTALL)
    names = [name for name, _ in settings]
    if names != ["extra-substituters", "extra-trusted-public-keys"]:
        fail("ADK-Tools flake.nix sets {} in nixConfig; the install page tells "
             "a reader to copy a cache and its key only".format(names))
    return "".join("{} = {}\n".format(name, " ".join(re.findall(r'"([^"]+)"', values)))
                   for name, values in settings)


def write_recipe(name, text):
    """One recipe file, under its licence. The pages leave out the lines up to
    the SPDX one."""
    write_text(os.path.join(INSTALL_DIR, "_recipe", name), RECIPE_LICENCE + text)


def main():
    require_submodule(TOOLS, "src/ADK-Tools")
    tag = release_tag(TOOLS, "ADK-Tools")
    readme = read_text(os.path.join(TOOLS, "README.md"))
    build = cut(resolve(section_block(readme, "### Build"), tag), BUILD_STEPS, "build")
    update = cut(resolve(section_block(readme, "## Updating an existing clone"), tag),
                 UPDATE_STEPS, "update")
    # Each page states the run line in its own context, so nothing may follow it.
    run = build.pop("run")
    if len(run) != 1:
        fail("the README build block goes on after the run line: {}".format(run[1:]))
    for step in ("check", "build"):
        if update.pop(step) != build[step]:
            fail("the README update block does not repeat the {} step of its build block; "
                 "the update page points the reader there".format(step))
    for step, lines in {**build, **update}.items():
        write_recipe(step + ".sh", "\n".join(lines) + "\n")
    write_recipe("nix.conf", nix_cache_settings(read_text(os.path.join(TOOLS, "flake.nix"))))
    write_text(
        os.path.join(INSTALL_DIR, "_release_tag.inc"),
        GENERATED_BANNER.format(script="gen_build_recipe.py")
        + "\n.. |release-tag| replace:: ``{}``\n".format(tag),
    )


if __name__ == "__main__":
    main()
