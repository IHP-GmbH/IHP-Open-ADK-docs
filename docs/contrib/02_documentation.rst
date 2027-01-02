Contributing to this documentation
==================================

.. include:: /common.inc

This site lives in its own repository and documents code it does not own. The
sources are pinned as git submodules under ``src/``, and the files listed under
`What is generated`_ are generated from them rather than typed. The rest is
written by hand: the prose, the other tables and the other command outputs.
Where it and a generated file differ, the generated file describes the pinned
code.

Two kinds of source are not submodules here. The KiCad fork, |kicad-repo|, is
pinned by ADK-Tools. The flow engines, such as packaging-flow and
assembly-lvs, are staged by ADK-Tools from pinned commits, and they are not
public yet.

Getting a local build
---------------------

.. include:: ../../README.rst
    :start-after: .. build-steps-start
    :end-before: .. build-steps-end

.. important::
   The build must be warning free. ``-W`` is set in the Makefile and
   ``fail_on_warning: true`` is set for Read the Docs, so a warning is a broken
   build, not a cosmetic issue.

What is generated
-----------------

``docs/scripts/`` reads the submodules and writes the rule tables, the adapter
tables, the version matrices, the command line transcripts, the image build
and update recipes, the interposer stack table, the coordinate values the
format and flow pages quote and the constants the admission and entry pages
quote. Never edit the generated files: they are overwritten on every build.

.. list-table::
    :header-rows: 1
    :widths: 32 68

    * - Script
      - Produces
    * - ``gen_rule_tables.py``
      - The ASM and IXN rule and parameter tables under ``adk/tables/``, and
        the rule counts in ``adk/tables/_rule_counts.inc``.
    * - ``gen_adapter_table.py``
      - The shipped interposer and interconnect adapter tables. The interposer
        table lists only the contract inputs each adapter declares.
    * - ``gen_connection_methods.py``
      - The tables of connection methods in ``tools/tables/``, one row for each
        method in the registry of the interconnect PDK.
    * - ``gen_version_matrix.py``
      - ``tools/tables/versions.csv``, the pinned component matrix;
        ``tools/tables/schema_versions.csv``, the format and schema versions;
        ``tools/tables/staged_engines.csv`` and the engine version
        substitutions in ``tools/_staged_engines.inc``; ``_counts.inc``, the
        interposer layer and rule deck counts, the widest wire that needs no
        slits (``Slt.c``, which it holds the interposer routing technologies
        to), and the ADK test count; and
        ``formats/_vendored_state.inc``, the state of the ADK's vendored
        ``.chiplet`` reader and the release of the one gds2kicad vendors.
    * - ``gen_cli_usage.py``
      - The ``--help`` transcript of each ADK command line tool, under
        ``adk/_usage/``.
    * - ``gen_build_recipe.py``
      - ``install/_recipe/*.sh``, one file for each step of the build and of
        an update, copied from the ADK-Tools README with the pinned release tag, and the
        ``|release-tag|`` substitution in ``install/_release_tag.inc``.
    * - ``gen_frame_values.py``
      - ``_frame_values.inc``: the interposer PDK's mount plane, each die's
        method, stack, pitch and spacing, the dimensions and die z of the
        specification's worked example and of the reference design, the
        reference die's origin offset (read from its GDS with KLayout), the
        positions Chiplet Studio's round-trip test asserts and the z
        tolerance of ``chiplet2dbx``. Also the specification excerpts under
        ``formats/_excerpts/`` and the usage-class table. It fails when a
        file's plane disagrees with the PDK key, when a die z is not written
        as the plane plus the die's stack, or when an interposer does not sit
        at z 0, which the pages' sums assume.
    * - ``gen_admission_values.py``
      - ``_admission_values.inc``: the strict admission revision and contract
        minor, the component type table, and the profile, schema versions and
        limits of the resolved v2 entry, all read from the ADK's constants. It
        fails when an exit code mapping or the handling of
        ``DieContractIncomplete`` no longer matches what the pages say.
    * - ``gen_interposer_stack.py``
      - ``tools/tables/interposer_stack.csv``, the interposer metal stack,
        and the passivation values in ``tools/_interposer_stack.inc``. It
        fails when a layer does not start where the one below it ends, or
        when the mount plane is no longer the top of TopMetal2.
    * - ``gen_example_blocks.py``
      - The shell blocks and the system file of each typical application the
        from-scratch guide includes, and in ``_blocks/<example>/values.inc``
        the values its prose states about them, read from the blocks and from
        the output the examples captured on the reference image. It renders
        them from the adk-examples commit pinned in
        ``_blocks/ADK_EXAMPLES_COMMIT`` when ``ADK_DOCS_EXAMPLES_ROOT`` names
        a clone holding it, and fails when that commit's ``release-lock.json``
        names another ADK-Tools commit than ``src/ADK-Tools``. Without a
        clone, as in the public build, it verifies the committed files against
        ``_blocks/SHA256SUMS`` and the pin. ``--pin <rev>`` moves the pin and
        renders. ``--folders <rev>`` records the example folders of a commit in
        ``_blocks/EXAMPLE_FOLDERS``, and every run holds the folders
        ``examples.rst`` names to that list. It needs no release lock.
        ``make -C docs check-blocks`` (local) compares the committed
        files with what the pinned commit renders. At a pin move, read again
        the few values the guide still types by hand; a comment at the top of
        ``from_scratch.rst`` names them.
    * - ``gen_shared_data.py``
      - The four tables of :doc:`/formats/00_shared_data`, from the rows it
        holds and from ADK-Tools' ``ci/contract-registry.json``. It fails when
        an owner's file or schema is missing at its pin, when a reader or
        writer file no longer names the datum, or when the linked page does
        not. Readers in the staged engines are checked at the commits
        ``tools/tables/staged_engines.json`` records, in a checkout beside
        this repository or in ``STAGE_SIBLINGS``; without one, as in the
        public build, their rows are written unchecked. It checks all the
        staged engines or none: with ``STAGE_SIBLINGS`` set, or with some
        checkouts found and others not, a missing engine fails the run. A new
        shared file is a new row in the script.
    * - ``gen_state_help.py``
      - ``tools/_state_share.inc`` and ``tools/tables/state_share_arguments.csv``:
        the help of packaging-flow's ``state export`` and ``state import``,
        quoted from its source at the commit ``tools/tables/staged_engines.json``
        records. It fails when ``cli.py`` builds either command with text the
        page does not quote, or when a help text would read as markup. Without
        a checkout of packaging-flow, as in the public build, the committed
        files are left as they are. A checkout that does not hold the staged
        commit fails the run, and so does a missing one with
        ``STAGE_SIBLINGS`` set.
    * - ``gen_mixed_simulation.py``
      - ``tools/14_mixed_simulation.md``: chiplet-cosim's own page on mixed
        simulation, at the commit ``tools/tables/staged_engines.json`` records,
        with the few passages this site words in another way held in the script.
        It fails when one of those passages changed in the source. Without a
        checkout of chiplet-cosim, as in the public build, the committed page
        is left as it is, and the script fails when that page is missing or
        names another commit.
    * - ``check_validation_rules.py``
      - Nothing. It fails when the validation rules on
        :doc:`/formats/01_chiplet` drift from the specification's numbering.
    * - ``check_bump_mirror.py``
      - Nothing. It reads ``bump_mirror.py`` and its tests out of the pinned
        OpenIntM4TM2 commit and fails, naming the statement, when the exit
        codes or the ``--auto-resolve-best-effort`` behaviour that
        :doc:`/tools/05_openintm4tm2` states in prose no longer hold, or when
        a test that pins those exit codes is gone.
    * - ``check_exit_codes.py``
      - ``tools/tables/packaging_flow_exit_codes.json``: the exit codes of
        packaging-flow's message catalog at the commit
        ``tools/tables/staged_engines.json`` records. It fails when the table
        on :doc:`/tools/10_packaging_flow` misses a code, lists one twice or
        lists one the catalog does not have. Without a checkout of
        packaging-flow, as in the public build, it holds the page to the
        committed file.
    * - ``check_review_texts.py``
      - Nothing. It fails when the review texts file shown on
        :doc:`/tools/10_packaging_flow` names a text packaging-flow does not
        have, or a rev other than the text's own, at the commit
        ``tools/tables/staged_engines.json`` records. Without a checkout of
        packaging-flow, as in the public build, it checks nothing.
    * - ``check_editorial.py``
      - Nothing. Continuous integration runs it after the build. It fails when
        a published file breaks one of the `Editorial rules`_ below that a
        pattern can catch.
    * - ``shell_blocks.py``
      - Nothing. An extension the build itself loads: it fails the build on a
        long or commented shell block, as `Shell blocks`_ below says, and adds
        the directive ``folded``.
    * - ``_common.py``
      - Nothing. The helpers every generator shares, among them the check
        that each submodule is checked out clean at its pin.

The generators fail the build when the source drifts from what is documented.
Adding a rule to a deck without describing it, renaming a command line tool, or
removing a required key from an adapter all stop the build with a diagnostic
rather than silently producing a table that no longer matches the code.

Continuous integration re-runs every generator and fails if the working tree is
then dirty, which is what proves the published tables match the pinned revisions.

Shell blocks
------------

A shell block holds one step, and the text says what the step does and what the
reader should see. It has at most eight lines, blank and continued ones
included, and at most one comment line. The build counts the blocks as a reader
sees them, so a block included from another file counts too. The README blocks
of the examples may keep their comments, because they are copied word for word.
Pages built from a source repository follow that repository's own rules.

A long block that cannot be cut goes into the directive ``folded``, and its page
and title go into ``shell_blocks_folded`` in ``docs/conf.py``:

.. code-block:: rst

    .. folded:: The packages

        .. code-block:: bash

            sudo apt-get install -y ...

Updating to newer sources
-------------------------

.. code-block:: bash

    git submodule update --remote src/IHP-Open-ADK
    git add src/IHP-Open-ADK
    git diff --cached --submodule=log src/IHP-Open-ADK
    make -C docs preprocess
    git diff

The generators refuse a submodule whose checkout differs from the commit the
index pins, so stage the new pin before regenerating. The staged engines are
not submodules: when the ADK-Tools pin moves one in its ``staging.pin``,
regenerate with a checkout of that engine holding the new commit, beside this
repository or in the directory ``STAGE_SIBLINGS`` names. Without one,
``gen_version_matrix.py`` fails rather than keep the old version.

The engines' commits are local-only, so continuous integration and Read the
Docs cannot read their versions. There the script reuses
``tools/tables/staged_engines.json``, the distribution and version last read
for each commit, as long as the commit still matches ``staging.pin``. That
file is a reviewed input, not a generated proof: only a local run with the
sibling checkouts verifies it, and the script prints, for each engine, whether
its version came from ``pyproject.toml`` or from the record. Never edit it by
hand.

A tree ``staging.pin`` stages that is also a submodule here is pinned at the
staged commit. The one exception is a staged commit the public remote does not
carry: the submodule may then pin one of the tree's ``STAGE_*_EXTRA_REFS``
instead, the public commit staging.pin names beside it, as long as both
commits have the same tree. The script checks the trees with a checkout that
holds the staged commit and records the pair and its tree in the same file,
which CI and Read the Docs then reuse. A ``STAGE_`` line of a kind the script
does not know stops it.

ADK-Tools pins this repository, so at a release ``src/ADK-Tools`` stays one
step behind the other pins until the release writer moves it and regenerates.
A submodule pinned ahead of the commit ADK-Tools stages is accepted only as a
recorded lag: run ``STAGE_ACCEPT_LAG=<path> make -C docs preprocess`` with the
submodule's history present, and the script checks that the staged commit is
an ancestor of the pin and writes the pair to the same file with
``"lag": true``. When the pin is a squash of the line that holds the staged
commit, the staged commit is not its ancestor. Name the path as
``STAGE_ACCEPT_LAG=<path>=<sha>`` instead, where ``<sha>`` is a commit of that
line, present in ``src/<path>``, whose tree equals the pin's. The script checks
the tree and the ancestry against it. That check is the author's, run once: the
record keeps only the pair, so CI needs neither that commit nor its history.
To check a recorded pair again, delete its entry and rerun with the variable.
The entry drops out when the pins meet again.

The version of each tool comes from the tool itself: the reader of
chiplet-system-spec, a ``VERSION`` file, ``pyproject.toml``, or
``CMakeLists.txt`` for Chiplet Studio. For the KiCad plugin, gds2kicad and
Chiplet Studio that number counts only when the pinned commit has a
``CITATION.cff``; the releases before it are named by their release tag.

The ``--cached`` diff lists the commits the move pulls in. Review the diff in the generated tables.
It tells you exactly what changed in the code that this site makes claims
about, and therefore which prose needs rereading.

Pages a repository keeps for this site
--------------------------------------

A repository can keep pages for this site in its own ``docs/`` folder, in
Markdown or reStructuredText. They are built as they stand, with no copy and no
include page in between. Three things wire one in, all in the same change:

- the repository is a submodule under ``src/``, and is listed under
  ``submodules: include`` in ``.readthedocs.yaml``, so the hosted build checks
  it out;
- ``docs/_repos/<name>`` is a relative symlink to ``../../src/<name>``, the
  submodule itself and never a checkout beside this repository, so it resolves
  in any clone with its submodules;
- a toctree on one of this site's pages names the repository's index, as
  ``/_repos/<name>/docs/index``.

``REPO_PAGES`` in ``conf.py`` builds every ``docs/`` folder under ``_repos/``
and nothing else from the repository. A repository whose pages live elsewhere
adds its own patterns there. Building the pages from the repository's tree is
what keeps their relative includes and links working: a page included from
this site would resolve them against the including page instead.

Writing conventions
-------------------

Pages are reStructuredText and follow the conventions of the sibling PDK
documentation at https://ihp-open-pdk-docs.readthedocs.io.

- Page titles use ``=``, sections ``-``, subsections ``~``.
- Double backticks for paths, environment variables, commands and identifiers.
- Reference other pages with ``:doc:`` and an absolute path.
- ``.. warning::`` is reserved for status and risk. Prefer ``.. note::`` and
  ``.. tip::`` elsewhere.
- Rule and parameter tables are ``.. csv-table::`` reading a generated file. The
  CSV has no header row; the headers live in the directive.
- Include ``/common.inc`` on any page that uses a substitution.

Editorial rules
---------------

This section is the authoring contract. The constraints below are factual or
legal rather than stylistic, and a pull request that breaches one will be sent
back even if the prose is good.

- Never describe electromagnetic or thermal results as measured. They are
  numerically verified.
- Never write "signoff-grade" or "production-grade". This is a preview release.
- Do not claim to be the first or the only one, also not with "to our knowledge".
  Say what the kit does and what it is tied to. Never claim primacy over other
  open work in the field.
- Never describe a complete assembly as fabricated. The interposer process has
  been fabricated several times at IHP, which is a statement about process
  maturity.
- Never present 3Dblox as closed or proprietary. It has an open implementation.
- Cite the 3Dblox standard with its year, as IEEE 3537-2026. A draft project
  number without a year fails the editorial check.
- Automated 2.5D place and route is a proof of concept. Do not present it as
  more than that.
- Do not name a bumping or packaging vendor in the site's own prose. Write "the
  bumping vendor" or "the vendor's Cu-pillar table". A vendor name that appears
  inside a file quoted verbatim from a source repository stays as it is, because
  changing it would make the documentation misdescribe the file.
- Assembly LVS ships as ``assembly-lvs``. Describe what it checks together with
  what it does not, as :doc:`/tools/09_assembly_lvs` does. Never present a
  match as sign-off, as per-die LVS or as an electrical check, and make no
  benchmark or primacy claim for it.
- No em-dashes and no emojis anywhere. This covers the upstream pages the site
  builds as they stand: a dash in one is fixed upstream, and until the pin
  moves past the fix the file is listed, with the date, as an exemption in
  ``docs/scripts/check_editorial.py``.
- British spelling throughout, except in verbatim quotations of file names,
  command output and tool user-interface strings.
- Do not present the shipped rule values as foundry rules. Read
  :doc:`/adk/09_registries` for what provenance each one actually has.
- Do not number figure captions. Write the caption text only, with no
  "Figure N." prefix. ``numfig`` is deliberately off: Sphinx numbers per
  document, so a figure reused on two pages would carry two different numbers,
  and no prose on this site cites a figure by number. Every figure sits next to
  the paragraph it illustrates. If a paginated build is ever added, that is the
  moment to reconsider ``numfig`` deliberately.
- A figure enters as a rendered SVG with a same-name PDF, text outlined, and a
  page references it as ``/_figures/<name>.*``: the HTML build takes the SVG
  and the PDF build the PDF. Drawing sources and render tooling stay out of the
  repository, and a new or changed figure comes in the documentation's house
  style. Screenshots and other images a tool produced stay PNG.
