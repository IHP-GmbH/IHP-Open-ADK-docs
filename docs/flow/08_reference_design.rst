Reference design
================

.. include:: /common.inc
.. include:: /_frame_values.inc

``two_die_interposer`` is the reference design of the |tools-repo| image: the
design the image build regenerates and checks itself against. Its assembly DRC
has to pass and its regeneration has to reproduce before an image is accepted.
It is two dies mounted face down on an IntM4TM2 interposer, attached by two
*different* interconnect methods, with wire-bond I/O pads at the interposer
edge. This page walks through it to show what each step of the flow produces on
a known design. It is an early example, and a later release will replace it. It
is not a project to learn the flow on; the example designs of :doc:`/examples`
are. It tests the tools and is not a working circuit, so do
not copy its nets: the two divider outputs of ``U1`` are joined on one net, and
the ground and VCC pads of ``U2`` are not connected.

It ships in the |tools-repo| repository under ``examples/two_die_interposer/``.
The runtime image does not carry it. Copy it once from your ADK-Tools checkout
into the folder ``run.sh`` mounts at ``/work``, as :doc:`/quickstart` does:

.. code-block:: bash

    mkdir -p ~/adk-work
    cp -r "$ADK_TOOLS_ROOT/examples/two_die_interposer" ~/adk-work/example

It is also the template ``adk-new-project`` scaffolds, so its directory layout
is the recommended one for your own designs.

.. tip::
    The copy, ``/work/example`` inside the container, is yours and disposable:
    delete ``~/adk-work/example`` on the host and copy it again from the
    checkout when you want it back. The container starts in ``/work``, so the
    ``example/`` paths on this page name that copy.

What the reference design assembles
-----------------------------------

.. list-table::
    :header-rows: 1
    :widths: 18 18 64

    * - Component
      - Technology
      - Description
    * - ``interposer``
      - ``intm4tm2``
      - |refdesign-interposer-width| x |refdesign-interposer-height| um,
        |refdesign-interposer-thickness| um thick. Four routed metals, Cu-pillar
        landing pads under each die, 35 wire-bond I/O pads of 100 x 100 um on
        ``TopMetal2`` around the edge.
    * - ``U1``
      - ``sg13g2``
      - |refdesign-die-width| x |refdesign-die-height| um,
        |refdesign-die-thickness| um thick, ``orientation: flip_chip``,
        attached with |refdesign-u1-connection|
        (|refdesign-u1-stack-diameter| um body, |refdesign-u1-pitch| um
        pitch, |refdesign-u1-spacing| um spacing).
    * - ``U2``
      - ``sg13g2``
      - The same die layout, attached with |refdesign-u2-connection|
        (|refdesign-u2-stack-diameter| um body, |refdesign-u2-pitch| um
        pitch, |refdesign-u2-spacing| um spacing). A demo, non-IHP method.

Both dies are instances of the same ``Metal_Test`` layout, an SG13G2 test die
whose 58 external I/O pads sit on ``TopMetal2`` (134/0) with their names on the
text layer 134/25. Its GDS origin sits |refdesign-die-origin-offset-y| um
off its outline centre in y, and a die's ``position`` is that of its GDS origin.
``chiplet2dbx`` takes the outline from the die's box in its contract, so the
``U1`` and ``U2`` outlines in the ``.3dbx`` include the offset
(:doc:`/formats/08_3dblox_interop`).

The two connection stacks are what make the reference design interesting,
because they are what forces every per-method mechanism in the flow to actually
do something. The die z values follow from them directly. The interposer's
attachment surface is at |interposer-attachment-z| um
(:ref:`chiplet_mounting_plane`); |refdesign-u1-connection| is
|refdesign-u1-stack-layers|, so ``U1`` sits at |refdesign-u1-z| um;
|refdesign-u2-connection| is |refdesign-u2-stack-layers|, so ``U2`` sits at
|refdesign-u2-z| um (:ref:`chiplet_z_worked_case` walks the same sums). That
arithmetic is not decoration: the 3Dblox exporter checks each die's z against
the plane plus its stack to within |chiplet2dbx-z-tol| um and refuses an
assembly that does not satisfy it.

Directory tree
--------------

.. code-block:: text

    two_die_interposer/
      README.md
      carrier_drc_baseline.json              the build's interposer-deck baseline
      chiplets/                              gds2kicad prior-step inputs
        README.md
        Metal_Test.gds                       the full die layout, shared by U1 and U2
        Metal_Test_stripped.gds              curated: only the 58 I/O pads, with names
        metal_test_chiplet.pins.json         58-pad pin list with reviewed side/type
        metal_test_chiplet.g2kproj           saved gds-to-kicad GUI session
        metal_test_contract/
          die-contract.json                  the die contract
      kicad/                                 the human-authored source
        two_die_interposer.kicad_pro
        two_die_interposer.kicad_sch
        two_die_interposer.kicad_pcb
        two_die_interposer.kicad_sym         project symbols, produced by gds2kicad
        two_die_interposer.pretty/
          metal_test_chiplet.kicad_mod       die footprint, produced by gds2kicad
          interposer_bondpad.kicad_mod       wire-bond I/O pad footprint, parametric
        sym-lib-table
        fp-lib-table
      outputs/                               everything the export writes
        two_die_interposer.chiplet           open this in Chiplet Studio
        two_die_interposer.chiplet.exportcontent.sha256
                                             digest for the previous-export guard
        MANIFEST.md                          index of the products
        layout/
          two_die_interposer_interposer.gds
          two_die_interposer_interposer.boundaries.json
          two_die_interposer_interposer.pillars.json
          two_die_interposer_complete.boundaries.json
          two_die_interposer_complete.pillars.json
          two_die_interposer_complete.ixn_methods.json
        reports/
          two_die_interposer_assembly_drc.lyrdb
          two_die_interposer_cupillar_drc.json
          two_die_interposer_via_check.json

Four more paths appear once you regenerate, and are deliberately not tracked:
``outputs/two_die_interposer.hyp``, ``outputs/layout/two_die_interposer_complete.gds``,
``outputs/reports/assembly_drc/`` (the DRC scratch directory) and
``outputs/logs/``. Everything else is committed on purpose, so a fresh copy
opens in Chiplet Studio and carries its DRC results without a rebuild.

.. note::
    To open ``two_die_interposer_complete.gds`` in KLayout, or run the assembly
    DRC yourself, regenerate the outputs first. The ``*_complete.*.json``
    sidecars *are* shipped, so the boundary and pillar manifests can be read
    straight from a fresh copy.

What each file is
-----------------

``chiplets/``
~~~~~~~~~~~~~

``Metal_Test.gds`` is the canonical die layout. Both the footprint and the
``.chiplet`` reference it board-relative as ``../chiplets/Metal_Test.gds``, so
the export and Chiplet Studio read the die geometry from the example itself and
not from any external tool tree.

``Metal_Test_stripped.gds`` is the frozen result of the pad review described in
:doc:`/flow/02_die_to_kicad`: 58 external I/O pads out of about 474 shapes on
``TopMetal2``. Shipping the curated version makes the footprint a reproducible
conversion rather than the one hand-made artefact in the project.

``metal_test_chiplet.pins.json`` carries each pad's name and geometry *plus* the
reviewed symbol-layout fields ``side`` and ``type``, which cannot be re-extracted
from a footprint. That is why the file exists rather than being derived.

``metal_test_chiplet.g2kproj`` is a saved gds-to-kicad session bundling the
inputs, the layer selections and the embedded pin list. Its two GDS paths are
relative to the session file, so a copy opens wherever it sits, but its layer
properties path is the image's, so it is meant for use inside the container.

``kicad/``
~~~~~~~~~~

The board and its project libraries. The symbol library and the ``.pretty``
footprint library are *outputs* of the prior steps below, committed so the board
opens without running them, and registered with the project through
``sym-lib-table`` and ``fp-lib-table``.

``outputs/``
~~~~~~~~~~~~

``two_die_interposer.chiplet`` is the assembly description and the entry point
for Chiplet Studio. It declares both technologies, all five connection stacks,
the interposer with its 35 I/O pads, and the two dies with their placement,
orientation, thickness and connection method.

Under ``layout/``, the interposer GDS is the one the ``.chiplet`` references.
Each GDS has its own boundary manifest and pillar manifest as siblings, which is
how the assembly DRC and the viewer macro find them without being told.
``two_die_interposer_complete.ixn_methods.json`` maps each interconnect method to
the dies that use it, so the DRC checks ``U1``'s pads at 75/40 and ``U2``'s at
50/15 instead of applying one number to the whole assembly.

Under ``reports/``, the ``.lyrdb`` is the assembly DRC result database, openable
in the KLayout Marker Browser, and the ``_cupillar_drc.json`` is the Cu-pillar
DRC summary the producer wrote while generating the pillars.

Walking the flow
----------------

Step 0: open what is already there
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Open the copy in Chiplet Studio and in KiCad as step 3 of :doc:`/quickstart`
does, from the host through ``run.sh`` or from a shell inside the container,
where both tools are on the path. Expect Chiplet Studio to show the interposer
slab with two dies standing off it on their pillars, and the wire-bond pads
with their fan-out metal wires around the edge; switch a die to a detailed render
mode to see its actual artwork as geometry. See
:doc:`/flow/07_view_and_inspect`.

Step 1: the gds2kicad prior steps
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

These run once per die, before any board work, and produce the KiCad library the
board is built on. They are reproducible from the shipped inputs, and the image
build gates them against the committed library. Run them from the die's input
folder; they write into it, so compare what they produce with the library under
``example/kicad/`` rather than writing over it. They run under the image's venv
Python, which carries the ``klayout`` module the system ``python3`` lacks:

.. code-block:: bash

    cd example/chiplets

The die footprint, read straight out of the curated GDS:

.. code-block:: bash

    /opt/adk-tools/venv/bin/python3 "$GDS_TO_KICAD_ROOT/gds_to_kicad.py" Metal_Test_stripped.gds \
        --layer TopMetal2.drawing --text-layer-number 134/25 \
        --lyp-file "$GDS_TO_KICAD_ROOT/pdks/sg13g2.lyp" --flip-chip \
        -o metal_test_chiplet.kicad_mod

The die symbol, from the reviewed pin list, with no GDS involved:

.. code-block:: bash

    /opt/adk-tools/venv/bin/python3 "$GDS_TO_KICAD_ROOT/gds_to_kicad_symbol.py" \
        --from-pin-list metal_test_chiplet.pins.json \
        -o Metal_Test.kicad_sym

The wire-bond I/O pad, generated parametrically rather than converted:

.. code-block:: bash

    /opt/adk-tools/venv/bin/python3 "$GDS_TO_KICAD_ROOT/io_pads/generate_io_pad.py" \
        --io-class wire_bond --size 100x100 --out-dir .

The same three steps are available from the ``gds-to-kicad`` GUI, and
``metal_test_chiplet.g2kproj`` reopens the session at exactly the state that
produces the footprint and the symbol. See :doc:`/flow/02_die_to_kicad`.

.. note::
    ``--flip-chip`` on the footprint conversion is not cosmetic. The die is
    mounted face down, so its pads are mirrored in the board frame. This is the
    same mirror the assembly generator applies to the die artwork, and the same
    one the pad-to-pillar check models. Getting it wrong produces an assembly
    where every pad is on the wrong side and every individual check still passes.

Step 2: author the board
~~~~~~~~~~~~~~~~~~~~~~~~

The board is drawn in the KiCad fork, with the physical stackup naming the
copper layers after the process metals and a closed ``Edge.Cuts`` outline. That
is covered by :doc:`/flow/03_interposer_design`; the reference design's
``.kicad_pcb`` is the finished result.

Step 3: export and generate the GDS
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Normally this is the Chiplet Export plugin inside pcbnew, with its output
directory pointed at the sibling ``outputs/``. The reference design's headless
equivalent, the same export the image build runs, is:

.. code-block:: bash

    /opt/adk-tools/venv/bin/python3 \
        /opt/adk-tools/chiplet_kicad_plugin/plugins/chiplet_export/tests/regenerate_wirebond_demo.py \
        --board      example/kicad/two_die_interposer.kicad_pcb \
        --output-dir example/outputs

One command drives the whole chain: the HyperLynx writer produces the ``.hyp``,
the chiplet writer produces the intermediate ``.chiplet``, ``hyp_to_gds``
produces both GDS files with their sidecars and finalises the ``.chiplet``, and
the ADK assembly DRC runs on the complete GDS. The DRC is required by default:
when the files are written but the DRC does not pass, the script exits 3, which
is what turns it into a build gate. ``--allow-drc-fail`` turns that 3 into 0.
``--require-drc``, which older callers still pass, is accepted and changes
nothing.

The script prints the resolved artefact paths as it goes, and echoes the worker
command lines it runs, so it doubles as a way to see the exact ``hyp_to_gds``
invocation for a given board.

Step 4: the assembly DRC on its own
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The export runs the DRC for you. To run it again by hand against the
regenerated complete GDS, with the same adapters and per-method scoping the
pipeline derives from the ``.chiplet``:

.. code-block:: bash

    adk-drc \
        --path      example/outputs/layout/two_die_interposer_complete.gds \
        --interposer-adapter   intm4tm2 \
        --interconnect-adapter vendorx_microbump \
        --interconnect-methods example/outputs/layout/two_die_interposer_complete.ixn_methods.json \
        --report    example/outputs/reports/two_die_interposer_assembly_drc.lyrdb \
        --run_dir   example/outputs/reports/assembly_drc

The boundary manifest is not on the command line because the runner
auto-discovers ``two_die_interposer_complete.boundaries.json`` next to the GDS.
The runner logs a pass or fail banner and the report path; a violation leaves
items in the ``.lyrdb`` under the rule that flagged them.

Step 5: checks the reference design does not run for you
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Of the four geometric checks in :doc:`/flow/06_verification_stages`, only the
KLayout assembly DRC, step 4 here and stage 6 of the :ref:`flow overview
<flow_stages>`, is part of the reference design's pipeline. The other three are
not. Two of them you can run yourself against the shipped artefacts, and they
are given below. The third, the KiCad
design-time check, cannot be run here at all: the reference design's ``kicad/``
tree ships no generated ``.kicad_dru``, so there is nothing for pcbnew to
enforce. Generate one as :doc:`/adk/06_kicad_dru` describes for a board of your
own.

Pad-to-pillar alignment, which needs the ``.chiplet``, the pillar manifest and a
pad source per die:

.. code-block:: bash

    /opt/adk-tools/venv/bin/python3 $ADK_ROOT/checks/pads_vs_pillars.py \
        --chiplet example/outputs/two_die_interposer.chiplet \
        --pillars example/outputs/layout/two_die_interposer_complete.pillars.json \
        --pins U1=example/chiplets/metal_test_chiplet.pins.json \
        --pins U2=example/chiplets/metal_test_chiplet.pins.json \
        --json pads_vs_pillars.json

The 3Dblox export, whose own consistency checks run without OpenROAD installed:

.. code-block:: bash

    /opt/adk-tools/venv/bin/python3 $ADK_ROOT/openroad/chiplet2dbx.py \
        --chiplet example/outputs/two_die_interposer.chiplet \
        --out-dir build/3dblox \
        --pins U1=example/chiplets/metal_test_chiplet.pins.json \
        --pins U2=example/chiplets/metal_test_chiplet.pins.json \
        --contract U1=example/chiplets/metal_test_contract \
        --contract U2=example/chiplets/metal_test_contract

Running ``check_3dblox`` on the result additionally needs an OpenROAD image
carrying the 3Dblox commands. See :doc:`/flow/06_verification_stages`.

Step 6: the one-command self test
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``adk-smoke`` on this board is step 2 of :doc:`/quickstart`. It is the fastest
way to tell whether a container is wired correctly, and :ref:`the self test's
reference <adk_smoke>` says what it checks and how it fails.

What the committed reports say
------------------------------

Three result files are tracked, so you can read the reference design's
verification outcome without running anything.

``reports/two_die_interposer_cupillar_drc.json`` records the producer-side
Cu-pillar checks: version 2 of the report format, the per-die method assignment
(``U1`` to ``cupillar_opt1``, ``U2`` to ``vendorx_microbump``), the parameter set
each method was checked with, and a summary of zero errors, zero warnings and
ten informational results across ten checks over two devices, with ``passed``
true.

``reports/two_die_interposer_assembly_drc.lyrdb`` records the assembly DRC. It
carries fourteen rule categories and no violation items:

.. code-block:: text

    ASM.a  ASM.b  ASM.e  ASM.f  ASM.g
    IXN.b.cupillar_opt1        IXN.e.cupillar_opt1
    IXN.b.vendorx_microbump    IXN.e.vendorx_microbump
    IXN.x.cupillar_opt1.vendorx_microbump
    IXN.b.unclaimed            IXN.e.unclaimed
    IXN.x.cupillar_opt1.unclaimed
    IXN.x.vendorx_microbump.unclaimed

That list is the interesting part. The per-method categories show the two dies
being checked at their own numbers; ``IXN.x`` is the conservative cross-method
spacing between the two bump fields, at the larger of the two spacings; and the
``unclaimed`` categories cover any attachment pad that falls under no die's
boundary, checked with the assembly-level adapter's numbers, among themselves and
against each method's pads. ``ASM.g`` reads ``Min. die edge to wire-bond pad
distance is 200.0 um``, not ``not applicable``: the interposer adapter declares
wire-bond pads, so the rule ran on them and found none closer than 200 um to a die.

``reports/two_die_interposer_via_check.json`` records what the via check of the
export covered (:doc:`/flow/05_hyp_to_gds`). Its list ``not_judged`` is empty:
there is nothing that the check could not judge.

Reproducibility
---------------

The reference design's outputs are not decorative. The image build regenerates
them headless from the board and then compares the fresh regeneration against
the committed tree, failing the build on any semantic difference: a committed
deliverable a fresh run no longer produces, a new sidecar a fresh run emits
that is not committed, or a change in the ``.chiplet``, the manifests, the
reports or the GDS geometry.

The comparison is not a naive byte diff. GDS files are hashed with the
``BGNLIB`` and ``BGNSTR`` timestamps zeroed, so a real geometry, layer or cell
change is caught while KLayout's per-run header timestamp is not. Boundary
manifests are compared with ``assembly_gds_sha256`` dropped, for the same
reason. Per-run artefacts, the logs, the DRC scratch directory, the ``.lyrdb``,
the complete GDS and the ``.hyp``, are ignored.

The gate exists because the checkout ships the tracked deliverables, not the
build's regeneration, so a tracked set that had drifted from what the current
board and toolchain produce could ship on a green build. A stale ``.chiplet`` and
a missing pillar manifest reached a release candidate that way.

What the reference design demonstrates
--------------------------------------

- A die layout becoming a KiCad symbol and footprint, reproducibly, from
  shipped inputs.
- An interposer authored in KiCad on process-named copper layers, exported to a
  ``.chiplet`` assembly and a HyperLynx netlist.
- Routing becoming fabrication geometry: paths on real process layers, vias from
  the base PDK's ``via_stack`` PCells, the board outline on ``prBoundary``.
- Cu-pillar generation from per-die pin lists, with **two different interconnect
  methods in one assembly**, each checked against its own rules.
- Flip-chip placement of both dies, mirrored per layer in the assembly GDS.
- Wire-bond I/O pads placed on the interposer and recorded in the ``.chiplet``.
- The manifest sidecars, and both consumers of them: the assembly DRC and the
  boundary viewer.
- A per-method assembly DRC run that passes, including cross-method spacing.
- 3D inspection of the finished assembly, with drill-down into the real layouts.

What it does not demonstrate
----------------------------

- **A working circuit.** The nets connect the two dies to test the tools, not to
  make them work.
- **Two different dies.** ``U1`` and ``U2`` are two instances of the same
  layout. Nothing in the flow requires that, but the reference design does not
  exercise a genuinely heterogeneous die set.
- **A stacked or multi-tier assembly.** Everything sits on one tier. The
  assembly rules assume that, and ``ASM.a`` would flag legally stacked dies as
  overlapping.
- **Automated 2.5D place and route.** That work is a proof of concept and is not
  part of this example. See :doc:`/roadmap`.
- **The interposer's or the dies' own fabrication rules.** The example runs the
  assembly checks only. The interposer PDK and the die PDK own their decks, and
  running them is a separate step.
- **Thermal, power-integrity or timing analysis.** Those ADK domains are
  reserved names with no implementation.
- **A fabricated assembly.** The interposer process has been fabricated several
  times at IHP, which is a statement about process maturity. This example is a
  design flow demonstration, and no complete assembly built from it has been
  manufactured.
- **A vendor-qualified fine-pitch method.** ``vendorx_microbump`` is a
  deliberately synthetic, non-IHP method, present so that the per-method
  machinery has two methods to distinguish. Its numbers are demonstration
  values.

Starting your own design
------------------------

.. code-block:: bash

    adk-new-project my_design

This scaffolds ``/work/heterogenic-designs/my_design`` with the same
``kicad/`` plus ``chiplets/`` plus ``outputs/`` split, and a ``.gitignore``
already keeping the heavy and scratch files out of version control while
tracking the light deliverables. Author the board under ``kicad/``, run the
Chiplet Export plugin with its output directory set to the sibling
``outputs/``, and open the result with ``chiplet-studio``.
