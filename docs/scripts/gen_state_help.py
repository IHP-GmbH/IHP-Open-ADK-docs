#!/usr/bin/env python3
# Copyright 2026 IHP Open ADK Authors
# SPDX-License-Identifier: Apache-2.0
"""Render the help of packaging-flow's ``state export`` and ``state import``.

The section "Sharing a saved state" on the packaging-flow page quotes this help
word for word, with the file form and the folder form of each command side by
side. packaging-flow is a staged engine, so its source is read at the commit
docs/tools/tables/staged_engines.json records, in a checkout beside this
repository or in STAGE_SIBLINGS:

- the string constants of ``state_texts.py`` and ``state_place_texts.py``,
  parsed with ast, never imported;
- ``cli.py``, parsed with ast: each command's parser must be built with
  exactly the keywords and expressions in PARSERS, and take exactly the
  arguments in ARGUMENTS with their help, so text the command prints cannot be
  missing from the page.

The public build has no such checkout. There the generated files are left as
committed, and only their presence is checked. A checkout that does not hold
the staged commit fails, and so does a missing one when STAGE_SIBLINGS is set,
as for the release regeneration.

The help is quoted unchanged. Only its markup changes: a span in backticks and
a ``--flag`` become literals, and an indented command line becomes a code
block. Text that reStructuredText would read as markup stops the build.

Writes docs/tools/_state_share.inc and docs/tools/tables/state_share_arguments.csv.
"""

import ast
import os
import re

from _common import (
    DOCS_DIR,
    GENERATED_BANNER,
    REPO_ROOT,
    fail,
    read_json,
    run_git,
    stage_siblings,
    write_csv,
    write_text,
)

ENGINE = "packaging-flow"
STAGED_RECORD = os.path.join(DOCS_DIR, "tools", "tables", "staged_engines.json")
PACKAGE = "src/packaging_flow/"
INC = os.path.join(DOCS_DIR, "tools", "_state_share.inc")
CSV = os.path.join(DOCS_DIR, "tools", "tables", "state_share_arguments.csv")

#: The file form's example of each command. The help gives an example of the
#: folder form only; these are the page's own, in the same run1 naming.
FILE_EXAMPLES = {
    "export": "packaging-flow state export run1 --to run1.state.tar.gz",
    "import": "packaging-flow state import run1.state.tar.gz",
}

#: command -> every keyword cli.py passes its parser, with its expression.
#: Any other keyword (an epilog, parents) stops the build.
PARSERS = {
    "export": {"help": "state_texts.HELP_EXPORT",
               "usage": "state_place_texts.USAGE_EXPORT",
               "description": 'state_texts.DESCRIPTION_EXPORT + "\\n\\n" + '
                              "state_place_texts.DESCRIPTION_EXPORT_FOLDER",
               "formatter_class": "_ParagraphsHelpFormatter"},
    "import": {"help": "state_texts.HELP_IMPORT",
               "usage": "state_place_texts.USAGE_IMPORT",
               "description": 'state_texts.DESCRIPTION_IMPORT + "\\n\\n" + '
                              "state_place_texts.DESCRIPTION_IMPORT_FOLDER",
               "formatter_class": "_ParagraphsHelpFormatter"},
}

#: The arguments table, in its order: (argument as cli.py names it, the names
#: the usage lines show it by, the commands that take it, its help constant).
#: import's one positional is FILE in the file form and STATE with --from, and
#: its help says so.
ARGUMENTS = (
    ("state", ("STATE",), ("export",), "state_texts.HELP_STATE_ARGUMENT"),
    ("file", ("FILE", "STATE"), ("import",), "state_texts.HELP_FILE"),
    ("--to", ("--to",), ("export",), "state_texts.HELP_TO"),
    ("--verify", ("--verify",), ("export",), "state_place_texts.HELP_VERIFY"),
    ("--from", ("--from",), ("import",), "state_place_texts.HELP_FROM"),
    ("--root", ("--root",), ("export", "import"), "state_texts.HELP_ROOT_READ"),
    ("--workspace", ("--workspace",), ("export", "import"), "state_texts.HELP_WORKSPACE"),
)


def constants(source, name):
    """The module-level string constants of a source file, by name."""
    try:
        tree = ast.parse(source, filename=name)
    except SyntaxError as error:
        fail("{}: {}".format(name, error))
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name):
            try:
                value = ast.literal_eval(node.value)
            except ValueError:
                continue
            if isinstance(value, str):
                found[node.targets[0].id] = value
    return found


def same(node, expression):
    """A call argument is exactly this Python expression."""
    return ast.dump(node) == ast.dump(ast.parse(expression, mode="eval").body)


def parsers(tree):
    """command -> (the variable holding its parser, the add_parser call), for
    each ``<name> = state_sub.add_parser("<command>", ...)``."""
    found = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            call = node.value
            if isinstance(call.func, ast.Attribute) and call.func.attr == "add_parser" \
                    and isinstance(call.func.value, ast.Name) \
                    and call.func.value.id == "state_sub" \
                    and call.args and isinstance(call.args[0], ast.Constant) \
                    and call.args[0].value in PARSERS:
                if len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name):
                    fail("cli.py: `state {}`'s parser is not held in one name".format(
                        call.args[0].value))
                if call.args[0].value in found:
                    fail("cli.py builds `state {}` twice".format(call.args[0].value))
                found[call.args[0].value] = (node.targets[0].id, call)
    return found


def check_cli(cli):
    """cli.py must build both commands from the texts this page quotes, and
    nothing else: each keyword of each parser and each argument's help is
    compared as a whole expression."""
    try:
        tree = ast.parse(cli, filename="cli.py")
    except SyntaxError as error:
        fail("cli.py: {}".format(error))
    built = parsers(tree)
    for command, expected in PARSERS.items():
        if command not in built:
            fail("cli.py builds no `state {}` parser".format(command))
        variable, call = built[command]
        keywords = {keyword.arg: keyword.value for keyword in call.keywords}
        if len(call.args) != 1 or set(keywords) != set(expected):
            fail("cli.py: `state {}` is built with {}, and this page knows {}; update {}".format(
                command, ", ".join(sorted(str(k) for k in keywords)), ", ".join(sorted(expected)),
                os.path.basename(__file__)))
        for keyword, expression in expected.items():
            if not same(keywords[keyword], expression):
                fail("cli.py: `state {}` no longer passes {}={}; update {}".format(
                    command, keyword, expression, os.path.basename(__file__)))
        # Every call on the parser's name, anywhere in the file.
        given = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                    and isinstance(node.func.value, ast.Name) \
                    and node.func.value.id == variable:
                if node.func.attr == "set_defaults":
                    continue
                if node.func.attr != "add_argument" or not node.args \
                        or not isinstance(node.args[0], ast.Constant):
                    fail("cli.py: `state {}` is changed by {}.{}, which this page does not "
                         "read; update {}".format(command, variable, node.func.attr,
                                                  os.path.basename(__file__)))
                helps = [k.value for k in node.keywords if k.arg == "help"]
                given[node.args[0].value] = helps[0] if helps else None
        shown = {name: constant for name, _, commands, constant in ARGUMENTS
                 if command in commands}
        if set(given) != set(shown):
            fail("cli.py: `state {}` takes {}, and this page shows {}".format(
                command, ", ".join(sorted(given)), ", ".join(sorted(shown))))
        for name, constant in shown.items():
            if given[name] is None or not same(given[name], constant):
                fail("cli.py: `state {}` no longer gives {} the help {}; update {}".format(
                    command, name, constant, os.path.basename(__file__)))


LITERAL = re.compile(r"``.*?``")


def inline(text):
    """One paragraph of help as reStructuredText, its words unchanged."""
    if "``" in text:
        fail("help text already holds a double backtick: {!r}".format(text))
    text = re.sub(r"`([^`]+)`", r"``\1``", text)
    parts = LITERAL.split(text)
    literals = LITERAL.findall(text)
    out = []
    for index, part in enumerate(parts):
        if re.search(r"[*|\\]|\w_(?=\W|$)|\[\w+\]_", part):
            fail("help text would read as markup: {!r}".format(part))
        out.append(re.sub(r"(?<![\w-])(--[a-z][a-z-]*)", r"``\1``", part))
        if index < len(literals):
            out.append(literals[index])
    return " ".join("".join(out).split())


#: A paragraph start that reStructuredText reads as a comment, a directive, a
#: list, a field, a doctest or a quote attribution, not as text.
BLOCK_MARKUP = re.compile(r"(\.\.(\s|$)|[-*+\u2022]\s|#\.\s|\(?\w{1,3}[.)]\s|:\w|>>>|--\s|\|)")


def paragraphs(description):
    """A description's paragraphs: ("text", line) or ("command", line)."""
    blocks = []
    for block in description.split("\n\n"):
        lines = block.split("\n")
        if all(line.startswith("  ") for line in lines):
            if len(lines) != 1:
                fail("help example of more than one line: {!r}".format(block))
            blocks.append(("command", lines[0].strip()))
        elif any(line.startswith(" ") for line in lines):
            fail("help paragraph with an indented line: {!r}".format(block))
        else:
            text = " ".join(lines)
            if BLOCK_MARKUP.match(text) or text.rstrip().endswith("::"):
                fail("help paragraph would read as a block of markup: {!r}".format(text))
            blocks.append(("text", text))
    return blocks


def usage_forms(usage, command):
    """The usage's two lines: the file form, then the folder form."""
    lines = [line.strip() for line in usage.split("\n")]
    prefix = "packaging-flow state {} ".format(command)
    if len(lines) != 2 or not all(line.startswith(prefix) for line in lines):
        fail("the usage of `state {}` is not one file form and one folder form: {!r}".format(
            command, usage))
    if "FOLDER" in lines[0] or "FOLDER" not in lines[1]:
        fail("the usage of `state {}` does not give the file form first: {!r}".format(
            command, usage))
    return lines


def matches(example, usage):
    """An example follows a usage line: its words up to the first option in
    brackets, with each placeholder given a value."""
    words = example.split()
    shape = usage.split("[")[0].split()
    if len(words) != len(shape):
        return False
    return all(word == part or (part.isupper() and not word.startswith("-"))
               for word, part in zip(words, shape))


def cell(blocks, indent):
    """List-table cell content: each block, separated by a blank line."""
    pad = " " * indent
    out = []
    for kind, value in blocks:
        if kind == "text":
            out.append(pad + value)
        else:
            language = "text" if kind == "usage" else "bash"
            out.append("{}.. code-block:: {}\n\n{}    {}".format(pad, language, pad, value))
    return ("\n\n").join(out).lstrip()


def render(texts):
    rows = []
    for command in ("export", "import"):
        upper = command.upper()
        usage = usage_forms(texts["USAGE_" + upper], command)
        whole = paragraphs(texts["DESCRIPTION_" + upper])
        folder = paragraphs(texts["DESCRIPTION_{}_FOLDER".format(upper)])
        if any(kind == "command" for kind, _ in whole):
            fail("`state {}`'s file help now holds an example; show it in place of "
                 "FILE_EXAMPLES".format(command))
        examples = [value for kind, value in folder if kind == "command"]
        if len(examples) != 1 or folder[-1][0] != "command":
            fail("`state {}`'s folder help does not end in one example".format(command))
        if not matches(examples[0], usage[1]):
            fail("`state {}`'s folder example {!r} does not follow its usage {!r}".format(
                command, examples[0], usage[1]))
        if not matches(FILE_EXAMPLES[command], usage[0]):
            fail("the file example {!r} does not follow the usage {!r}".format(
                FILE_EXAMPLES[command], usage[0]))
        file_cell = [("usage", usage[0])] + [("text", inline(v)) for _, v in whole] \
            + [("command", FILE_EXAMPLES[command])]
        folder_cell = [("usage", usage[1])] + [
            ("text", inline(v)) if kind == "text" else ("command", v) for kind, v in folder]
        words = set(" ".join(usage).replace("[", " ").replace("]", " ").split())
        for _, shown, commands, _ in ARGUMENTS:
            if command in commands and not set(shown) <= words:
                fail("the usage of `state {}` does not show {}".format(command, ", ".join(shown)))
        rows.append((command, inline(texts["HELP_" + upper]), file_cell, folder_cell))

    out = [GENERATED_BANNER.format(script=os.path.basename(__file__)).rstrip("\n"), "",
           ".. list-table::", "    :header-rows: 1", "    :widths: 18 41 41", "",
           "    * - Command", "      - To or from a file", "      - Through a folder your team shares"]
    for command, summary, file_cell, folder_cell in rows:
        out.append("    * - ``state {}``\n\n        {}".format(command, summary))
        out.append("      - " + cell(file_cell, 8))
        out.append("      - " + cell(folder_cell, 8))
    return "\n".join(out) + "\n"


def argument_rows(texts):
    rows = []
    for _, shown, commands, constant in ARGUMENTS:
        help_text = texts[constant.split(".")[1]]
        rows.append((" or ".join("``{}``".format(name) for name in shown),
                     ", ".join("``{}``".format(command) for command in commands),
                     inline(help_text)))
    return rows


def main():
    record = read_json(STAGED_RECORD)
    if ENGINE not in record:
        fail("{} records no {}".format(os.path.relpath(STAGED_RECORD, REPO_ROOT), ENGINE))
    ref = record[ENGINE]["ref"]
    checkout = os.path.join(stage_siblings(), ENGINE)
    if os.path.isdir(checkout) \
            and run_git(checkout, "cat-file", "-e", ref + "^{commit}")[0] != 0:
        fail("the checkout {} does not hold the staged commit {}; fetch it".format(
            checkout, ref[:12]))
    if not os.path.isdir(checkout):
        if os.environ.get("STAGE_SIBLINGS"):
            fail("{} holds no checkout of {} at its staged commit {}".format(
                stage_siblings(), ENGINE, ref[:12]))
        for path in (INC, CSV):
            if not os.path.isfile(path):
                fail("{} is missing, and {} has no checkout here to write it from".format(
                    os.path.relpath(path, REPO_ROOT), ENGINE))
        print("{}: no checkout of {} at {}; the committed help is left unchecked".format(
            os.path.basename(__file__), ENGINE, ref[:12]))
        return

    def source(name):
        code, out, err = run_git(checkout, "show", "{}:{}{}".format(ref, PACKAGE, name),
                                 strip=False)
        if code != 0:
            fail("{} at {} has no {}{}: {}".format(ENGINE, ref[:12], PACKAGE, name, err.strip()))
        return out

    texts = {}
    for name in ("state_texts.py", "state_place_texts.py"):
        found = constants(source(name), name)
        clash = sorted(key for key in set(texts) & set(found) if texts[key] != found[key])
        if clash:
            fail("{} and an earlier file both define {}".format(name, ", ".join(clash)))
        texts.update(found)
    needed = {"HELP_EXPORT", "HELP_IMPORT", "USAGE_EXPORT", "USAGE_IMPORT", "DESCRIPTION_EXPORT",
              "DESCRIPTION_IMPORT", "DESCRIPTION_EXPORT_FOLDER", "DESCRIPTION_IMPORT_FOLDER"}
    needed |= {constant.split(".")[1] for _, _, _, constant in ARGUMENTS}
    missing = sorted(needed - set(texts))
    if missing:
        fail("{} at {} has no string constant {}".format(ENGINE, ref[:12], ", ".join(missing)))
    check_cli(source("cli.py"))
    write_text(INC, render(texts))
    write_csv(CSV, argument_rows(texts))


if __name__ == "__main__":
    main()
