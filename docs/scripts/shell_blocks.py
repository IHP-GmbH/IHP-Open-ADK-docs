# Copyright 2026 IHP Open ADK Authors
# SPDX-License-Identifier: Apache-2.0
"""Sphinx extension: shell blocks stay short, and a long one is folded.

A reader pastes a shell block, so each holds one step. The check reads the
blocks Sphinx parsed, so a block that a page includes from another file counts
like one typed on the page. It warns, which fails the build under ``-W``:

- a block of more than MAX_LINES lines, blank and continued ones included;
- a block with two or more comment lines: an explanation belongs in the text.
  The README blocks of the examples are exempt, because they are copied word
  for word and their comments state the output the example's test expects.

A long block that cannot be cut goes into the directive ``folded``, closed until
the reader opens it, and its page and title go into ``shell_blocks_folded`` in
conf.py, one entry for one block, so that all exceptions stand in one place
where a reviewer sees them. An entry that no folded long block needs any more is
an error too::

    .. folded:: The packages

        .. code-block:: bash

            sudo apt-get install ...

Pages built from a source repository (``_repos/``) are not checked: a long block
there is that repository's to cut.
"""

from docutils import nodes
from sphinx.util import logging
from sphinx.util.docutils import SphinxDirective

MAX_LINES = 8
SHELL = {"bash", "sh", "shell", "console"}
EXAMPLE_BLOCKS = "/_blocks/"

logger = logging.getLogger(__name__)


class folded(nodes.General, nodes.Element):
    """Content behind a title the reader clicks. In the PDF, title and content."""


class Folded(SphinxDirective):
    has_content = True
    required_arguments = 1
    final_argument_whitespace = True

    def run(self):
        self.assert_has_content()
        node = folded(title=self.arguments[0])
        self.set_source_info(node)
        self.state.nested_parse(self.content, self.content_offset, node)
        return [node]


def visit_html(self, node):
    self.body.append('<details class="folded"><summary>{}</summary>\n'.format(
        self.encode(node["title"])))


def depart_html(self, node):
    self.body.append("</details>\n")


def visit_latex(self, node):
    self.body.append("\n\n\\noindent\\textbf{{{}}}\n\n".format(self.encode(node["title"])))


def depart_latex(self, node):
    pass


def fold_of(block):
    """The title the block is folded under, or None."""
    node = block.parent
    while node is not None and not isinstance(node, folded):
        node = node.parent
    return node and node["title"]


def problems(doctree, page, allowed):
    """(node, message) for each rule the page's shell blocks break. ``allowed``
    holds the titles of the page's folded long blocks."""
    found, used = [], set()
    for block in doctree.findall(nodes.literal_block):
        if block.get("language") not in SHELL:
            continue
        lines = block.astext().rstrip("\n").split("\n")
        if len(lines) > MAX_LINES:
            title = fold_of(block)
            if title in allowed and title not in used:
                used.add(title)
            else:
                found.append((block, "a shell block of {} lines, and the limit is {}: give each "
                                     "step its own block".format(len(lines), MAX_LINES)))
        comments = sum(line.lstrip().startswith("#") for line in lines)
        if comments > 1 and EXAMPLE_BLOCKS not in (block.source or ""):
            found.append((block, "a shell block with {} comment lines: say it in the "
                                 "text".format(comments)))
    found += [(doctree, "shell_blocks_folded names {!r} on {}, where no long block is folded "
                        "under that title".format(title, page))
              for title in allowed if title not in used]
    return found


def check(app, doctree):
    page = app.env.docname
    if page.startswith("_repos/"):
        return
    for node, message in problems(doctree, page, app.config.shell_blocks_folded.get(page, [])):
        logger.warning(message, location=node)


def check_pages(app, env):
    """An entry for a page that does not exist is never read by check()."""
    for page in sorted(set(app.config.shell_blocks_folded) - env.found_docs):
        logger.warning("shell_blocks_folded names the page %r, which does not exist", page)


def setup(app):
    app.add_config_value("shell_blocks_folded", {}, "env")
    app.add_node(folded, html=(visit_html, depart_html), latex=(visit_latex, depart_latex))
    app.add_directive("folded", Folded)
    app.connect("doctree-read", check)
    app.connect("env-updated", check_pages)
    return {"version": "1", "parallel_read_safe": True, "parallel_write_safe": True}
