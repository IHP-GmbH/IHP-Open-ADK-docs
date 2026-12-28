#!/usr/bin/env python3
# Copyright 2026 IHP Open ADK Authors
# SPDX-License-Identifier: Apache-2.0
"""Copy the image build recipe out of the pinned ADK-Tools checkout.

The README's Build section is the one place the build sequence is maintained.
The install pages include these copies of it instead of retyping it, so a
changed step in ADK-Tools shows up as a diff here rather than as a page that
quietly stops matching the build.

The README writes the release tag as ``vYYYY.MM``. When ADK-Tools is pinned
exactly at a release tag, that tag replaces the placeholder; when it is pinned
at an untagged commit, as on a development branch, the placeholder stays, which
is what the README itself tells a reader to fill in. A point release of a
month, ``vYYYY.MM.N`` (v2026.11.1), is a release tag too. A release tag (``v``
and a digit) of any other shape is an error; local tags (not release tags)
are ignored. The README's "(see below)" pointers are dropped, since they point
nowhere here; any other "(see ...)" is an error rather than a dangling pointer.

Writes, under docs/install/:

- ``_recipe/clone.sh``: the block up to the staging checks, for the release
  page, which builds later;
- ``_recipe/build.sh``: the block up to reading the image ID, without the run
  line, which each page states in its own context;
- ``_recipe/update.sh``: the block of the README's "Updating an existing
  clone" section, for the update recipe on the ADK-Tools page, with the Build
  block's ``nix build`` command spliced in before its ``./build.sh``. The
  README asks for the Nix packages to be realised at every commit built, but
  its update block leaves the step out, and a reader runs a block top to
  bottom;
- ``_recipe/nix.conf``: the binary cache that flake.nix names, as the lines a
  host's Nix configuration takes. Nix ignores the setting in flake.nix for a
  user it does not trust;
- ``_recipe/librelane-source.sh``: the commands that add LibreLane's source to
  Nix's store as flake.lock records it, for as long as the lock has that fault;
- ``_release_tag.inc``: defines |release-tag|.
"""

import json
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

# flake.lock holds this hash for LibreLane. The download has two empty folders
# more, and with them another hash, so Nix refuses it.
LIBRELANE_HASH_WITHOUT_EMPTY_FOLDERS = "sha256-cd+69yIBSnci2SE8sRj3wjIJidFctW8ugxLej+t2aq4="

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


def resolve(text, tag):
    """The block with the release tag filled in and its pointers dropped."""
    text = text.replace(" (see below)", "").replace(RELEASE_PLACEHOLDER, tag)
    if "(see " in text:
        fail("a README block points at another README section: {}".format(
            re.search(r"\(see [^)]*\)?", text).group(0)))
    return text


def index_of(lines, prefix, block="build"):
    """The index of the one line that starts with prefix."""
    found = [n for n, line in enumerate(lines) if line.startswith(prefix)]
    if len(found) != 1:
        fail("expected one line starting {!r} in the README {} block, found {}".format(
            prefix, block, len(found)))
    return found[0]


def command_at(lines, start):
    """The command starting at lines[start], with its continuation lines."""
    end = start
    while lines[end].rstrip("\n").endswith("\\"):
        end += 1
        if end == len(lines):
            fail("the README build block ends inside a continued command")
    return lines[start: end + 1]


def update_recipe(build_lines, update_block):
    """The update block with the build block's nix build command before its
    ./build.sh line."""
    nix = command_at(build_lines, index_of(build_lines, "nix build "))
    lines = update_block.splitlines(keepends=True)
    if any(line.startswith("nix build") for line in lines):
        fail("the README update block now realises the Nix packages itself; "
             "stop splicing the build block's nix build into it")
    build = index_of(lines, "./build.sh", "update")
    note = "# realise the Nix packages at the new tag (step from the README Build section)\n"
    return "".join(lines[:build] + [note] + nix + lines[build:])


def librelane_source(lock):
    """The commands that put LibreLane's source into Nix's store under the hash
    flake.lock records for it, without the two empty folders of its download."""
    locked = json.loads(lock)["nodes"]["librelane"]["locked"]
    if locked["narHash"] != LIBRELANE_HASH_WITHOUT_EMPTY_FOLDERS:
        fail("ADK-Tools flake.lock records another LibreLane source: take the "
             "paragraph on it out of install/01_container.rst, and this recipe")
    return """curl -L https://github.com/{owner}/{repo}/archive/{rev}.tar.gz | tar xz
mv {repo}-{rev} source
rmdir source/test/designs source/test/steps/all
nix-store --add source
""".format(**locked)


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
    lines = resolve(section_block(readme, "### Build"), tag).splitlines(keepends=True)

    checks = index_of(lines, "./stage-sources.sh --check")
    image = index_of(lines, "export ADK_TOOLS_IMAGE=")
    if image < checks:
        fail("the README build block reads the image ID before the staging checks")
    write_recipe("clone.sh", "".join(lines[: checks + 1]))
    write_recipe("build.sh", "".join(lines[: image + 1]))
    write_recipe("update.sh", update_recipe(
        lines, resolve(section_block(readme, "## Updating an existing clone"), tag)))
    write_recipe("nix.conf", nix_cache_settings(read_text(os.path.join(TOOLS, "flake.nix"))))
    write_recipe("librelane-source.sh",
                 librelane_source(read_text(os.path.join(TOOLS, "flake.lock"))))
    write_text(
        os.path.join(INSTALL_DIR, "_release_tag.inc"),
        GENERATED_BANNER.format(script="gen_build_recipe.py")
        + "\n.. |release-tag| replace:: ``{}``\n".format(tag),
    )


if __name__ == "__main__":
    main()
