chiplet-die-flow
================

.. include:: /common.inc
.. include:: /tools/_staged_engines.inc

``chiplet-die-flow``, the die flow, builds one die of a multi-die system and
hands it over as a **ready die**: the layout, its pin list and a contract that
says what was built and how. It runs LibreLane on your die's configuration,
reads the result back, and writes the files that
:doc:`/tools/10_packaging_flow`, :doc:`/tools/11_interposer_pnr` and
:doc:`/tools/09_assembly_lvs` need to treat the die as a part.

It is for whoever designs a die that goes into an assembly. You keep authoring
your LibreLane project as usual; the die flow adds the step that turns a
finished run into something the rest of the flow can check.

chiplet-die-flow |chiplet-flow-version| ships in the ADK-Tools image as the
``chiplet-die-flow`` command, staged as
``/opt/adk-tools/staging/chiplet-flow``. It is licensed GPL-3.0-or-later.

.. warning::
   The die flow is part of the |current-status|. A ready die records the
   results of its build's checks; it does not qualify the die, and it is not a
   foundry sign-off.

This page covers ``build-die``, ``die-view``, ``emit-ready-die``,
``derive-padring-die``, ``pad-frame`` and ``emit-partner-die``. ``chiplet-die-flow <command>
--help`` lists every option of a command.

Five commands are not covered here. ``prepare-die`` makes the die project
``build-die`` builds for a bondpad-only die, a pad frame around a core: it
stages and builds the core, then stages the die project around it.
``check-die-project`` reads that project back without changing anything and
says whether it is still as prepared. ``emit-eda-views`` copies a built
die's EDA views (DEF, SDC, LEF, Liberty, SPEF, pins and gate-level Verilog)
from its LibreLane run into a record bound by digest. ``die-abstract`` writes
the die abstract (``abstract.json`` and ``abstract.gds``) into a die folder
that has none, and ``door-library`` writes ready dies as a library for the Door
project editor. For a bondpad-frame
die, start from the template in ``templates/chiplet-full/README.md`` of the
staged tree.

The ready die
-------------

A ready die is a directory of four files that move together:

.. list-table::
    :header-rows: 1
    :widths: 28 72

    * - File
      - What it holds
    * - ``layout.gds``
      - The die layout.
    * - ``pins.json``
      - The die's pad inventory, in the form :doc:`/formats/07_pin_lists`
        describes.
    * - ``build-record.json``
      - The record of the build: the tools and the PDK revision it ran with,
        and the results of its checks.
    * - ``die-contract.json``
      - The die contract, described below.

Beside them the die flow writes the die abstract, ``abstract.json`` and
``abstract.gds``, with the outline and every pin, when the die allows it.

The directory is relocatable: every path inside is relative to the contract.
A packaging-flow run admits a ready die from its contract and places it. The
two dies of ``two_die_echo_shifted_gf180`` (:doc:`/examples`) are ready dies
of this kind, one built on IHP SG13G2 and one on GF180MCU.

The die contract
----------------

The die contract, schema ``die-output-contract``, is a producer-side
description of a built die. It says which process produced the die, which pad
inventory is authoritative, what each terminal is for, and what verification
was recorded over the die's bytes. It refers to the pad inventory and the
layout by SHA-256 digest rather than by name, so a contract is about specific
bytes; pad geometry is not copied into it, it stays in ``pins.json``.

A contract is not a qualification of the die, not a fabrication approval, and
not a claim that the die is compatible with any assembly. It carries no die
LVS verdict either: that stays in the record of the run that built the die.

The die flow writes contract version 1.1, or 1.2 when ``--supply-volts FILE``
(on ``emit-ready-die``, and on ``build-die``, which forwards it) states the
die's supply voltages. ``FILE`` is a JSON object of supply domain to nominal
volts, for example ``{"VDD": 1.2, "VSS": 0}``. Its keys must be exactly the
domains the power and ground terminals name, a ground domain is 0 and a power
domain is above 0. A 1.2 contract carries them as ``supply_domains``, and the
build record binds the file by name and digest.

A contract is read by a strict reader, ``chiplet_format_io`` from the
reference readers of |spec-repo|, which versions its own boundary as a reader
revision. The image stages reader revision 5, the only one packaging-flow and
the die flow accept. It reads contracts up to version 1.3, where a supply
domain may also state its current. A reader the die flow cannot use stops it
with exit 11 before anything is read.

Building a die
--------------

Your die project is a LibreLane project whose configuration
(``librelane/config.yaml`` unless ``--config`` names another) selects
``meta.flow: Chiplet``. Ask first what a build would be, which starts nothing,
then build it and emit the ready die:

.. code-block:: bash

    chiplet-die-flow build-die --instance <die> --technology sg13g2 \
        --run-dir <die_project> --plan
    chiplet-die-flow build-die --instance <die> --technology sg13g2 \
        --run-dir <die_project> --out <build_dir> \
        --opening-purpose aperture --ready-out <ready_die>

``--technology`` is the one your system declares for the die, ``sg13g2``,
``sg13cmos5l`` or ``gf180mcu``. ``<build_dir>`` gets ``build.json``, the record of the build, and
``<ready_die>`` gets the four files. ``--opening-purpose`` states what the bound
pad opening layer is, a passivation ``aperture`` or a ``conductor``. ``--tier``
is ``hermetic`` (no tool started), ``smoke`` (stops after the step
``--smoke-to`` names, with no die GDS) or ``full`` (RTL to GDS, the default).
``build-die`` exits 0 once ``build.json`` is complete, whatever its DRC and LVS
say: read the record, not the exit code.

Some faults do stop the build, and ``build-die`` then exits 1. The LibreLane log
says where.

- A pad does not reach its core pin through metal, or metal joins the pads of two
  nets.
- A signal edge is slower, or a load heavier, than the cell library allows. Its
  delay tables do not hold beyond that. This stops the build after its last step,
  so DRC and LVS have run by then; the message names the worst pin and the report
  with the full list. ``MAX_SLEW_VIOLATION_CORNERS`` and
  ``MAX_CAP_VIOLATION_CORNERS`` choose the timing corners that count; the default
  is all.
- Two bump pads, or a bump pad and the seal ring, are too near each other. This
  stops before LibreLane routes anything.
- The layout does not open as many pads as the configuration places.

An IHP PDK has two DRC files. The build runs both, and counts their errors apart:
``klayout_drc`` and ``klayout_drc_extra`` in ``build.json``. Only the second file
has the latch-up rules and the rules for via arrays and the metal at a via's end.

Inside the image, ``build-die`` runs the LibreLane the image carries, against
its IHP SG13G2 PDK unless ``--pdk-root`` names another. The image also holds
ihp-sg13cmos5l (see below). A die configured for any other PDK needs the root of
that PDK in ``--pdk-root``. The image's Magic is older than the PDK's techfiles require, so a
LibreLane ``Classic`` flow fails there at its Magic stream-out. The
``Chiplet`` flow runs no Magic step.

A LibreLane run you already have becomes a ready die in two steps:

.. code-block:: bash

    PDK_ROOT=$ADK_NIX_SG13G2_PDK chiplet-die-flow die-view \
        --config <config.yaml> --run-dir <run> -o <view.json>
    PDK_ROOT=$ADK_NIX_SG13G2_PDK chiplet-die-flow emit-ready-die \
        --view <view.json> --run-dir <run> \
        --instance <die> --opening-purpose aperture --output <ready_die>

In the tools image, LibreLane builds against the SG13G2 PDK that
``$ADK_NIX_SG13G2_PDK`` names, not the one ``$PDK_ROOT`` names, and
``die-view`` refuses a run whose PDK differs from ``$PDK_ROOT``. Set it on each
command as shown, never with ``export``: KLayout and the assembly DRC read
``$PDK_ROOT`` too.

For a die in ihp-sg13cmos5l, set ``PDK: ihp-sg13cmos5l`` in its configuration,
give ``build-die`` the options ``--technology sg13cmos5l`` and
``--pdk-root "$ADK_NIX_SG13CMOS5L_PDK"``, and set
``PDK_ROOT=$ADK_NIX_SG13CMOS5L_PDK`` on ``die-view`` and ``emit-ready-die``.

The image's copy of ihp-sg13cmos5l renames one setting of the PDK, ``PAD_LIBS``, so
that this LibreLane does not read it. The timing of the PDK's own IO pads is then
not read, and no path through one of these pads is timed. A clock that enters
through such a pad reaches no register in LibreLane's timing reports, also when you
define it on the pad's core-side pin. The reports then show no violation, because
they hold no path.

For a die with these pads, name one of their timing files in ``EXTRA_LIBS``.
LibreLane then reads that one file for every timing corner, so the pads have the
right timing in one corner only. Define the clock on the port, as for any other die.

For a die in GF180MCU, set ``PDK: gf180mcuD`` in its configuration, and give
``build-die`` the options ``--technology gf180mcu`` and
``--pdk-root "$GF180MCU_PDK_ROOT"``. With ``--ready-out`` it writes the ready die
in the same call. Otherwise set ``PDK_ROOT=$GF180MCU_PDK_ROOT`` on ``die-view``
and ``emit-ready-die``.

.. _gf180_pin_names:

The PDK's LVS rule file for GF180MCU does not compare the names of the die's pins.
If two signals are exchanged between the core's netlist and its layout, the LVS can
still end with "Netlists match". To compare the names yourself, save this as
``pin_names.py``. It reads the report of the LVS:

.. code-block:: python

    import sys
    import klayout.db as db

    report = db.LayoutVsSchematic()
    report.read(sys.argv[1])
    top = next(report.netlist().each_circuit_top_down()).name
    pairs = [c for c in report.xref().each_circuit_pair() if c.first() and c.first().name == top]
    name = lambda pin: pin.name() if pin else "none"
    pins = [(name(p.first()), name(p.second())) for c in pairs for p in report.xref().each_pin_pair(c)]
    wrong = [p for p in pins if p[0].upper() != p[1].upper()]
    for layout, netlist in wrong:
        print(f"{layout} in the layout is {netlist} in the netlist")
    print(f"{top}: {len(pins) - len(wrong)} of {len(pins)} pins have the same name on both sides")
    sys.exit(bool(wrong) or not pins)

Run it on the report in the run folder of the die build. In the container:

.. code-block:: bash

    /opt/adk-tools/venv/bin/python3 pin_names.py \
        <run folder>/*-chipletflow-bondpadlvs/reports/lvs.klayout.lvsdb

It prints each pin whose name differs, and then exits 1. It also exits 1, with
``0 of 0 pins``, when the LVS found no match. If a name differs, correct the core's
netlist or layout and build the die again.

``die-view`` reads the run and binds the die's pads to its GDS. A run the
configuration did not build is refused. ``emit-ready-die`` writes the four
files, has the strict reader admit the contract again, and prints the digests
of what it wrote. A refusal exits 1 and leaves no directory, except a contract
the reader would not admit, which is kept as the evidence.

Loads, wires and cells on the pads
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Loads.** A load you state for a pad begins at the pad's top surface. The flow
adds the pad's own metal. It does not add the metal fill under the pad: add that
part to your load yourself (:ref:`release_known_issues`).

**Wires you draw.** ``CHIPLET_WIRES_DEF`` in the die's ``config.yaml`` names a DEF
file with wires of nets that have a pad, for example a wide signal wire. Draw a
signal net whole, from its pad to every pin: the routers leave it alone and do not
finish it. Supply wires are added to the generated grid.

**Cells on a pad's net,** such as a protection diode, are placed by you and listed
in ``interface.py`` as ``NET_CELLS``. The flow does not wire the supply pins of such
a cell: you draw those wires too. It does not check what the cell does.

The die flow's ``docs/commands.md`` describes the settings and their limits. In the
image it is under ``chiplet-flow`` in the staged sources.

Dies the die flow did not build
-------------------------------

Three more commands make a ready die without building one. Two are below;
the third, ``emit-partner-die``, has a section of its own after them.

- ``derive-padring-die`` takes a full chip with a pad ring made by LibreLane's
  stock Chip flow. It reads the run's final DEF, netlist and GDS, checks each
  bond pad's net against a structural netlist of the top, and writes the same
  four files. The die's DRC, antenna and LVS counts are the run's, quoted;
  nothing inside the die is checked again. A net carried by several ring pads
  is refused today.
- ``pad-frame`` writes a die of which only the size and the pads are known:
  the technology's bond pad at every pad position, the die outline and each
  pad's name. Its build record says ``pad-frame-not-a-circuit`` and holds no
  check counts, and an assembly places such a die only on a person's
  admission.

.. _chiplet_flow_emit_partner_die:

emit-partner-die
~~~~~~~~~~~~~~~~

A die whose owner hands over a package instead of a layout enters through:

.. code-block:: bash

    chiplet-die-flow emit-partner-die --package PKG.json --output DIR [--report R.json]

``PKG.json`` is the black-box pad map at version 1.1, the partner die package
(:doc:`/formats/09_partner_die_package`): the die's name, outline and
thickness, the owner's process ids, each pad's centre, size, net, direction
and role (optionally its port and ordinal), the supply volts of every power
and ground net, and the owner's signoff statement, with optional CDXML and
3Dblox references. Every rule is checked before anything runs; a broken one
refuses (exit 1) naming the key and the pad, and leaves no directory behind.
``DIR`` must not exist yet; its parent folder must.

The command writes the four ready-die files into ``DIR``, the package itself as
``declaration.json`` and, when it can be drawn, the die abstract
(``abstract.json`` and ``abstract.gds``). The four files are:

- ``layout.gds``, a pads-only layout drawn from the package on the shared pad
  vocabulary. The generator runs under the interpreter
  ``CHIPLET_FLOW_PADMAP_PYTHON`` names, from the gds2kicad tree
  ``GDS_TO_KICAD_ROOT`` names, with the vocabulary of the ADK ``ADK_ROOT``
  names when that tree holds one.
- ``pins.json``.
- ``die-contract.json``, contract 1.2, stating the voltages.
- ``build-record.json``, with status ``partner-declared``, not qualified, the
  signoff carried verbatim and never judged, and the reader release the
  writer ran with.

The folder is re-admitted by the strict reader before it appears, and the
command prints each file's digest. ``--report`` writes the command, the
package digest, each output's digest, which vocabulary the generator read
(``adk`` or ``fallback``) and the refusal if there was one, so a caller reads
the result without parsing standard output. The GDS carries no write date, so
the same package written twice gives the same bytes.

The die then enters an assembly as any ready die built elsewhere does: placed
under an admission statement, its internals not claimed
(:ref:`packaging_flow_black_box`).

What a ready die records
------------------------

The build record carries the checks read from the LibreLane run that built the
die: the error counts of both DRC files, the density and the antenna decks with
the digest of the layout each read, the LVS verdict as the build recorded it, and an XOR of
the die view against the layout. A check that does not hold reads ``fail``, and
one the run holds no evidence for is left out for admission to read as a gap.
The record's status is ``built-not-qualified``. The record names the PDK
revision the build resolved. None of this qualifies the die: the record is a
quote of what the build said, bound to the bytes it said it about. At a die's
checkpoint packaging-flow takes the LVS result from this record. It runs the
die's DRC itself for ihp-sg13g2, ihp-sg13cmos5l and gf180mcuD, and for a die of
another PDK it takes that result from the record too.

Runs belong to packaging-flow
-----------------------------

The die flow builds one die per command. Chaining dies into an assembly is
packaging-flow's job: it starts ``chiplet-die-flow build-die`` as a process
for each die a run builds. ``run``, ``resume``, ``status`` and ``verify`` here
print one line naming packaging-flow and exit 1. Output from version 0.2.0:

.. code-block:: text

    chiplet-die-flow run: runs are packaging-flow's; use packaging-flow run

Roots
-----

A build reads the PDK under ``PDK_ROOT`` (or ``--pdk-root``), runs LibreLane
through the launcher ``CHIPLET_FLOW_LIBRELANE_LAUNCHER`` names, with its
SHA-256 in ``CHIPLET_FLOW_LIBRELANE_LAUNCHER_SHA256`` (both or neither), and
reads layouts with the interpreter ``CHIPLET_FLOW_PADMAP_PYTHON`` names. The
image sets all of them. ``CHIPLET_FLOW_THREAD_CAP`` caps the threads a build
uses; by default the die flow leaves a share of the host's memory and cores
free.

Exit codes
----------

Codes are never renumbered, only added.

.. list-table::
    :header-rows: 1
    :widths: 12 88

    * - Code
      - Meaning
    * - 0
      - Success. For ``build-die``: ``build.json`` is complete, whatever its
        DRC and LVS say.
    * - 1
      - A typed refusal; also ``run``, ``resume``, ``status`` and ``verify``.
    * - 2
      - A command line the parser refuses.
    * - 3
      - ``prepare-die``: the core build failed.
    * - 6
      - The build could not be bound to one run directory.
    * - 7
      - Internal error: one line on standard error names the log with the
        traceback.
    * - 11
      - The installed reader cannot admit a die contract.
    * - 130
      - Interrupted.
