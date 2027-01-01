Components and optional blocks
==============================

.. include:: /common.inc
.. include:: /_frame_values.inc

This page continues :doc:`/formats/01_chiplet` with the blocks that describe
what an assembly places, the blocks a file may omit entirely, and a complete
worked file.


The components block
--------------------

An array of component definitions. Each entry is one physical element of the
assembly.

.. list-table:: Component fields
    :header-rows: 1
    :widths: 24 10 16 50
    :class: adk-wide-table

    * - Key
      - Required
      - Default
      - Description
    * - ``id``
      - yes
      -
      - Unique component identifier. Uniqueness is expected by consumers, not
        enforced by the reference reader.
    * - ``type``
      - yes
      -
      - ``die``, ``die_array``, ``interposer``, ``substrate`` or
        ``carrier_macro`` (from format 1.7, a device of the interposer's
        technology placed on the interposer).
    * - ``technology``
      - no
      - ``""``
      - Reference to a technology id.
    * - ``anchor``
      - see note
      - ``bbox_center``
      - How the component's mesh is centred: ``gds_origin`` or
        ``bbox_center``. New files must declare it; readers warn and default
        when it is absent.
    * - ``layout``
      - no
      - ``""``
      - Path to the GDS or OASIS layout file.
    * - ``top_cell``
      - no
      - ``""``
      - Top cell name in the layout, single-cell form.
    * - ``cells``
      - no
      -
      - One or more cell names. ``top_cell`` is the single-cell shorthand;
        writers emit ``top_cell`` for one cell and ``cells`` for several.
    * - ``position``
      - no
      - ``{x: 0, y: 0, z: 0}``
      - 3D position of the component's anchor reference point in x and y, and
        in z a die's seating plane or an interposer's local-frame origin, in
        the canonical frame.
    * - ``rotation``
      - no
      - ``{z: 0}``
      - Rotation about z in degrees.
    * - ``orientation``
      - no
      - ``face_up``
      - Mounting orientation of a die: ``face_up`` or ``flip_chip``.
    * - ``connection``
      - no
      - ``""``
      - Interconnect method id this die mounts on, for example
        ``cupillar_opt1``. Drives per-die z-mounting.
    * - ``dimensions``
      - no
      - ``{width: 0, height: 0, thickness: 0}``
      - Physical size in micrometres.
    * - ``attachment_surface_z``
      - no
      -
      - Interposer only. Z of the die-attachment surface in the
        component-local frame.
    * - ``io_pads``
      - no
      - ``[]``
      - Assembly-level I/O pads, nested under the interposer.
    * - ``array``
      - no
      -
      - Array configuration, ``die_array`` only.
    * - ``device``
      - ``carrier_macro`` only
      -
      - Name of a device in the ``carrier_devices`` of the technology package,
        for example ``cap_cmim``.
    * - ``params``
      - ``carrier_macro`` only
      -
      - Every parameter of the device with its value, ``{}`` for none.
    * - ``metadata``
      - no
      - ``{}``
      - Free-form key/value pairs.

The five component types are the canonical values. The reference reader
requires only a non-empty ``type`` string and does not reject other values, so
a type outside the list loads, but no ADK consumer knows what to do with it.
Not every consumer takes all five: ``chiplet2dbx`` accepts ``die`` and
``interposer`` only and requires exactly one interposer.

A ``carrier_macro`` states ``anchor: bbox_center`` with its ``device`` and
``params``, and its ``position.z`` is 0, since the device is part of the
interposer. The interposer's technology then states ``package_revision``, the
revision of the package the device is from. Section *Format 1.7* of the
specification has all the rules.

Geometry: position, dimensions and anchor
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``position`` places the component's **anchor reference point** in x and y,
and, for a die, its **seating plane** in z, that is, the bottom face of the
placed body; an interposer's ``position.z`` is the origin of its local frame
(:doc:`/formats/03_coordinate_frames`).
The frame is the lower-left corner of the interposer top cell's GDS bounding
box, y-up, micrometres. ``dimensions.thickness`` extends the body upward from
``position.z``.

``anchor`` declares which point that is and how the component's local mesh is
built, and it is independent of ``type``:

- ``gds_origin``: ``position`` is the component's own GDS ``(0, 0)``, wherever
  that origin sits in the artwork, and the mesh is built around it. This is
  what ``gds_to_kicad`` produces, so dies use it.
- ``bbox_center``: ``position`` is the centre of the component's own GDS
  bounding box, and the mesh is centred on it. Interposers use it.

``position`` is the geometric centre only in the ``bbox_center`` case.

The reader must take the anchor from this field, never infer it from the
component type. The full contract, the leak guard, and worked arithmetic for
turning a die-local coordinate into an assembly coordinate are in
:doc:`/formats/03_coordinate_frames`.

orientation
~~~~~~~~~~~

``orientation`` records how a die is mounted. It takes two values, ``face_up``
(the default) and ``flip_chip``, as the coordinate-frame contract defines them,
and writers must emit only those. ``face_down`` is not a value: flip-chip
mounting is written ``flip_chip``. The schema refuses any other value. The
reference readers do not: they carry the value as written and warn on it.

The ADK consumers implement the contract, not the looser reading. Both
``pads_vs_pillars`` and ``chiplet2dbx`` reject ``face_down`` and any unknown
token as a hard error rather than guess; an interactive viewer may keep
rendering but must warn, and must never silently render an unknown token
un-mirrored.

An absent ``orientation`` means ``face_up``. The reference C++ writer
suppresses ``face_up`` on output and emits the key only for non-default
values.

``orientation`` is assembly intent. The geometric effect, an x-mirror of the
die artwork applied before ``rotation.z``, is realised by the writer when it
emits the layout, and by any consumer that has to place die-local coordinates.

connection and per-die z-mounting
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``connection`` names an entry in ``connection_stacks`` (equivalently, in the
interconnect method registry). Z-mounting is per-die:

.. code-block:: text

    z_die = interposer.position.z + mounting_surface + connection.total_height()

so one assembly can mix methods: the specification's worked example, shown in
full :ref:`below <chiplet_complete_example>`, seats its two dies at different
heights over the same interposer, and :ref:`chiplet_z_worked_case` does the
arithmetic. A die with no ``connection``, or one whose ``connection`` does not
resolve, mounts on the interposer's ``attachment_surface_z`` with zero
connection height. A die with an explicit non-zero ``position.z`` keeps that value; the
reader does not recompute it.

The interposer attachment_surface_z
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``attachment_surface_z`` is the newest field in the schema and applies to the
interposer only. It is the z of the die-attachment surface, the BEOL top
through the passivation opening, expressed in the interposer-local frame. It is
the plane dies mount on. :ref:`chiplet_mounting_plane` gives its value for the
IHP IntM4TM2 interposer, the PDK key it comes from in |interposer-repo|, and
what a tool does with a file that seats dies and declares none (validation
rule 17). A file on an IntM4TM2 interposer
must declare exactly the PDK's value (:ref:`plane check
<chiplet_plane_check>`).

The field exists to decouple the mount reference from ``dimensions.thickness``.
Before it existed, ``thickness`` had to double as the mount reference, so it
could not also carry the physical substrate body. With
``attachment_surface_z`` present, ``thickness`` means what it means everywhere
else, the physical z-extent of the body (silicon plus BEOL), and the body
extends **downward** from the attachment surface while dies sit above it.
``thickness`` is never a mount plane: an interposer that seats dies without
``attachment_surface_z`` has none, and nothing stands in for it. An exporter
refuses such a file; a viewer may show the dies on ``thickness`` as a display
guess, with a warning. The plane is not the substrate's maximum z either; see
:ref:`chiplet_passivation_trap`.

io_pads
~~~~~~~

Assembly-level I/O pads, wire-bond pads in practice, are listed under the
interposer component. Each pad is a point in the same canonical frame as
components, so pads do not declare an ``anchor`` of their own.

.. code-block:: yaml

    io_pads:
      - id: J1                 # pad reference
        io_class: wire_bond    # wire_bond, flipped_bump or tsv_bump
        net: VDD               # free-form net name
        position: {x: 100.0, y: 100.0}
        size: {x: 80.0, y: 80.0}
        layer: TopMetal2

``io_class`` is the pad's usage class, how the pad is attached on the die
side, and it is a closed vocabulary: ``wire_bond``, ``flipped_bump`` and
``tsv_bump``. The schema closes it; both reference readers still accept an
unknown string, and a consumer that maps the field onto an enum refuses the
document. It is not the interposer-side pad geometry class, which the
interposer PDK defines.

A usage class allows only some interface types, and the specification makes
the pairing normative:

.. csv-table:: Usage class against interface type
    :file: tables/io_class_interface_types.csv
    :header: "``io_class``", "Allowed ``interfaces[].type``"
    :widths: 30 70
    :class: adk-wide-table

The reference validator refuses an interface whose endpoint pads carry a class
that does not allow its type (validation rule 8 of the specification, see
:ref:`chiplet_validation_rules`). The pads checked are the interposer's
``io_pads`` on the endpoint's ``port_layer``; a die endpoint, which carries no
inline pads, is not checked by this rule. ``size`` is optional, and the
reference C++ writer emits it for every pad.

die_array
~~~~~~~~~

A ``die_array`` component replaces ``position`` with an ``array`` block:

.. code-block:: yaml

    array:
      pattern: grid            # "grid", "linear" or "custom"
      count: {x: 2, y: 2}      # integers >= 1
      pitch: {x: 6000, y: 6000}
      start_position: {x: 25000, y: 15000, z: 1100}

``chiplet2dbx`` rejects ``die_array`` components outright: the geometric export
accepts ``die`` and ``interposer`` only. The 3Dblox mapping specifies unrolling
into individual instances, but no ADK tool implements that today, so unroll the
array in the ``.chiplet`` before exporting.


Optional blocks
---------------

interconnect
~~~~~~~~~~~~

Declares the interconnect axis for the assembly. It is recognised **only when
it carries an** ``adapter``; a block without one is ignored. The optional
``technology`` gives the interconnect a PDK-backed identity with the same shape
as a ``technologies`` entry, and is registered under the adapter id so that it
resolves through the ordinary technology lookup.

.. code-block:: yaml

    interconnect:
      adapter: vendorx_microbump
      technology:
        description: "Chiplet attachment (VendorX Microsystems (DEMO / non-IHP))"
        layer_properties: ${INTERCONNECT_PDK_ROOT}/libs.tech/klayout/tech/interconnect.lyp
        dbu: 0.001

Declaring an adapter here is what turns on the interconnect DRC axis
downstream: the orchestrator forwards it as ``--interconnect-adapter``, and a
design that declares none never silently gains the assembly-global IXN pitch
and spacing checks. See :doc:`/adk/04_ixn_rules`.

interfaces
~~~~~~~~~~

A list of typed die-to-die and bond interfaces. Each entry needs an ``id`` and
a ``type``. The type comes from a closed vocabulary: ``micro_bump``,
``copper_pillar``, ``tsv``, ``wire_bond`` and, from format ``"1.1"``,
``solder_bump``. A file that uses ``solder_bump`` is stamped ``"1.1"``; one
stamped ``"1.0"`` that uses it is refused.

.. code-block:: yaml

    interfaces:
      - id: ucie_link_0
        type: micro_bump
        from: {component: U1, surface: top, port_layer: TopMetal2}
        to:   {component: interposer, surface: top, port_layer: Metal5}
        physical: {pitch: 45.0, diameter: 25.0, height: 24.0}

``from``, ``to`` and ``physical`` are optional. The vocabulary binds writers,
and the schema enforces it. Both reference readers carry a type outside it as
the string the file wrote and report it as a warning rather than refusing the
file; a consumer that cannot act on that type refuses the interface. Each
reader exports the list for that purpose (``KNOWN_INTERFACE_TYPES`` in
Python, ``kKnownInterfaceTypes`` in C++).

netlist
~~~~~~~

An optional assembly netlist, either inline under ``nets`` or by path under
``external_netlist``.

.. code-block:: yaml

    netlist:
      nets:
        - name: VDD
          class: power             # default "signal"
          external: true           # exposed at the assembly boundary
          connections:
            - {component: U1, pin: VDD, layer: TopMetal2}
            - {component: interposer, pin: P12, layer: Metal5}

An otherwise-empty ``netlist`` block is not preserved on write. The netlist is
what lets ``chiplet2dbx`` bind bump rows to nets: without it, bump port and net
columns are emitted as ``-``.

flow
~~~~

An opaque build and flow block. The format leaves its contents entirely
unspecified; readers preserve it verbatim across a load and dump cycle and
re-parse it only if they care. It is the right place to record that a derived
``.3dbx`` export exists and how it was produced.

.. code-block:: yaml

    flow:
      steps:
        - {name: export, tool: kicad}
        - {name: assemble, tool: hyp_to_gds}

_metadata and intermediate files
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A writer that cannot yet produce the canonical frame marks its output as
intermediate. KiCad's GUI export is the case that matters: it does not read the
interposer GDS, so it cannot express positions in the interposer's GDS-bbox
frame.

.. code-block:: yaml

    _metadata:
      frame: pcb-bbox-corner
      finalize_required: true
      finalizer: hyp_to_gds.py --update-chiplet-file

A reader must refuse to load a file whose ``_metadata.finalize_required`` is
``true`` unless intermediate files are explicitly allowed. The reference
libraries implement this as a hard error with a message naming the finalizer;
the Python reader takes ``allow_intermediate=True`` to bypass it, and writing an
intermediate document is always permitted. The finalizer converts positions
into the canonical frame and strips the block, so a canonical ``.chiplet``
carries no ``_metadata``.

A tool can write a source whose links it read from another design. It says so in
``_metadata.taken_from``: its own name, and each file it read with a hash. The
file has ``finalize_required: true`` and names no ``finalizer``, because it is
there to be compared with and not to be built. ``chiplet-cosim links-from-rtl``
writes such a file, and a run uses the hashes to see whether your Verilog has
changed since (:ref:`cosim_links_from_rtl`).

Proposed extensions: cdxml_ref and 3dblox_ref
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Neither field is part of the v1.0 schema. Both are documented so that the
interop hook is well defined, and both are optional and additive: a reader that
does not understand one must ignore it, and its presence never changes
placement, the coordinate frame or z-mounting.

.. code-block:: yaml

    cdxml_ref:
      mpn: "ACME-PHY-0001"               # manufacturer part number
      opn: "ACME-PHY-0001-R"             # ordering part number (optional)
      version: "1.0"                     # part-document version (optional)
      uri: "./parts/acme_phy.cdxml"      # path or URL (optional)
      sha256: "<hex>"                    # content hash (optional)

    3dblox_ref:
      chiplet: "cpu_die"                 # ChipletDef name inside the .3dbv
      uri: "./views/cpu_die.3dbv"        # path or URL (optional)
      sha256: "<hex>"                    # content hash (optional)

At least one of ``mpn`` or ``uri``, respectively ``chiplet`` or ``uri``, should
be present so that the reference resolves. All keys are strings.

``3dblox_ref`` is deliberately component-level only;
:doc:`/formats/08_3dblox_interop` explains why an assembly-level reference is not
proposed.

Today the Python reference reader preserves both fields, because it keeps the
full mapping; the C++ struct reader does not round-trip them. Treat both as
opt-in metadata until first-class support lands.


.. _chiplet_complete_example:

A complete example
------------------

The canonical worked example ships with the specification as
``examples/interposer_demo_design.chiplet``. It is a two-die, mixed-method
assembly on an IHP IntM4TM2 interposer: U1 seats on an IHP Cu pillar stack and
U2 on a non-IHP vendor microbump, so the two dies land at different heights
from the same per-die z-mounting rule. Its numbers mirror the coordinate-frame
contract's worked example. The file is included here as the pinned
specification ships it, without its header comment:

.. literalinclude:: _excerpts/spec_example.yaml
    :language: yaml

Read it in this order:

1. The interposer's ``attachment_surface_z`` fixes the plane dies mount on
   (:ref:`chiplet_mounting_plane`). Its ``dimensions.thickness`` is the
   physical body below that plane and plays no part in seating the dies.
2. Each die's ``connection`` names a stack under ``connection_stacks``, and
   its ``position.z`` is the plane plus the sum of that stack's layer
   ``height`` values. U1 and U2 name different stacks, so they share an
   interposer and an assembly but not a height, which is the point of making
   the rule per-die. :ref:`chiplet_z_worked_case` does the sums.
3. The interposer's ``anchor: bbox_center`` and its ``position`` place its
   bbox centre at half its extent, which is what you expect when the origin is
   that same bbox's lower-left corner.
4. Both dies use ``anchor: gds_origin`` because ``gds_to_kicad`` puts the
   footprint origin at GDS ``(0, 0)``. Their ``position`` is therefore where
   each die's GDS origin lands, not the centre of the die.

The ADK reference design, ``examples/two_die_interposer/`` in |tools-repo|,
is the same topology as actually generated by the flow. Its dimensions and
positions are its own, not the illustrative file's;
:doc:`/flow/08_reference_design` quotes them from the generated file. It also
differs from the illustrative file above in three instructive ways: it carries
every published connection stack whether used or not, it declares the
``interconnect:`` adapter block that, with the ``interposer:`` block both files
carry, drives the DRC run, and its technology paths are written as ``${VAR}``
references so that the file survives being read from a different checkout.

.. tip::

    Two things in a real exported file look like noise and are not.
    Coordinates such as |refdesign-interposer-x|, the reference design's
    interposer ``position.x``, are the honest float result of a bbox halving,
    not sloppy rounding, and the component order is the exporter's
    traversal order, not a meaningful sequence: readers are key driven and order
    independent.



Where to go next
----------------

- :doc:`/formats/03_coordinate_frames` for the normative frame, anchor and
  z-mounting semantics the geometry fields above summarise.
- :doc:`/formats/01_chiplet` for the root structure, the path convention and
  the reference reader and writer libraries.
- :doc:`/formats/08_3dblox_interop` and :doc:`/adk/07_chiplet2dbx` for the
  3Dblox export.
