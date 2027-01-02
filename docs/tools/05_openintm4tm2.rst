Interposer PDK (OpenIntM4TM2)
=============================

.. include:: /common.inc
.. include:: /_counts.inc
.. include:: /tools/_interposer_stack.inc

OpenIntM4TM2 is the KLayout PDK for the IHP 130 nm **IntM4TM2** aluminium
back-end interposer. It is the substrate the reference flow assembles onto, and
from the ADK's point of view it is simply one more PDK reached through an
adapter: the ADK never reads a layer number from it.

Repository: |interposer-repo|. Apache-2.0, except three folders under
``libs.tech/klayout/python``: ``pycell4klayout-api`` and the callbacks in
``intm4tm2_pycell_lib/callbacks`` are GPL-3.0, ``pypreprocessor`` is MIT.

.. warning::
   OpenIntM4TM2 is a |current-status|, and its own README states that DRC and
   LVS are still work in progress. The process has been fabricated several times
   at IHP, which is a statement about the maturity of the *process*, not about
   any complete assembly built on it, and not a claim that these rule decks are
   signed off.

The process
-----------

IntM4TM2 is a **passive** interposer technology derived from the IHP SG13G2
130 nm BiCMOS process. Every front-end device layer is removed. What remains is
the aluminium back-end redistribution stack, Metal4 through TopMetal2, plus the
passive devices and the assembly-facing features built on top of it: MIM
capacitors, thin-film resistors, passivation and pad openings, the edge seal, and
localized backside etch (LBE).

.. figure:: /_figures/ihp_interposer_stack.png
    :align: center
    :alt: Cross-section of the IHP 130 nm IntM4TM2 aluminium BEOL interposer, showing the four aluminium metals on a silicon carrier with embedded thin-film resistor and MIM capacitor and a top passivation.
    :width: 70%

    Cross-section of the IntM4TM2 interposer: four aluminium metals (Metal4,
    Metal5, TopMetal1, TopMetal2) on a silicon carrier, with the
    thin-film resistor between Metal4 and Metal5, the MIM capacitor between Metal5
    and TopMetal1, and the top passivation. The thicknesses of the metals, the
    oxides and the nitride and the dielectric constants are the typical-corner
    values of the PDK's extraction stackup, which has no MIM capacitor and no
    thin-film resistor. Cu-pillar bumps are interconnect elements attached into the pad
    openings, not part of the fabrication stack.

Three consequences follow, and they explain most of the PDK.

* **Metal4 is the lowest routing metal.** There is no Metal1 to Metal3 and no
  transistor underneath. The M4 to TM2 block keeps the SG13G2 layer thicknesses
  and inter-metal spacings unchanged, because they are identical in the base
  process, and is shifted down by 3.42 um so Metal4 starts about 0.64 um above
  the carrier surface.
* **The routing budget is four metals.** Two thin (Metal4, Metal5) and two thick
  (TopMetal1, TopMetal2). Anything the assembly needs to route, it routes there.
* **The fab side owns the pad openings, not the bumps.** The interposer
  fabricates the under-bump openings. What is attached into them is a separate
  vendor axis, which is why the bumping method lives in a different repository.
  See :doc:`/tools/06_interconnect_pdk`.

The metal stack
~~~~~~~~~~~~~~~

The vertical stack, from the PDK's ``libs.tech/intm4tm2_stack.json``, which its
electromagnetic and extraction stackups are checked against, with z = 0 at the
carrier top surface. Each via spans from the top of the metal below it to the
bottom of the metal above:

.. csv-table::
    :file: tables/interposer_stack.csv
    :header: "Layer", "GDS layer", "z min (um)", "z max (um)", "Thickness (um)"
    :widths: 24 14 20 20 22

Above TopMetal2 sit |interposer-passivation-oxide| um of oxide and
|interposer-passivation-nitride| um of SiN passivation, so the total build-up
from the carrier surface to the top of the passivation is
|interposer-passivation-top| um. The gap between two metals is the thickness
of the via that joins them in the table.

The interposer body is the substrate plus the attach plane,
``beol.attachment_surface_z_um`` in ``libs.tech/intm4tm2_stack.json``, the top
of TopMetal2. The passivation lies above it and is not part of it. Consumers
derive the body, and no file stores it. The EM stackups, the KiCad template and
the Chiplet Studio stackup, ``libs.tech/chiplet_studio/intm4tm2.stackup.yaml``,
follow the key, and ``libs.tech/klayout/intm4tm2_tests/test_body_thickness.py``
names every copy that disagrees with it. The Studio stackup leaves out
BackMetal1, which the key does not carry, and draws no passivation: Studio
extrudes a layer's polygons, and Passiv holds the openings, not the film.

Assembly flows read the attach plane from the stack file and keep no copy of
it. A die's z is that plane plus its connection stack height, written as
:ref:`chiplet_z_mounting` states. The base oxide under Metal4 is the
``dummyOx`` of the public SG13G2 ITF
(``ihp-sg13g2/libs.tech/parasitics/itf/sg13g2_typ.itf``), the dielectric under
Metal1 there, reused for the carrier; no IntM4TM2-specific value for it is
published.

Connectivity for net tracing is declared in the technology file as three
stacks: ``Metal4-Via4-Metal5``, ``Metal5-TopVia1-TopMetal1`` and
``TopMetal1-TopVia2-TopMetal2``.

The KLayout technology
----------------------

Install it in KLayout with ``Tools > Manage Technologies > Import Technology``,
pointing at ``libs.tech/klayout/tech/intm4tm2.lyt``. The layer properties and the
stream layer mapping are picked up from the technology file automatically.

.. list-table::
    :header-rows: 1
    :widths: 30 70

    * - File
      - Purpose
    * - ``intm4tm2.lyt``
      - The technology itself. Name ``intm4tm2``, dbu 0.001, the three
        connectivity stacks above, GDS and LEF/DEF reader options.
    * - ``intm4tm2.lyp``
      - Layer properties: colours, fill patterns, and the GDS layer/datatype
        assignment for every entry.
    * - ``intm4tm2_layers.txt``
      - The canonical layer list, one ``name purpose layer datatype`` row per
        entry. It is the parity golden.
    * - ``intm4tm2.map``
      - EDI stream layer mapping for the backend metals, vias and pad layers.
        ``COMP`` and ``DIEAREA`` stream on ``prBoundary`` (235/0, 235/4).

How many layers
~~~~~~~~~~~~~~~

Three different counts are all defensible, so say which one you mean. The
``.lyp`` is an
XML document with |interposer-lyp-entries| ``<name>`` elements in total, but
they are not all layers: 54 are custom dither patterns and 12 are custom line
styles. The layer entries proper are the |interposer-layer-entries|
``<properties>`` elements, each carrying exactly one ``<name>`` and one
``<source>``, and those match the rows of ``intm4tm2_layers.txt`` one for one.

Those entries cover **|interposer-layer-names| distinct layer names**: ``Metal4``, ``Via4``,
``Metal5``, ``TopVia1``, ``TopMetal1``, ``TopVia2``, ``TopMetal2``, ``MIM``,
``Vmim``, ``Passiv``, ``dfpad``, ``Recog``, ``EdgeSeal``, ``LBE``,
``ThinFilmRes``, ``IND``, ``NoMetFiller``, ``NoRCX``, ``BackMetal1``,
``BackPassiv``, ``IC``, ``TEXT``, ``prBoundary``, ``instance`` and
``Exchange0`` through ``Exchange4``. The remainder is the purpose
axis, 35 distinct purposes in all. Most entries carry one of the routine ones,
``drawing``, ``label``, ``pin``, ``net``, ``boundary``, ``filler``, ``nofill``,
``slit``, ``text``, ``mask``, ``OPC``, ``noqrc``, ``res``, ``iprobe`` or
``diffprb``. The rest are recognition and extraction purposes carried over from
SG13G2, among them ``esd``, ``diode``, ``mom``, ``otp``, ``tsv``, ``pcm`` and
the ten ``NoRCX`` inter-layer purposes from ``m4m5`` to ``tm2sub``. Two are new
to assembly: ``pillar`` (datatype 35) and ``sbump`` (datatype 36).

.. note::
   The ``pillar`` and ``sbump`` purposes are the ones that matter to assembly.
   A Cu-pillar attachment point is the intersection of ``Passiv:pillar`` (9/35)
   and ``dfpad:pillar`` (41/35); the solder-bump equivalent uses datatype 36.
   That intersection is exactly what the ADK's ``intm4tm2`` interposer adapter
   exposes as the abstract ``chiplet_attachment_input``, and it is the whole
   content of the adapter file. See :doc:`/adk/02_adapter_contract`.

.. tip::
   ``libs.tech/klayout/intm4tm2_tests/test_layer_parity.py`` asserts that the
   ``.lyp`` and ``intm4tm2_layers.txt`` agree exactly. If you add a layer, add
   it to both, or the test tells you which one you forgot.

DRC
---

The runset is ``libs.tech/klayout/tech/drc/intm4tm2.drc``, driven by a Python
CLI wrapper rather than invoked directly:

.. code-block:: bash

    python3 libs.tech/klayout/tech/drc/run_drc.py --path <layout.gds> --topcell <cell>

In the tools image this PDK is ``$INTERPOSER_PDK_ROOT``; run its scripts with
``/opt/adk-tools/venv/bin/python3``, which carries the modules they import
(KLayout, PyYAML); the image's own ``python3`` does not
(:doc:`/install/01_container`).

The runset always loads ``layers_def.drc`` first, then concatenates the selected
rule decks and evaluates the whole thing as a single Ruby string. That single
``eval`` is deliberate: Ruby's ``load`` runs in main scope and separate ``eval``
calls do not share locals, so concatenating is what lets every deck see the same
layer definitions, the same ``drc_rules`` hash and the same logger.

The decks
~~~~~~~~~

Twenty-two decks are selectable. Twenty-one of them run when you pass no
``--deck``; ``density`` is skipped by default.

.. list-table::
    :header-rows: 1
    :widths: 22 12 66

    * - Deck
      - Rule table
      - Checks
    * - ``offgrid``
      - 3.1
      - Vertices on the manufacturing grid, circles exempt
    * - ``angle``
      - 3.2
      - Allowed edge angles (vias 90, metals 45 and 90) and acute corners
    * - ``metaln``
      - 5.17
      - Metal4 and Metal5 width, space, wide-line space, 45 degree bends
    * - ``metalnfiller``
      - 5.18
      - Metal4 and Metal5 filler width and space to drawn metal
    * - ``via4``
      - 5.20
      - Via4 size, spacing, array spacing, metal enclosure and endcap
    * - ``topvia1``
      - 5.21
      - TopVia1 size, spacing, enclosures
    * - ``topmetal1``
      - 5.22
      - TopMetal1 width and space
    * - ``topmetal1filler``
      - 5.23
      - TopMetal1 filler width and space
    * - ``topvia2``
      - 5.24
      - TopVia2 size, spacing, enclosures
    * - ``topmetal2``
      - 5.25
      - TopMetal2 width, space, recommended wide-line space
    * - ``topmetal2filler``
      - 5.26
      - TopMetal2 filler width and space
    * - ``passiv``
      - 5.27
      - Passivation opening width, space, enclosure
    * - ``pad``
      - 6.9
      - Pad recognition consistency, metal exit length, pad to seal ring
    * - ``copperpillar``
      - 6.9.2
      - Cu-pillar opening size, space, TopMetal2 enclosure, shape
    * - ``solderbump``
      - 6.9.1
      - Solder-bump opening size, space, enclosure, shape
    * - ``ubm_floor``
      - 6.9
      - Passivation-opening width and space floor on the Cu-pillar and
        solder-bump opening datatypes
    * - ``sealring``
      - 6.10
      - Nothing outside the seal ring boundary, Passiv ring around the ring,
        corners, one ring per chip; ring metal width, via ring widths, Passiv
        ring width and its space to the ring metals; via ring enclosure,
        design metal to the ring, ring to the boundary
    * - ``mim``
      - 6.11
      - MIM width, space, enclosures, per-device min and max area, via
        coverage, total area
    * - ``tfr``
      - none
      - Thin film resistor width and length window, space, Via4 enclosure by
        the film and by Metal5, and space to Metal4, drawn or fill
    * - ``metalslits``
      - 7.3
      - Slit size and coverage on wide metal plates
    * - ``lbe``
      - 9.1
      - Local back etch size, spacing, keep-outs
    * - ``density``
      - (opt-in)
      - Global and local metal, slit and LBE density, and the global
        thin film resistor density

.. code-block:: bash

    python3 tech/drc/run_drc.py --path <layout.gds>                        # all default decks
    python3 tech/drc/run_drc.py --path <layout.gds> --deck pad             # one deck
    python3 tech/drc/run_drc.py --path <layout.gds> --deck lbe --deck pad  # two decks, merged
    python3 tech/drc/run_drc.py --path <layout.gds> --mp 5                 # 5 decks in parallel
    python3 tech/drc/run_drc.py --path <layout.gds> --density --density_sanity

Other options are ``--topcell`` (auto-detected when omitted), ``--run_dir``
(default: a timestamped subdirectory), ``--threads`` (per invocation, default 4)
and ``--run_mode`` (``tiling``, ``deep`` or ``flat``, default ``tiling``). The
deck runs flat whatever ``--run_mode`` says.
``--mp`` defaults to 1, which is a single KLayout invocation evaluating every
default deck. Raising it changes the execution strategy as well as the worker
count: the decks are expanded and run one invocation each, which costs a layout
load per deck and buys wall-clock time on a many-core machine.

The seal ring checks
~~~~~~~~~~~~~~~~~~~~

Without a seal ring boundary (39/4), ``Seal.l`` is skipped. Without
``EdgeSeal``, the rules that measure a distance to it (``Seal.n``, ``Seal.b``,
``Seal.d``, ``Pas.c``, ``Pad.d``, ``Pad.dR``, ``Padc.d``, ``Padb.d`` and
``LBE.d``) pass because there is nothing to measure to. A layout with no ring
therefore passes these decks silently; ``--require_sealring`` below is what
makes a missing ring an error. When a closed ``EdgeSeal`` ring is present, the
deck measures the ring itself: the width of each ring metal from ``Metal4`` to
``TopMetal2`` (``Seal.a_<metal>``), each via ring at exactly its width
(``Seal.c1.Via4``, ``Seal.c2``, ``Seal.c3``), the ``Passiv`` ring width
(``Seal.e``) and its space to each ring metal (``Seal.f.<metal>``).

Three SG13G2 rules stated against ``Activ`` are restated for this stack, which
has none:

.. list-table::
    :header-rows: 1
    :widths: 18 82

    * - Rule
      - Fails when
    * - ``Seal.b_<metal>``
      - Design ``Metal4``, ``Metal5``, ``TopMetal1`` or ``TopMetal2`` (the
        metal outside ``EdgeSeal``) is closer to the ring's metal on the same
        layer than that layer's own minimum space, or touches or overlaps it.
        Filler is held off the ring by ``MFil.c``, ``TM1Fil.c`` and
        ``TM2Fil.c``.
    * - ``Seal.d.<via>``
      - ``EdgeSeal`` encloses a ``Via4``, ``TopVia1`` or ``TopVia2`` ring by
        less than 1.30 um (``Seal_d``) on either side, corners included, or a via on
        ``EdgeSeal`` reaches out of it.
    * - ``Seal.l1``
      - The seal ring boundary (39/4) encloses ``EdgeSeal`` by less than
        ``Seal_l1`` (30 um), or ``EdgeSeal`` reaches out of it. This is the
        distance of SG13G2 Fig. 6.12, not an SG13G2 rule id.

The ``pad`` deck checks ``Pad.d``: a pad opening (``Passiv`` and ``dfpad``) at
least 7.50 um from ``EdgeSeal``; an opening that overlaps or touches
``EdgeSeal`` fails too. ``Seal.b`` and ``Seal.d`` also run on an ``EdgeSeal``
that is cut open, so a cut under an intact stack shows as ``Seal.b`` and
``Seal.d`` markers even without ``--require_sealring``. The wide-metal space
rules (``M4/M5.e``, ``M4/M5.f`` and ``TM2.bR``, in the ``metaln`` and
``topmetal2`` decks) measure design metal against the ring's metal on the same
layer as they measure two design shapes, with the wide side taken from either
shape, so a wide plane at the plain minimum space from the ring fails. They
also catch two wide lines, or a notch between two wide arms of one shape,
closer than the rule.

The decks take the interposer GDS alone, never a complete GDS with the dies
placed: a die's own metals and seal ring sit on the same layer numbers and read
as interposer layers, so ``Seal.b``, ``Seal.m`` or ``Pad.fR`` markers there are
not interposer findings.

``--require_sealring`` turns on the presence rules, which need the
``sealring`` deck in the same run:

.. code-block:: bash

    python3 tech/drc/run_drc.py --path <layout.gds> \
        --deck sealring --require_sealring

``tech/drc/run_drc.py`` here and above is relative to ``libs.tech/klayout``; in the
tools image that is ``$INTERPOSER_PDK_ROOT/libs.tech/klayout``.

``SEAL.REQ.1`` and ``SEAL.REQ.2`` report a missing ``EdgeSeal`` or seal ring
boundary (39/4). ``SEAL.REQ.3_<layer>`` reports a ring layer that is not a
closed loop inside ``EdgeSeal``. ``SEAL.REQ.4`` reports a fabricated shape
outside the ring, except the ``Passiv`` loop around it and the ``Metal4``
filler version marks in the corners a stepped ``Passiv`` ring cuts off. A slit
is accepted: ``EdgeSeal`` closed, every metal and via ring cut once by at most
2.81 um, and each via ring under both of its metals so the cuts line up. The
deck writes every seal ring category to the report even when it is clean, so a
clean slit ring does not read as a deck that never ran.

.. note::
   ``density`` is opt-in because it carries global *minimum* density rules.
   Those are meaningless on a partial layout or a unit test fixture and would
   report a violation on every one of them. Its ``DEN.BND.*`` boundary sanity
   rules are separately gated behind ``--density_sanity``.

.. important::
   Do not read these rule values as a statement of what IHP will accept for a
   tapeout. They are derived from the SG13G2 layout rules revision the JSON
   records, adapted to a stack that has no front end, and some adaptations are
   documented in the decks themselves. The ``pad`` deck, for instance, notes
   that the SG13G2 source checks pad-to-seal-ring separation against the
   ``Activ`` component of the seal ring; the interposer has no ``Activ``, so the
   metal seal ring is substituted.

Rule values
~~~~~~~~~~~

Every numeric rule value is read at run time from
``tech/drc/rule_decks/interposer_tech_default.json``, never hardcoded in a deck.
The file records the revision it is based on, and a deck that asks for a missing
key raises rather than silently defaulting:

.. code-block:: ruby

    def fetch_rule(rules, key)
      unless rules.is_a?(Hash) && rules.key?(key) && !rules[key].nil?
        raise "DRC rule '#{key}' missing in interposer_tech_default.json"
      end
      Float(rules[key])
    end

The JSON ships the Cu-pillar values for Table 6.1 **Option 1** (35 um opening).
Switching to Option 2 or Option 3 means editing three keys, and the file says so
in its own description:

.. list-table::
    :header-rows: 1
    :widths: 22 20 20 20 18

    * - Option
      - Opening (um)
      - ``Padc_a``
      - ``Padc_b``
      - ``Padc_e``
    * - 1
      - 35
      - 35
      - 40
      - 75
    * - 2
      - 40
      - 40
      - 40
      - 80
    * - 3
      - 45
      - 45
      - 50
      - 95

``Padc_c`` (7.5 um TopMetal2 enclosure) and ``Padc_d`` (30 um to the edge seal)
are the same for all three.

.. note::
   The source layout rules mark ``Padc.e`` (pitch) and ``Padc.f`` (shape) "not
   checked during DRC". This deck checks ``Padc.f`` anyway, as a safeguard for
   the assembly flow. It does not emit ``Padc.e``: at every bump option the
   pitch minus the pad size equals the ``Padc.b`` space, so the space check
   already covers it, and carrier pitch is checked per method by the assembly
   DRC's IXN axis when it is enabled (:ref:`adk_ixn_pitch_as_spacing`). The
   ``Padc_e`` key stays in the JSON because the Cu-pillar generator's own
   pre-DRC still checks pitch. Several Cu-pillar rules also carry a 10 nm tolerance, because a
   circle drawn exactly at the minimum measures a few nanometres short after
   256-point approximation and nanometre-grid snapping.

Testing
~~~~~~~

The rule decks have their own regressions, following the IHP ``testing/``
convention: one testcase GDS per rule table with a ``*_viol`` and a ``*_clean``
top cell, compared against golden expectations.

.. code-block:: bash

    python3 tech/drc/testing/run_regression.py                  # all tables
    python3 tech/drc/testing/run_regression.py --table copperpillar

The regression writes its results into ``testing/regression_run`` beside
itself, so run it in a writable checkout of the PDK. In the tools image the
PDK is read-only and the run stops at that directory.

.. tip::
   Each testcase GDS has a ``gen_<table>_testcase.py`` beside it. Regenerate
   rather than hand-editing the GDS, otherwise the next regeneration silently
   reverts your edit.

LVS
---

``tech/lvs/intm4tm2.lvs``, driven by ``tech/lvs/run_lvs.py``, extracts
metal-stack connectivity, names nets from text labels, and reports opens and
shorts. The deck runs flat whatever ``--run_mode`` says. MIM capacitors are extracted as ``cap_cmim`` devices: bottom plate on
Metal5, top plate on TopMetal1 through the ``Vmim`` via array, with parameters
``w``, ``l``, ``A``, ``P`` and parallel multiplicity ``m``. The inductors
``inductor2`` and ``inductor3`` and the thin film resistor ``tfr`` are extracted
from the shapes their PCells draw, and a damaged one is reported as
``Device ERROR``. The resistance and inductance of the wires are not covered.

``run_lvs.py`` exits 0 when the LVS passes, 1 when it found something wrong in
the layout or a difference to the netlist, and 2 when it could not decide, for
example when no net has a label.

.. note::
   A label on the text layer of a metal names a net of the whole layout, in a
   placed cell too. Do not put port names of a reusable cell there: placed on
   different nets, the cell gives opens and shorts.

The LVS this release supports on an assembly is ``assembly-lvs``, below.

A reference netlist is optional. When one is given, KLayout's netlist compare
runs in strict port mode in addition to the label checks, so a device terminal
left on a floating net (a capacitor without its via, for example) fails the
compare rather than passing quietly.

The scope is one interposer layout against one reference netlist, in the
interposer technology, with the interposer's own device set. That is level 2 of
the three levels of LVS in a 2.5D assembly, and it is ordinary PDK LVS. A clean
result here says nothing about level 3, whether the dies are connected to each
other as the system netlist declares. This release checks level 3 with a
separate tool, ``assembly-lvs`` (:doc:`/tools/09_assembly_lvs`), which compares
the connectivity of the placed assembly's artwork with its declared nets. It
does not check the devices inside the dies or inside the interposer, nor the
electrical behaviour of the assembly, and it is not sign-off, so this deck and
the die-level LVS stay needed beside it. :doc:`/intro/01_what_is_the_adk` sets
out all three levels and both axes of assembly verification.

The PCell library
-----------------

``libs.tech/klayout/python/intm4tm2_pycell_lib`` registers a ``pya.Library``
named ``IntM4TM2`` bound to the ``intm4tm2`` technology. The technology macro
``tech/pymacros/autorun.lym`` bootstraps ``sys.path`` and imports it, the same
way the SG13G2 open PDK serves its own pycell library.

.. list-table::
    :header-rows: 1
    :widths: 18 34 48

    * - Cell
      - Key parameters
      - Output
    * - ``CuPillarPad``
      - ``diameter`` (passivation opening, default ``35u``), ``passEncl``
        (TopMetal2 enclosure, default ``7.5u``), ``addFillerEx``
      - TopMetal2 134/0, ``dfpad:pillar`` 41/35 and ``Recog:pillar`` 99/35 at
        pad size; ``Passiv:pillar`` 9/35 at the opening; optional nofill
        circles. 256-point circles, the discretisation the assembly flow and
        the ``copperpillar`` DRC tolerances assume.
    * - ``SolderBumpPad``
      - ``diameter`` (passivation opening, default ``60u``), ``passEncl``
        (TopMetal2 enclosure, default ``10u``), ``addFillerEx``
      - The landing for a die on a solder bump, drawn as ``CuPillarPad`` is:
        TopMetal2 134/0, ``dfpad:sbump`` 41/36 and ``Recog:sbump`` 99/36 at pad
        size; ``Passiv:sbump`` 9/36 at the opening.
    * - ``cmim``
      - ``w``, ``l`` (default ``6.99u``), ``C`` and ``Calculate`` for
        capacitance-driven sizing; ``topMetalTerminals`` (``nil`` or ``t``).
        A size the DRC would reject draws nothing
        and prints why.
      - MIM 36/0 plate, Metal5 67/0 bottom plate, TopMetal1 126/0 top plate,
        ``Vmim`` 129/0 via array, the terminals ``PLUS`` 126/2 and ``MINUS``
        67/2, TEXT 63/0 labels. Ported from the SG13G2 open PDK cell.
    * - ``tfr``
      - ``w``, ``l`` (default ``2.5u`` x ``3.5u``, the smallest),
        ``contactRows`` (default 1, the only value the LVS takes),
        ``topMetalTerminals`` (``nil`` or ``t``)
      - ThinFilmRes 146/0 film with ``Via4`` rows and a Metal5 landing at each
        end, terminals ``PLUS`` and ``MINUS`` on Metal5 pin 67/2.
    * - ``inductor2``, ``inductor3``
      - ``w`` (default ``2u``), ``s`` (``2.1u``), ``d`` (inner diameter),
        ``nr_r`` (turns, always even for ``inductor3``)
      - Octagonal spiral on TopMetal2 134/0 with its crossings on TopMetal1
        126/0. ``inductor3`` has a centre tap. The ngspice models hold for a
        part of the sizes: ``w`` 6 to 20 um, ``s`` 2.1 to 5 um, ``d`` up to
        400 um and at least 80 um for ``inductor3``, 3 turns for ``inductor2``
        and 2 for ``inductor3``. The default
        sizes are outside this range. The models were compared with
        simulations, not with silicon. The inductance the cell's dialog shows is a rough estimate and can
        be tens of percent too high for small coils. ``packaging-flow
        device-facts`` shows a value calculated from the drawn geometry, with
        its conditions.
    * - ``bondpad``
      - ``shape`` (octagon, square, circle), ``padType`` (bondpad or probepad),
        ``diameter`` (default ``80u``), ``topMetal``, ``bottomMetal``,
        ``stack``, ``passEncl``
      - Top-metal pad with a ``Passiv`` 9/0 opening inset by the enclosure.
        ``bondpad`` draws a ``dfpad`` 41/0 marker so bond-pad rules apply;
        ``probepad`` draws none. ``stack='t'`` adds Metal4, Metal5 and
        TopMetal1 rings tied with via arrays.
    * - ``sealring``
      - ``l`` and ``w`` (the whole outline, default ``1000.000u``),
        ``addSlit`` (``nil`` or ``t``)
      - The seal ring boundary 39/4 at the outline, with the ring inside it:
        ``EdgeSeal`` and the four metals on one footprint, the ``Via4``,
        ``TopVia1`` and ``TopVia2`` rings, a ``Passiv`` ring outside it, and
        two TEXT 63/0 labels. Origin at the lower-left corner of the outline.

With ``topMetalTerminals`` set to ``t``, the terminals of a ``cmim`` or a
``tfr`` that lie on Metal5 come up to a bar of TopMetal1. The default is
``nil``. A device that a design places on the interposer through the technology
manifest is drawn with ``t``, so it is larger than the default cell.

.. note::
   ``bondpad`` and ``CuPillarPad`` are deliberate complements. ``bondpad``
   draws the plain ``dfpad`` purpose so the bond-pad rule table applies to it;
   ``CuPillarPad`` rides the ``pillar`` purpose (datatype 35) precisely to avoid
   those rules and to pick up the Cu-pillar table instead.

The seal ring
~~~~~~~~~~~~~

``sealring`` draws the backend part of the IHP seal ring the way the open
SG13G2 generator draws it: each corner a four-step staircase inside a
``Seal.k`` square, the via rings 1.30 um in from the outer edge of the ring
metal, and the ``Passiv`` ring 3.0 um outside the ring. Widths come from the
same rule file the decks read. ``EdgeSeal`` sits 30 um inside the outline, and
the scribe lane is the fab's, outside the outline. The smallest outline the
cell draws is 114.25 um on a side, and both sizes must sit on the 5 nm grid.

``addSlit='t'`` cuts the ring once, at the middle of its left side, for a
design that cannot have a closed metal loop around the board. Each metal is cut
by its minimum space and each via ring by 2.81 um; ``EdgeSeal`` and ``Passiv``
stay closed. That is the slit the ``sealring`` deck accepts.

One label gives the registration size and area. The other reads
``PDK version: intm4tm2 <version>``: the version declared in the ``[project]``
table of ``pyproject.toml``, or ``unknown`` when the tree declares none. In a
tree that is its own git checkout with a tracked file changed, the label adds
``(local changes)`` after the version. The label names no commit.

.. important::
   The label changes when the PDK's version rises, not with every commit: two
   commits of one version draw the same layout, apart from the GDS
   timestamps. The version rises with any change to the files the PDK draws or
   checks with; the PDK's ``CHANGELOG.md`` states the rule. Compare layouts by
   XOR, not by file digest.

Adding the seal ring headlessly
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``tech/scripts/sealring.py`` adds the ring in KLayout batch mode. With
``input`` it adds the ring to the only top cell of that layout; without it, it
writes a layout whose single ``sealring_top`` cell holds only the ring.

.. code-block:: bash

    klayout -zz -rx -r tech/scripts/sealring.py \
        -rd length=1000 -rd width=800 -rd output=sealring.gds

.. code-block:: text

    sealring: wrote sealring.gds: outline 1000.0 x 800.0 um at (0.0, 0.0) um, slit false

``length`` (x) and ``width`` (y) are the whole outline in um. ``-rd input=``
names a layout to add the ring to, ``-rd offset_x=`` and ``-rd offset_y=`` place
the outline's lower-left corner (default 0), and ``-rd slit=true`` cuts the
slit. Sizes and offsets must be on the 5 nm grid, and the output carries no
PCell context.

The script takes the PCell from the library of the tree it belongs to. It
exits 1 after a single ``sealring: error:`` line when an argument is missing,
empty or off the grid, when the input layout cannot be read or has other than
one top cell or a database unit other than 0.001 um, when the output cannot be
written, when the library or a module it imports was already loaded from
another tree, and when ``KLAYOUT_LYP_FILE`` names an existing file other than
this tree's ``tech/intm4tm2.lyp``, a copy included. ``-rx`` skips the autorun
macros, which is the simplest way to keep another tree's library out of the
run.

Cu-pillar generation
--------------------

``libs.tech/klayout/python/bump_mirror.py`` is the standalone Cu-pillar pad
generator. It takes pin lists, places and mirrors the pads onto the interposer,
DRC pre-validates them against the interposer rules, and only then writes GDS.

Validate only, without a GDS:

.. code-block:: bash

    python3 python/bump_mirror.py --pins U1=pins_u1.json U2=pins_u2.json \
        --chiplet design.chiplet --validate-only --report report.json

Generate the Cu-pillar GDS:

.. code-block:: bash

    python3 python/bump_mirror.py --pins U1=pins_u1.json --position U1=1000,2000 \
        -o cupillars.gds

Positions come either from ``--position REF=X,Y`` (with ``--rotation REF=DEG``)
or from a ``.chiplet`` file via ``--chiplet``; the two are mutually exclusive and
one is required. ``--diameter`` and ``--enclosure`` override the passivation
opening and the TopMetal2 enclosure. ``--report FILE`` writes a JSON validation
report.

Auto-resolve is on by default: when the placement produces a DRC collision, the
generator conservatively shifts pillars within a per-pillar budget
(``--max-displacement``, default 10 um) instead of dropping the device.
``--no-auto-resolve`` turns that off, so any device with a violation is dropped.
``--auto-resolve-best-effort`` only silences the ``auto-resolve FAILED`` line
when auto-resolve does not converge; a device with collisions left still fails
DRC and is dropped.

A device that fails DRC is left out of the GDS, and a generate run still writes
the GDS of the devices that passed. The ``Failed devices:`` line on stdout and the
``failed_devices`` list in the ``--report`` JSON name the dropped devices.

The exit code reports a failed device:

- 0 when no device failed and, in a generate run, at least one device passed.
  A device skipped in ``--chiplet`` mode because it has no connection stack is
  not a failure.
- 1 when any device failed DRC or had no bump locations. The
  ``Exiting non-zero: N device(s) failed: ...`` line on stderr names them. Exit
  1 can come with a partial GDS, because a generate run still writes the
  devices that passed.
- 1 also when the input is bad: a malformed ``--pins``, ``--position`` or
  ``--rotation`` token, a missing pin file, coordinates that are not numbers, a
  ``--diameter`` that matches no Table 6.1 opening, or no usable
  ``gds_to_kicad``. The run then prints ``Error: ...`` instead and names no
  device.
- 2 when ``argparse`` rejects the command line: ``--pins`` missing, both or
  neither of ``--position`` and ``--chiplet``, or both ``--auto-resolve`` and
  ``--no-auto-resolve``.

A generate run in which no device passed, skipped ones included, writes no GDS
and exits 1. The same input with ``--validate-only`` exits 0 when nothing
failed.

Two properties of this generator are worth understanding.

**The PCell is the single source of the pad geometry.** ``CuPillarGenerator`` is
a thin placer that instantiates the ``CuPillarPad`` PCell and flattens it into
the output GDS. It does not redraw the pad. A parity test pins the placed output
to a directly instantiated PCell, per-layer XOR empty, for every Table 6.1
option. Parameter *values* in the assembly flow come from the interconnect PDK
manifest, not from this file.

**It refuses to draw bodies it does not own.** The 3D pillar and bump volumes
belong to the interconnect PDK. ``bump_mirror.py`` resolves that PDK through
``$INTERCONNECT_PDK_ROOT`` first, then a sibling checkout named
``interconnect_pdk`` or ``IHP-Interconnect-IntM4TM2``. If neither resolves it
raises ``RuntimeError("interconnect_pdk not found")`` rather than emitting pads
without their bodies, which would look correct and be silently incomplete. The
failure is raised when a pad cell is built, so ``--validate-only`` still works
without the interconnect PDK on disk: the validator is coordinate arithmetic
against the interposer's own ``Padc_b`` and ``Padc_e``, with no GDS involved.

In the KiCad flow, ``hyp_to_gds`` uses this same module. It either merges a
pre-generated GDS passed with ``--cupillar-gds``, or imports ``bump_mirror``
directly and generates the pillars during export; without a resolvable
``INTERPOSER_PDK_ROOT`` it refuses to emit a complete assembly GDS rather than
emitting one without pillars. ``--cupillar-gds`` does not name a method for a
die. ``chiplet-export`` stops when a flip-chip die has an empty ``CONNECTION``
field and no method is chosen for all dies with ``--connection``. See
:doc:`/flow/05_hyp_to_gds`.

The KiCad side
--------------

Interposer assemblies are drawn as KiCad boards, so the PDK ships the KiCad-side
technology as well, under ``libs.tech/kicad/``.

The board template
~~~~~~~~~~~~~~~~~~

``interposer_template.kicad_pcb`` is a four-copper-layer board whose copper
layers are already renamed after the PDK metals:

.. list-table::
    :header-rows: 1
    :widths: 30 30 40

    * - KiCad layer
      - PDK metal
      - Notes
    * - ``F.Cu``
      - ``TopMetal2``
      - Top thick metal, carries the pad openings
    * - ``In1.Cu``
      - ``TopMetal1``
      - Thick metal
    * - ``In2.Cu``
      - ``Metal5``
      - Thin metal
    * - ``B.Cu``
      - ``Metal4``
      - Lowest routing metal

The reason to start from the template is mechanical: the HYP-to-GDS exporter maps
board copper layers to PDK metals **by name**. A board that keeps the default KiCad
names leaves its routing on layers the PDK does not recognise. When most of the
routing lands on unmapped layers the exporter aborts and points back at the
template; when only some of it does it warns and continues. You can reproduce the
renames on an existing board through ``Board Setup > Board Editor Layers``
instead.

Three board text variables tie the board to the PDKs. The template ships none of
them populated, on purpose.

.. list-table::
    :header-rows: 1
    :widths: 30 70

    * - Variable
      - Meaning
    * - ``INTERPOSER_LYP``
      - Path to the layer properties file. Use the portable form
        ``${INTERPOSER_PDK_ROOT}/libs.tech/klayout/tech/intm4tm2.lyp``;
        consumers expand it from the environment or the sibling-checkout
        search. When unset, readers fall back to the same discovery.
    * - ``INTERPOSER_ADAPTER``
      - The ADK interposer adapter id used by the assembly DRC. Defaults to
        ``intm4tm2``; set it only to override.
    * - ``INTERCONNECT_ADAPTER``
      - Optional interconnect method id, validated against the interconnect
        PDK manifest at export time. Per-die overrides go in a ``CONNECTION``
        footprint field.

Draw the interposer outline on ``Edge.Cuts``: the exporter derives the interposer
dimensions from its bounding box and warns about components placed outside it.
The template's example routing (a small mesh on ``Metal5``, a few wires, four
vias) is there as a reference and is meant to be deleted.

The rules and project files
~~~~~~~~~~~~~~~~~~~~~~~~~~~

KiCad reads its custom design rules from the ``.kicad_dru`` file named after
the board, and its board setup and net classes from the ``.kicad_pro``. The
template ships both, ``interposer_template.kicad_dru`` and
``interposer_template.kicad_pro``: copy them beside your board as
``<board>.kicad_dru`` and ``<board>.kicad_pro``. Both are generated by
``libs.tech/kicad/scripts/kicad_rules_gen.py`` from
``interposer_tech_default.json``, the file the KLayout decks read, so do not
edit them by hand.

The rules file carries, per copper layer, the metal's minimum width and
clearance, plus two warnings that rest on one item's own size:

* ``TM2.bR``: a larger TopMetal2 clearance beside a wire wider than
  ``TM2_bR_w``, and beside a pad wider than ``TM2_bR_w`` and longer than
  ``TM2_bR_cr``. Both hold TopMetal2 metal to other TopMetal2 metal only,
  not to the board outline.
* ``Slt.c``: a wire wider than the ``Slt_c`` maximum on any metal layer. A
  wider wire needs slits, and cutting them is the designer's step, with the
  KLayout slit macro ``interposer_filler_slit.lym`` on the GDS. No flow step
  cuts them.

The project file gives each metal a net class with its width and space and a
via of the level that lands on it, and ``Default`` the TopMetal2 values with a
TopVia2 via, which are legal on every layer. Each class carries every key the
ADK KiCad build writes for one, because KiCad ignores an incomplete class and
falls back to its printed-board defaults, which hold every via to a 0.3 mm
minimum.
The copper-to-edge floor is 0.001 mm, so metal that touches the outline is
flagged.

.. note::
   KiCad's check is an aid while drawing and misses violations. It flags a
   clearance only once it is more than its DRC epsilon (0.5 um by default)
   under the rule, so the Metal4 and Metal5 space is never caught; it checks
   one track or pad at a time, so merged metal, zones and graphic shapes stay
   KLayout checks; and it sees the board, not the exported GDS. The
   ``TM2.bR`` warnings have no parallel-run condition, so they also fire on
   runs the deck accepts. The KLayout decks on the GDS are the DRC that
   counts. ``libs.tech/kicad/README.md`` lists each rule's gaps.

One PDK version names one set of bytes for the two files, and the PDK's tests
pin their digests per version from 0.3.0 on, so a consumer may pin them too.

Device footprints and symbols
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``libs.tech/kicad/footprints/intm4tm2.pretty`` holds the MIM capacitor family.
The footprints are **real-size**: each mirrors the plate geometry of the KLayout
PCell rather than using a symbolic land pattern, so the metal drawn on the board
is the same size as the capacitor drawn in the layout. For a plate ``w`` by
``l`` (um), the MINUS plate on Metal5 is the outer ``(w + 1.2) x (l + 1.2)``
rectangle and the PLUS plate on TopMetal1 is the inner rectangle from the PCell
via array, concentric with it.

Because those two plates are on the *inner* copper layers, pad 1 lands on
``In1.Cu`` (TopMetal1) and pad 2 on ``In2.Cu`` (Metal5). Routing to a capacitor
therefore happens on the inner metals, not on ``F.Cu`` or ``B.Cu``. This is
correct for the interposer stack and surprises people used to ordinary SMD parts.

The family is keyed by round capacitance rather than by round plate dimensions,
from ``CMIM_10fF`` to ``CMIM_5pF``, with each member's ``w = l`` being the
grid-snapped square-cap solution for its nominal value (every member lands within
about 0.1 percent of nominal). ``libs.tech/kicad/scripts/cmim_footprint_gen.py``
generates them, and can solve an arbitrary target on demand:

.. code-block:: bash

    python3 libs.tech/kicad/scripts/cmim_footprint_gen.py --cap 250f --out my_cmim.kicad_mod
    python3 libs.tech/kicad/scripts/cmim_footprint_gen.py --w 12u --l 8u --out my_cmim.kicad_mod
    python3 libs.tech/kicad/scripts/cmim_footprint_gen.py --family --outdir my_cmim.pretty

Without ``--outdir``, ``--family`` rewrites the family the PDK ships in
``intm4tm2.pretty``, which only a writable checkout of the PDK allows.

The generator re-implements the PCell plate maths from the same
``intm4tm2_tech.json`` the PCell reads, so it has no KLayout dependency. The
duplication is not allowed to drift: a test regenerates the real PCell headlessly
and asserts each footprint's pad sizes equal the PCell's Metal5 and TopMetal1
bounding boxes within 2 nm.

The schematic side is ``symbols/cap_cmim.kicad_sym``, a hybrid set: one generic
``cap_cmim`` (edit ``w`` and ``l`` for any value) plus nine value-keyed derived
symbols. The reason the values are pre-baked is that KiCad cannot back-solve
capacitance live, so there is no way to type "100 fF" and have the editor compute
the plate size. The netlist still carries ``w``, ``l`` and ``m``, never a
capacitance number; the displayed capacitance is informational.

What ``INTERPOSER_PDK_ROOT`` provides
-------------------------------------

Other tools in the flow do not hardcode any of the above. They locate this
repository through ``INTERPOSER_PDK_ROOT``, or a sibling checkout named
``interposer`` or ``OpenIntM4TM2``, and check a marker under the root before
accepting it. The KiCad export plugin and ``hyp_to_gds`` look for
``libs.tech/adk/technology.json``, the carrier technology package manifest,
and refuse a set root without it; Chiplet Studio and ``pads_vs_pillars`` look
for ``libs.tech/klayout``.
:doc:`/install/03_environment` has the details. They read from it:

.. list-table::
    :header-rows: 1
    :widths: 30 70

    * - Consumer
      - What it takes
    * - ``hyp_to_gds``
      - ``bump_mirror.py`` for Cu-pillar geometry and its DRC pre-validation;
        the default ``.lyp`` path it writes into the emitted ``.chiplet``; the
        board template location
    * - Chiplet export plugin
      - The same root, resolved for the export dialog and forwarded to the
        orchestrator
    * - Chiplet Studio
      - ``intm4tm2.lyp`` for 2D rendering and, through the ``intm4tm2``
        stackup, the ``attachment_surface_z`` that interconnect fragments
        offset against
    * - interposer-pnr
      - The stack and the KiCad rule and project files the manifest names, and
        the routing descriptor when ``--tech`` names the manifest
    * - packaging-flow
      - The technology manifest, for the stack, the layer sheet, the wire bond
        profiles and the devices on the interposer
    * - ADK assembly DRC
      - Nothing directly. It reaches the interposer only through the
        ``intm4tm2`` adapter, which is a file in the ADK, not in this PDK.

The last row is the important one. See :doc:`/adk/01_architecture`.

From 0.4.0 the tree also ships a technology manifest,
``libs.tech/adk/technology.json``. It says where a design flow finds this
PDK's files (the layer sheet, the routing descriptors, the stack, the DRC and
the KiCad template) and states facts about the PDK: its grid, its attach
methods, its seal ring cell, and the devices a design may place on the
interposer (``cap_cmim``, ``inductor2``, ``inductor3`` and ``tfr``). Its paths are relative to the repository root.
The routing descriptors sit under ``libs.tech/adk/routing/``, one per variant
(``base``, ``rdl2`` and ``rdl2_sbump``), each bound by its sha256 in the
manifest. ``interposer-pnr`` routes from them when ``--tech`` names this
manifest, ``--tech <root>/libs.tech/adk/technology.json#rdl2`` for instance. With
a descriptor name instead, the default in packaging-flow, it routes from its own
copies (:doc:`/formats/00_shared_data`).

.. note::
   The ``assembly`` deck used to live in this repository and was promoted out of
   it into the ADK. ``run_drc.py`` still recognises the name and redirects you to
   ``adk/klayout/drc/run_drc.py --interposer-adapter <name>``. See
   :doc:`/adk/05_run_drc`.

Simulation and extraction support
---------------------------------

The geometry files carry no vertical information, so the PDK ships the z stack
separately for the tools that need it:

.. list-table::
    :header-rows: 1
    :widths: 40 20 40

    * - Path
      - Tool
      - Notes
    * - ``libs.tech/openems/openems_intm4tm2/workflow/INTM4TM2.xml``
      - openEMS
      - 250 um Si carrier at 0.025 S/m (default)
    * - ``libs.tech/openems/openems_intm4tm2/workflow/INTM4TM2_nosub.xml``
      - openEMS
      - No lossy substrate, 2 um SiO2 spacer
    * - ``libs.tech/palace/workflow/INTM4TM2.xml``
      - Palace
      - 250 um Si carrier at 0.025 S/m, backside ground sheet
    * - ``libs.tech/palace/workflow/INTM4TM2_nosub.xml``
      - Palace
      - No substrate
    * - ``libs.tech/parasitics/itf/intm4tm2_typ.itf``
      - RC extraction
      - Typical corner, single stack
    * - ``libs.tech/parasitics/itf/intm4tm2_max.itf``
      - RC extraction
      - The same stack with the largest resistances and permittivities

The carrier thickness in the substrate variants is ``substrate.thickness_um``
of ``libs.tech/intm4tm2_stack.json``, and the PDK's own tests fail when the
two disagree. The carrier is high-resistivity silicon, 4000 ohm cm
(0.025 S/m). For a carrier of another resistivity, change the ``Substrate``
conductivity in your copy of the XML.

``libs.tech/parasitics/routed_load.py`` keeps the metal fill away from the wires
of a design that states ``fill_keepout``. The flow calls it to work out the area
without fill, and again to check that area in the finished layout. The flow
accepts ``fill_keepout`` only if the ``external`` block names a profile.

The file also holds an estimate of the capacitance of a wire, for dies on copper
pillars and a layout without fill near the wire. Fill near the wire adds to that
load. For a load to design with, use an outside electromagnetic field solver with
the layer stacks of this kit, and give it the layout as it will be made.

``libs.tech/parasitics/fill_halo_widths.json`` gives the halo the fill keep-out
grows around a routed net, one width per fill metal: the widest halo at which
the fill still passed the PDK's filler and density decks in a density ladder on
a reference route.

``libs.tech/ngspice/models/`` carries the ``cap_cmim`` subcircuit and its
corners, ported from the SG13G2 open PDK and trimmed to the devices the
interposer actually has. ``resistors_mod.lib`` models the ``tfr`` with one
nominal value, which is assumed and not confirmed, and has no corners.
``inductors_mod.lib`` models the two inductors. ``libs.tech/xschem/intm4tm2_pr/`` is the xschem symbol
library, and the KiCad symbols above are pinned to it by test so the two
schematic flows cannot disagree on pin order.

``libs.ref/intm4tm2_examples/gds/`` holds example layouts. They are
characterisation test structures, not assemblies.
