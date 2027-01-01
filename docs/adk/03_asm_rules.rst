Assembly placement rules (ASM)
==============================

.. include:: /common.inc
.. include:: tables/_rule_counts.inc

The ASM rules are the assembly-level geometric checks: where a die may sit, how
far it must stay from its neighbours, where the interposer's attachment
geometry is allowed to land relative to a die, and how close a die may come to
the interposer's wire-bond pads.

There are |asm-rule-count| of them. They live in a single deck,
``klayout/drc/rule_decks/8_1_assembly.drc``, and they are written entirely
against abstract inputs: the deck contains no layer number, no PDK name and no
technology assumption. See :doc:`/adk/01_architecture` for why that boundary is
drawn where it is, and :doc:`/adk/02_adapter_contract` for how an adapter
supplies the concrete geometry.

The rule set
------------

.. csv-table:: ADK assembly placement rules
    :file: tables/asm_rules.csv
    :header: "Rule", "Check", "Parameter", "Default", "Unit"
    :widths: 12 48 16 12 12
    :class: adk-rule-table
    :align: left

Defaults come from ``config/rule_params.json`` (registry version
|adk-config-version|). Rules with no parameter are purely geometric: there is no
number to configure, and no adapter can change what they mean.

What the rules see
------------------

The deck evaluates two inputs, and a third when the adapter declares it.

``chiplet_boundary``
    The mechanical outline of every placed chiplet. It is **not** a fabrication
    layer. ``layers_def.drc`` builds it by inserting one polygon per entry of
    the boundary manifest's ``boundaries`` array, converting each
    ``polygon_dbu`` point list into an ``RBA::Polygon``. The manifest is passed
    to the deck as ``-rd manifest=<path>`` and is described in
    :doc:`/formats/04_boundary_manifest`.

``chiplet_attachment_input``
    The region the interposer offers for chiplet attachment, declared by the
    active interposer adapter. On the IHP IntM4TM2 interposer the adapter
    derives it from the Cu-pillar and solder-bump geometry, the openings and
    pads on datatypes 35 and 36. On a different interposer it could be a
    hybrid-bonding pad array. The rules never ask which.

``wire_bond_pad_input`` (optional)
    The interposer's wire-bond pads, declared by the active interposer adapter
    as a lambda that takes a layout source. On IntM4TM2 it is the PDK's own pad
    derivation, the passivation opening, ``dfpad`` and ``TopMetal2`` drawn
    together. Only ASM.g reads it. See `ASM.g: die edge to wire-bond pad`_ for
    why it is a lambda and not a layer.

.. note::

    Because the boundary travels in a manifest, nothing inside a die can
    accidentally look like a chiplet boundary to the checker. The historical
    ``exchange0`` 190/0 path is reachable only through ``--legacy-exchange0``.

The rules
---------

Each rule is given below with the deck source that implements it. The five
panels of the figure show, in plan view, the case each rule is meant to catch
and the neighbouring case it is meant to leave alone.

.. figure:: /_figures/asm_rules.*
    :align: center
    :alt: Five plan-view panels showing what ASM.a, ASM.b, ASM.e, ASM.f and ASM.g each flag and which nearby cases stay legal.
    :width: 90%

    What each ASM rule fires on. The marker geometry is shown in red;
    the cases that are deliberately legal carry no marker.

ASM.a: chiplet boundaries must not overlap
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: ruby

    asm_a = chiplet_boundary.merged(2)
    asm_a.output('ASM.a', 'ASM.a : Chiplet boundaries must not overlap')

``merged(2)`` is a merge with a minimum wrap count of two: it returns only the
regions of the layer that are covered by **two or more** input polygons. Applied
to a layer that holds one polygon per placed die, that is precisely the set of
mutual footprint overlaps.

Three properties of this formulation are worth understanding.

* The marker geometry is the overlap itself, not the offending dies. When you
  open the report you see the exact area in conflict, which is usually what you
  need in order to decide how far to move a die.
* It needs no per-die identity. The check is symmetric and works on a merged,
  anonymous region, which is why the deck can afford to throw die identity away
  when it builds ``chiplet_boundary``.
* It requires **area** overlap. Two boundaries that share an edge with no
  common area are not covered twice anywhere, so ASM.a produces nothing for
  them. ASM.b reports them.

ASM.b: minimum chiplet-to-chiplet spacing
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: ruby

    asm_b_dbu = (asm_b_value / dbu).round
    asm_b_gaps = RBA::EdgePairs.new
    asm_b_touch = polygon_layer
    outlines = chiplet_boundary.data.each.map { |outline| RBA::Region.new(outline) }
    outlines.combination(2) do |one, other|
      apart = (one & other).is_empty?
      asm_b_gaps.insert(one.separation_check(
        other, asm_b_dbu, false, RBA::Region::Euclidian, apart ? 180 : 90))
      asm_b_touch.data.insert(one.sized(2) & other) if apart
    end

The rule takes the dies two at a time and never joins them into one outline. So
two dies that touch do not hide the distance between them, and a slot in the
outline of one die is no finding.

For each pair, ``separation_check`` finds the places where the two outlines are
nearer than ``ASM_b``. Where the two dies do not overlap, it counts edges at any
angle, so two sharp corners that point at each other are found. Two dies that
touch along an edge have no gap, so one outline is also grown by two database
units and compared with the other. This finds turned dies too, where rounding to
the grid leaves a gap or an overlap below one database unit. The marker there is
a strip 2 nm wide. Both parts write under ``ASM.b``. The area where two dies
overlap is reported by ASM.a.

The limit is ``drc_rules['ASM_b']``. The rule's description names it, so the
number stands in the report next to the marker.

The metric is ``Euclidian``, not ``Projection``. Euclidean spacing measures the
true shortest distance in every direction, so a diagonal corner-to-corner gap
between two dies counts as a violation when it is below ``ASM_b``, even though
no pair of parallel facing edges is close. Projection spacing would ignore that
case. For a placement rule whose purpose is to leave room for handling,
underfill and assembly tolerance, the diagonal gap is as real as the orthogonal
one, so the stricter metric is the correct one.

.. tip::

    ASM.b is the only ASM rule with a clean KiCad equivalent. The DRU generator
    emits it as a ``courtyard_clearance`` constraint between die footprints so
    that the interactive
    KiCad session and the batch KLayout run enforce the same number. See
    :doc:`/adk/06_kicad_dru`.

ASM.e: minimum chiplet area
~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: ruby

    asm_e_value = drc_rules['ASM_e'].to_f
    asm_e = chiplet_boundary.with_area(nil, asm_e_value.um2)

``with_area(min, max)`` selects the polygons whose area lies in the half-open
range from ``min`` up to but not including ``max``. Passing ``nil`` for ``min``
leaves the range unbounded below, so every boundary under ``ASM_e`` is selected
however small it is, which is exactly what a sanity check wants: the smaller the
polygon, the more certainly it is an artefact. Because the range is half open, a
boundary of exactly ``ASM_e`` is not flagged.

.. note::

    ASM.e is a **degenerate-polygon sanity check, not a real minimum die size**.
    Nothing in packaging forbids a small die. What the rule catches is a
    boundary that cannot correspond to a physical chiplet at all: a manifest
    entry with a collapsed or near-collapsed polygon, a unit error that shrank a
    footprint by three orders of magnitude, a placeholder outline that was never
    filled in. The default of 10000 um2 is a 100 um by 100 um square, which is
    far below any die the flow actually handles and far above any artefact of a
    broken producer. Do not read it as a manufacturability limit.

ASM.f: attachment geometry must not straddle a chiplet edge
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: ruby

    asm_f = chiplet_attachment_input.overlapping(chiplet_boundary)
                                    .not_inside(chiplet_boundary)

Read the two selectors in order.

``overlapping(chiplet_boundary)``
    Keeps the attachment polygons that share **area** with some chiplet
    boundary. Attachment geometry lying wholly outside every die, for example a
    pillar on a part of the interposer that carries no chiplet, is dropped here
    and never reaches the second selector.

``not_inside(chiplet_boundary)``
    Of what survives, keeps the polygons that are **not** entirely contained in
    a boundary. Attachment geometry fully under a die is legal and is dropped
    here.

What is left is exactly the pathological case: an attachment feature that is
partly under a die and partly outside it, straddling the boundary edge. That is
a pillar or bump the die can only half land on.

The choice of ``overlapping`` over ``interacting`` is deliberate and is the
easiest thing on this page to get wrong. ``interacting`` also selects polygons
that merely *touch* the other region. An attachment pad placed immediately
outside a die, sharing the die's boundary edge but with zero common area, would
therefore survive ``interacting`` and then fail ``not_inside``, producing a
false ASM.f violation on a perfectly legal layout. ``overlapping`` requires
common area, so pure edge abutment stays legal, which is what the rule's own
definition says. The ADK regression suite pins this behaviour with a fixture
whose pad shares the chiplet's right edge and lies entirely outside it, and
asserts that ASM.f does not fire.

ASM.g: die edge to wire-bond pad
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: ruby

    asm_g_value = drc_rules['ASM_g'].to_f
    if wire_bond_pads
      logger.info("ADK: ASM.g #{wire_bond_pads.count} pads checked")
      asm_g_message = "ASM.g : Min. die edge to wire-bond pad distance is #{asm_g_value} um"
      name_adk_number.call('ASM_g', asm_g_message)
      asm_g = wire_bond_pads.separation(chiplet_boundary, asm_g_value.um, euclidian)
      asm_g.output('ASM.g', asm_g_message)
      asm_g.forget
      asm_g_touch = wire_bond_pads.interacting(chiplet_boundary)
      asm_g_touch.output('ASM.g', asm_g_message)
      asm_g_touch.forget
    else
      logger.info("ADK: ASM.g not applicable: #{asm_g_not_applicable}")
      polygon_layer.output('ASM.g', "ASM.g : not applicable: #{asm_g_not_applicable}")
    end

A die must keep ``ASM_g`` clear of every wire-bond pad on the interposer, so
that a bond wire can be landed next to it. The distance is measured edge to
edge from each chiplet boundary to each pad, ``euclidian`` as in ASM.b, so a
pad diagonal to a die corner counts by its true distance. ``separation`` sees
only facing outside edges, so a second selector, ``interacting``, flags a pad
that touches or overlaps a boundary. Both write under ``ASM.g``.

The pads are read from the carrier only. A die layout in the assembly GDS can
draw its own bond pads on the same layers as the interposer's, and those are
not interposer pads. So the adapter declares ``wire_bond_pad_input`` as a
lambda over a layout source, and ``klayout/drc/rule_decks/wire_bond_pads.drc``
calls it once, on a source with every die cell the boundary manifest names
pruned from the hierarchy. Each die cell is matched by its exact name, never by
a pattern. The name is the manifest record's ``cell`` when it carries one,
otherwise ``<instance>_<source_die>``, with ``_flipped`` appended when the
record's transform sets ``mirror_x``: the names the exporter gives die cells. A
hand-built GDS must name its die cells the same way. The deck refuses the run
when a named die cell is not in the layout, since reading past an unknown die
would read its pads. Excluding by
position instead would drop a carrier pad drawn under a die, which is the worst
case this rule exists for, so a pad under a die is read and flagged.

.. important::

    An interposer adapter that declares no ``wire_bond_pad_input`` runs ASM.g as
    **not applicable**, not as passed, and so does a run in legacy
    ``exchange0`` mode, which has no boundary manifest to name the die cells. The report carries an ``ASM.g`` category
    with no item and the description ``ASM.g : not applicable: the interposer
    adapter declares no wire-bond pads``, and ``run_drc.py`` lists it as not
    checked, apart from the rules that passed. A reader of the report must not
    take that empty category for a pass. An adapter that declares the input on
    a layout with no pads is a pass: the log says ``0 pads checked``.

.. _asm_no_edge_rule:

A die over the edge of the interposer
-------------------------------------

No ASM rule finds a die that stands over the edge of the interposer. The deck
does not read the interposer's outline. ``run_drc.py`` says so after every run:
it lists ``ASM.h``, a letter kept for that rule, as not checked.

``packaging-flow run`` compares each die with the size of the interposer in
``system.chiplet`` and refuses a die that leaves it, before the run starts. If you
run the assembly DRC by itself on a layout, compare the dies with the outline
yourself.

There is no ASM.c and no ASM.d
------------------------------

The shipped deck contains exactly ASM.a, ASM.b, ASM.e, ASM.f and ASM.g. The gap in the
lettering is not an omission in this documentation and not a set of rules
waiting to be implemented.

The ADK rules were generalised from an assembly deck that lived inside the
interposer technology, where the letters ran consecutively. Two of those rules,
``c`` and ``d``, were removed during that generalisation, and the surviving
rules kept their original letters instead of being renumbered.

Keeping them has a practical benefit worth knowing about even though the gap
itself is only inherited: a rule name is an identifier that leaves the ADK. It
appears as the category of every entry in the ``.lyrdb`` report, in regression
fixtures, and in anything downstream that parses a report or maintains a waiver
list. Renaming ``ASM.e`` to ``ASM.c`` would change the meaning of every stored
reference to both names without changing any geometry. For the same reason
the newest rule took a fresh letter, ``g``, instead of reusing ``c`` or ``d``:
an older report or waiver that names ASM.c means the removed rule, never this
one.

.. note::

    If you are comparing against older presentation material or papers, note
    that some of it lists ASM.c and ASM.d. Those descriptions predate the
    current deck. ``klayout/drc/rule_decks/8_1_assembly.drc`` is authoritative.

Single-tier limitation
----------------------

``chiplet_boundary`` is a flat 2D region, so **ASM.a flags any XY overlap
between chiplet boundaries**, including two dies legally stacked at different
heights, and per-die z consistency is checked at export rather than by any ASM
rule. :ref:`The known limitations <adk_known_limitations>` give the reasons and
what lifting the limit would take.

Where the numbers come from
---------------------------

.. csv-table:: ASM rule parameters
    :file: tables/asm_params.csv
    :header: "Parameter", "Meaning", "Default", "Unit"
    :widths: 14 54 16 16
    :class: adk-rule-table
    :align: left

``ASM_b`` and ``ASM_g`` are the ADK's assembly rules: 200 um between two dies,
and 200 um from a die edge to a wire-bond pad. They are this project's rules
for the assemblies it builds, **not foundry rules**: no layout-rule document of
the interposer process states them.

``ASM_e`` is an **engineering default, not a foundry-sanctioned rule**. There is
no recorded provenance for its value: no layout-rule document section, no
assembly-house specification, no qualification data. It is a round number
chosen to be safely loose, and it exists so that the checker has something to
check rather than because a process demands it.

A technology with its own number states it in its interposer adapter, which
may override an entry of ``drc_rules``. An override is that technology's own
rule, not a relaxation of the default:

.. code-block:: ruby

    # in pdk_adapters/interposer/<your_interposer>.drc
    drc_rules['ASM_b'] = 250.0   # this interposer's own chiplet spacing rule

The deck and the KiCad DRU generator both apply the override; write it as a
plain literal so the generator can read it (:ref:`the override grammar
<adk_override_grammar>`). Placement reads no adapter, so a packaging-flow run
that dispatches the deck refuses an override of ``ASM_b`` or ``ASM_g`` that
differs from the registry (:ref:`placement and adapter overrides
<adk_placement_overrides>`).

The shipped ``intm4tm2`` adapter states none of the three values, so an IntM4TM2
run checks the ADK's own numbers. A run says so at its end, one line for each of
these rules that ran, and names the adapter. The same lines appear with any
adapter that leaves a value out. They stand on the terminal, not in the runner's
``.log`` file. An adapter that states the ADK's number itself gets no such line.

.. note::

    The situation is different on the interconnect axis. It has no defaults,
    and the ``IXN_*`` numbers of IHP's copper pillar do trace to a published Cu-pillar table and are documented as such in
    :doc:`/adk/04_ixn_rules`. Do not generalise the provenance of one axis to
    the other.

Running these rules
-------------------

The ASM rules run on every assembly DRC invocation; there is no flag to select
them and no way to disable one. See :doc:`/adk/05_run_drc` for the runner, and
:doc:`/flow/06_verification_stages` for where the assembly stage sits relative
to the interposer's own DRC.
