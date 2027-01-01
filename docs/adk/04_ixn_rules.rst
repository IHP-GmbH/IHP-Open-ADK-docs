Interconnect rules (IXN)
========================

.. include:: /common.inc
.. include:: tables/_rule_counts.inc

The interposer axis says *where* chiplet attachment can land. The interconnect
axis says *how dense, by what method*: the bump-to-bump pitch and spacing limits
that are a property of the bumping method (Cu pillar, solder bump, microbump)
rather than of the substrate underneath it. Those two things change
independently in real projects, so the ADK keeps them on separate adapter axes.

The IXN rules implement the second axis. They live in
``klayout/drc/rule_decks/8_2_interconnect.drc`` and, like the ASM rules,
reference no layer number and no PDK name.

.. _adk_ixn_additive:

The axis is optional and additive
---------------------------------

This is the most important property of the axis, and it is enforced structurally
rather than by convention.

``adk_assembly.drc`` builds the rule source as a list of file contents and
evaluates the concatenation once, so that every local variable is shared across
decks. :ref:`adk_architecture_eval_chain` lists the interposer-only chain and
every optional part.

Nothing of this axis is added to the eval chain unless the axis is switched on,
and the two additions have different conditions. The interconnect adapter and
its required-key validation are appended **only** when an interconnect adapter is
supplied. ``8_2_interconnect.drc`` is appended when an interconnect adapter
**or** a per-method file is present, which is what lets a methods file activate
the axis on its own:

.. code-block:: ruby

    parts << File.read(File.join(rule_decks_dir, '8_1_assembly.drc'))
    parts << File.read(File.join(rule_decks_dir, '8_2_interconnect.drc')) if interconnect_adapter || ixn_methods

With neither supplied, none of the axis's parts enter the eval chain: no
interconnect adapter, no key validation and no ``8_2_interconnect.drc``. The
executed checks are then exactly those of the interposer-only chain in
:ref:`adk_architecture_eval_chain`, and the report says that bump spacing and
pitch were not checked: ``IXN.b`` and ``IXN.e`` stand in it as not applicable,
each with the reason. Adding the axis cannot change an ASM verdict.

The rule set
------------

.. csv-table:: ADK interconnect rules
    :file: tables/ixn_rules.csv
    :header: "Rule", "Check", "Mode", "Parameter", "Value"
    :widths: 20 40 16 12 12
    :class: adk-rule-table
    :align: left

There are |ixn-rule-count| rule forms. Which of them appear in a given run
depends on the mode, and the per-method forms expand to one rule name per method
and one per method pair, so the number of rule categories in a report is a
property of the assembly, not a constant.

The checked region
------------------

.. code-block:: ruby

    ixn_region = (defined?(interconnect_region) && !interconnect_region.nil?) \
                 ? interconnect_region : chiplet_attachment_input

By default the IXN rules run over exactly the region the interposer adapter
already declared for the ASM axis. An interconnect adapter **may** narrow it by
declaring ``interconnect_region``, and may do nothing else geometric: it must
not redeclare ``chiplet_attachment_input`` or any fabrication layer, because
those belong to the interposer axis. The fallback exists so that no adapter has
to duplicate a fab layer in order to participate.

The two modes
-------------

Assembly-global mode
~~~~~~~~~~~~~~~~~~~~

Selected by supplying an interconnect adapter and no per-method file. The
adapter's three numbers apply to the whole attachment region.

.. code-block:: ruby

    ixn_b_value = interconnect_rules['IXN_spacing'].to_f
    ixn_b = ixn_region.space(ixn_b_value.um - ixn_circle_tol, euclidian)
    ixn_b.output('IXN.b', "IXN.b : Min. attachment-point spacing is #{ixn_b_value} um")

    ixn_pitch_check = lambda do |openings, pitch|
      openings.extent_refs(:center).space(pitch.um - ixn_circle_tol - 2 * dbu, euclidian)
    end

    ixn_pitch_value = interconnect_rules['IXN_pitch'].to_f
    ixn_e = ixn_pitch_check.call(ixn_region, ixn_pitch_value)
    ixn_e.output('IXN.e', "IXN.e : Min. attachment-point pitch is #{ixn_pitch_value} um")

IXN.b is a euclidean spacing check between attachment points. IXN.e is the pitch
check, from the centre of one opening to the centre of the next
(:ref:`adk_ixn_pitch_as_spacing`).

IXN.b also reports openings that touch or overlap. The deck gets the openings as
one merged region, so two that touch are one polygon, with no space to measure.
Such a polygon is a finding in any of these cases:

- one of its corners points inwards, as where two circles meet;
- it is not as wide as it is high, or not as wide along one diagonal as along the
  other;
- it is at least two openings (twice ``IXN_pad_size``) wide.

A single opening of such a shape is therefore reported too: a method has one
opening size, and its outline is a circle, a regular octagon or a square. The
marker is the whole polygon. Up to ADK 0.3.0 such openings passed.

IXN.b does not see squares that overlap evenly in a larger square, because they
draw the same polygon as one large opening. The check of the drawn pillars
reports that by its size.

Per-method mode
~~~~~~~~~~~~~~~

Selected by supplying ``--interconnect-methods <gds-stem>.ixn_methods.json``.
An assembly may mix interconnect *methods* of the active interconnect PDK: one
die attaches with a coarse pillar option, another with a finer one. One
interconnect PDK per assembly; what varies per die is the method within it.

The sidecar maps a method id to that method's ``IXN_spacing``, ``IXN_pitch``,
``IXN_pad_size`` and the list of die instances using it. Its format is described
in :doc:`/formats/06_ixn_methods`; the numbers in it are derived by the exporter
from the ``.chiplet`` assembly's per-die ``connection:`` ids and the
interconnect PDK manifest, which stays the single source of truth for them.

The deck builds one region per method by intersecting the attachment region with
the boundary polygons of the dies that use it:

.. code-block:: ruby

    ixn_method_ids.each do |mid|
      dies = ixn_per_method[mid]['dies']
      poly = polygon_layer
      boundary_manifest['boundaries'].each do |b|
        next unless dies.include?(b['instance'])
        pts = b['polygon_dbu'].map { |xy| RBA::Point.new(xy[0].to_i, xy[1].to_i) }
        poly.insert(RBA::Polygon.new(pts))
      end
      ixn_method_regions[mid] = ixn_region & poly
    end

Per-method mode therefore **requires the boundary manifest**: the method
definition names die instances, and only the manifest knows where those dies
are. It cannot be combined with ``--legacy-exchange0``, which carries no per-die
instance names, and the runner rejects that combination before spawning KLayout.

.. figure:: /_figures/ixn_regions.*
    :align: center
    :alt: The attachment region cut into two method regions by the die boundary polygons, with per-method spacing and pitch checks inside each region, a cross-method spacing check across the gap between them, and an unclaimed remainder outside both.
    :width: 90%

    Per-method mode. The attachment region is cut into one region per
    interconnect method by the boundary manifest, and three families of check
    run over the pieces.

Three families of check then run.

``IXN.b.<method>`` and ``IXN.e.<method>``
    The same spacing and pitch checks as assembly-global mode, but each with
    that method's own numbers and confined to that method's region. For the
    pitch, an opening across a die's edge is measured whole, not at the centre
    of the part inside the die. Method ids are iterated in sorted order, so the
    rule categories in a report are stable across runs.

``IXN.x.<method1>.<method2>``
    A cross-method check over every unordered pair of methods, emitted with
    ``separation``, which is a two-layer check between the two method regions:

    .. code-block:: ruby

        ixn_x_value = [ixn_per_method[m1]['IXN_spacing'].to_f,
                       ixn_per_method[m2]['IXN_spacing'].to_f].max
        ixn_x = ixn_method_regions[m1].separation(ixn_method_regions[m2],
                                                  ixn_x_value.um - ixn_circle_tol,
                                                  euclidian)

    This exists because the per-method checks are blind to each other. A method
    region contains only its own pads, so ``IXN.b.<m1>`` never sees an ``m2``
    pad sitting just across the gap between two neighbouring dies. Without
    IXN.x, the space between dies using different methods would be unchecked.

    The value used is the **larger** of the two spacings, which is a deliberate
    conservative choice rather than a derived number. There is no general answer
    to "what is the minimum spacing between a Cu pillar and a microbump": it
    depends on both processes and on the assembly house. Taking the stricter of
    the two is guaranteed to be at least as safe as either method alone, and it
    is honest about being a floor rather than a specification.

    There is no key for a number of your own between two methods.

``IXN.b.unclaimed`` and ``IXN.e.unclaimed``
    Attachment geometry that no method's region covers, computed as
    ``ixn_region - ixn_claimed``. These are pads on parts of the interposer that
    sit under no die at all, or under a die that the methods file does not
    mention.

    They are checked with the **adapter's** assembly-global numbers, and only if
    an interconnect adapter was supplied.

``IXN.x.<method>.unclaimed``
    Each method's pads against the unclaimed pads, at the larger of the method's
    and the adapter's spacing, by the same reasoning as ``IXN.x``. The checks
    above are blind to this pair: ``IXN.b.<method>`` sees only its own method's
    pads, and ``IXN.b.unclaimed`` only unclaimed ones. Also only with an adapter.

``IXN.unassociated``
    With a methods file and no adapter, the deck has no number to apply to the
    unclaimed pads. Rather than pass them, it reports every one of them under
    this rule. It is a coverage finding, not a spacing violation: the marker
    says the pad was not checked. Like any finding it makes the run exit 1.

.. tip::

    Supplying both an interconnect adapter and a methods file is the useful
    combination. The methods file gives each die the numbers its own attachment
    method demands; the adapter provides the fallback floor for everything the
    methods file does not claim, so no attachment geometry escapes checking.

.. _adk_ixn_pitch_as_spacing:

How the pitch is measured
-------------------------

Both modes measure the pitch between the centres of the drawn openings, whatever
their size. The deck draws a square of two database units on the centre of each
opening and checks the space between these squares, because KLayout has no pitch
check of its own. The centre is that of the opening's bounding box.

Spacing and pitch are therefore two separate findings. With the numbers of
``ihp_cupillar``, two openings of 30 um at a pitch of 72 um keep the spacing and
break the pitch. Two openings of 40 um at a pitch of 75 um keep the pitch and
break the spacing.

Up to ADK 0.3.0 the deck tested the gap against ``IXN_pitch`` less
``IXN_pad_size``. Openings smaller than ``IXN_pad_size`` passed below the pitch,
and larger ones failed at a legal pitch. Check a layout with such openings again.

.. note::

    The interposer DRC deck does not emit its own pitch rules, ``Padc.e`` in
    ``6_9_copperpillar.drc`` and ``Padb.e`` in ``6_9_solderbump.drc``. There,
    pitch minus pad size equals the matching space rule (``Padc.b`` at every
    Table 6.1 option, ``Padb.b`` for the solder bump), so for openings of that
    size the space check covers the pitch. In the two-stage
    KLayout DRC, pitch is therefore checked only at the assembly stage, by the
    IXN axis when it is enabled. The interposer's standalone ``bump_mirror.py``
    pre-DRC still checks ``Padc.e`` as a centre-to-centre pitch.

The 10 nm circle tolerance
--------------------------

Every IXN spacing evaluation subtracts a fixed tolerance:

.. code-block:: ruby

    ixn_circle_tol = 0.01   # um

Attachment points are round. A circle in a GDS layout is a polygon, and the
producers in this flow approximate it with 256 vertices whose coordinates are
then snapped to the database grid, typically 1 nm. Both steps lose area: the
polygon is inscribed in the true circle, and rounding moves vertices by up to
half a grid step. A pad array drawn exactly at the method's minimum spacing
therefore measures a few nanometres short of it once it is geometry, and an
untolerated check would report a violation on a layout that is correct by
construction.

Ten nanometres is comfortably above the discretisation error at 256 points on a
1 nm grid and far below any spacing the methods use, so it removes the artefact
without weakening the rule in any way a designer could exploit. It is the same
constant, for the same reason, as the interposer deck's ``padc_b_tol`` on the
Cu-pillar spacing check and ``padc_c_tol`` on the Cu-pillar enclosure check.

If your process has a hard minimum, state the number 0.01 um larger in the
adapter. The report then shows the larger number.

The shape test for openings that touch has limits of its own: the widths may
differ by 1 %, and a corner counts as pointing inwards from 5 degrees. A circle
passes when it is drawn with 24 corners or more, or with a number of corners
divisible by four.

.. _adk_ixn_fail_loud:

Fail-loud validation
--------------------

The IXN axis reads numbers and die names from files that other tools wrote.
Almost every way that input can be wrong is turned into an abort rather than a
quiet under-check. There are four layers of checking.

The runner, before KLayout starts
    ``resolve_ixn_methods_path`` requires the file to exist, to parse as a JSON
    object, to carry ``"schema": "adk-ixn-methods"``, and to carry exactly the
    version the runner supports. A stale or foreign methods file is rejected
    here rather than by the deck, which reads it blind.

The wrapper, before the rules are evaluated
    ``adk_assembly.drc`` checks that every method entry carries all four
    required keys and names the offending method and key if one is missing. It
    also raises if a methods file is supplied without a boundary manifest.

    For the adapter path, the wrapper validates the three keys right after the
    adapter. Each must be there and must be a number larger than 0. No value is
    assumed for a key that is left out: the run stops and names every key that
    is missing.

Die-instance resolution, in the deck
    .. code-block:: ruby

        manifest_instances = boundary_manifest['boundaries'].map { |b| b['instance'] }.compact
        referenced_dies = ixn_method_ids.flat_map { |mid| ixn_per_method[mid]['dies'] }.uniq
        missing_dies = referenced_dies - manifest_instances
        unless missing_dies.empty?
          raise "Per-method interconnect references die instance(s) not in the " \
                "boundary manifest: ..."
        end

    This one is the subtlest and the most valuable. ``instance`` is optional in
    the boundary-manifest schema, and a method's ``dies`` list is just strings.
    A boundary that omits its instance name, or a typo in the methods file,
    would produce an empty or partial method region: that chiplet's pads would
    silently fall out of the method they belong to, and the run would report
    fewer violations than it should. Silent under-checking is the worst failure
    mode a DRC can have, so the deck refuses to run and prints both the
    unresolved names and the instances the manifest does contain.

Pitch against pad size
    .. code-block:: ruby

        raise "Interconnect method '#{mid}': IXN_pitch (#{ixn_pitch_value}) must " \
              "exceed IXN_pad_size (#{ixn_pad_size})." if ixn_pitch_value <= ixn_pad_size

    A pitch not greater than the pad size makes the derived minimum spacing zero
    or negative, which is a check that can never fail. The same guard exists on
    the adapter path with a message naming the adapter instead of the method.

Where the numbers come from
---------------------------

.. csv-table:: IXN rule parameters
    :file: tables/ixn_params.csv
    :header: "Parameter", "Meaning", "Unit"
    :widths: 18 66 16
    :class: adk-rule-table
    :align: left

The numbers are those of the adapter you select, and an adapter for another
process sets its own. :doc:`/adk/02_adapter_contract` lists those of the shipped
adapters. Unlike the ASM defaults, the numbers of ``ihp_cupillar`` name
their source. They come from the bumping vendor's Cu-pillar table, Table 6.1 of the SG13G2 layout rules, and are its
default option, Option 1: a 35 um passivation opening, 40 um minimum space,
75 um minimum pitch.

They were chosen to match the interposer technology's own values rather than
to be independently reasonable. ``interposer_tech_default.json`` sets
``Padc_a = 35``, ``Padc_b = 40`` and ``Padc_e = 75`` from the same table. The
interposer's ``6_9_copperpillar.drc`` checks Padc.a and Padc.b; ``Padc_e``
carries the same 75 um, but that deck emits no Padc.e rule (see
:ref:`adk_ixn_pitch_as_spacing`). Mapping ``IXN_pad_size``, ``IXN_spacing``
and ``IXN_pitch`` onto those three numbers means the interposer stage and the
assembly stage of the two-stage DRC check the same values, so a design cannot
pass one stage and fail the other on the same physical constraint.

The consequence for the coarser options of the table (Option 2 at 40 um opening
and 80 um pitch, Option 3 at 45 um and 95 um) is that a design using them is
checked against the Option 1 floor, exactly as it is at the interposer stage.
That is safe but not exact. Per-option adapters are trivial copies of
``ihp_cupillar.drc`` with the Table 6.1 values for the relevant option, and can
be added when a design needs option-specific checking.

.. note::

    Even with recorded provenance, these are the values of a preview release.
    They describe one bumping option of one vendor's table. Confirm the numbers
    for your own assembly process before relying on a clean IXN result.

Shipped interconnect adapters
-----------------------------

An interconnect adapter is a parameter pack and nothing more: three assignments
into ``interconnect_rules``, no layer and no geometry.
:doc:`/adk/02_adapter_contract` carries the table of shipped adapters, the
``ihp_cupillar`` listing, and what each one is for.

See :doc:`/adk/02_adapter_contract` for the full contract an adapter must
satisfy, and :doc:`/adk/05_run_drc` for how to select one.
