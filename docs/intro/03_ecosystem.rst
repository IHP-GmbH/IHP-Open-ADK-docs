The ecosystem
=============

.. include:: /common.inc

The IHP Open ADK is one repository in a set that together forms a flow for 2.5D
heterogeneous integration. This page names each repository, says what it
owns, and shows how they fit together. The rule of thumb is that each repository
owns exactly one contract, and nothing owns two.

The repositories
----------------

.. list-table::
    :header-rows: 1
    :widths: 26 16 58

    * - Repository
      - License
      - Owns
    * - |adk-repo|
      - Apache-2.0
      - The assembly rules, the adapter contract, the DRU generator, the 3Dblox
        exporter and the manifest-level checks. This site's primary subject.
    * - |spec-repo|
      - Apache-2.0
      - The ``.chiplet`` format specification, the coordinate-frame contract,
        the JSON Schemas and the reference readers.
    * - |interposer-repo|
      - Apache-2.0, parts GPL-3.0 and MIT
      - The IntM4TM2 interposer technology: layers, KLayout technology, its own
        fabrication DRC and LVS decks, the device cells, the Cu-pillar
        structures and the files the router reads.
    * - |interconnect-repo|
      - Apache-2.0
      - The attachment method registry: Cu pillars, solder bumps, microbumps,
        with their parameters and 3D bodies.
    * - |kicad-repo|
      - GPL-3.0-or-later
      - The KiCad fork hardened for sub-micrometre layout and carrying the
        semiconductor exports.
    * - |plugin-repo|
      - GPL-3.0-or-later
      - The pcbnew export plugin, the flow orchestrator, and the HyperLynx to
        GDS converter.
    * - |gds2kicad-repo|
      - GPL-3.0-or-later
      - Conversion of die GDS into KiCad footprints, symbols and pin lists.
    * - |studio-repo|
      - GPL-3.0-or-later
      - The 3D assembly viewer and ``.chiplet`` editor.
    * - packaging-flow
      - GPL-3.0-or-later
      - The flow run: from one ``system.chiplet`` through die admission,
        placement, routing, GDS, DRC and assembly LVS to a verdict, with a
        signature at each checkpoint. See :doc:`/tools/10_packaging_flow`.
    * - interposer-pnr
      - GPL-3.0-or-later
      - Placement, bumps and interposer routing as a draft KiCad board, a
        proof of concept, and the routing-technology descriptor contract. See
        :doc:`/tools/11_interposer_pnr`.
    * - chiplet-die-flow
      - GPL-3.0-or-later
      - One die build with LibreLane, handed over as a ready die with its die
        contract, through the ``chiplet-die-flow`` command. See
        :doc:`/tools/12_chiplet_flow`.
    * - assembly-lvs
      - GPL-3.0-or-later
      - Connectivity of a placed assembly against its declared nets. See
        :doc:`/tools/09_assembly_lvs`.
    * - chiplet-cosim
      - GPL-3.0-or-later
      - Co-simulation of the dies as the system file connects them, under
        cocotb with Icarus Verilog, or with ngspice when a die is a SPICE
        netlist, with one verdict record per run. See
        :doc:`/tools/13_chiplet_cosim`.
    * - |tools-repo|
      - GPL-3.0-or-later; the record schemas under ``formats/`` and most CI
        and Nix helpers Apache-2.0
      - The container that pins and builds the tools above, plus the
        reference design. It also stages the reference reader of the
        ``.chiplet`` specification that the flow tools read with.

The rows without a link are the flow engines, whose repositories are not
public yet. ADK-Tools stages them into the image at the commits that
``staging.pin`` in ADK-Tools names, as "Staged sources and Nix packages" on
:doc:`/tools/07_adk_tools_image` describes.

For those rows the license column gives the tree's primary license. A staged
tree can also carry files under another license, such as Apache-2.0 format
schemas, vendored upstream copies and test fixtures, and ``NOTICE.md`` in
ADK-Tools names each one.

The base process PDK, |pdk-repo|, sits underneath all of this and is documented
separately at https://ihp-open-pdk-docs.readthedocs.io.

.. note::
   The pinned revision of each submodule repository, as documented by this
   site, is in the version matrix on :doc:`/tools/07_adk_tools_image`. That
   table is generated from the submodules this documentation is built against,
   so it always describes the code these pages actually describe. The staged
   flow tools are not submodules: ADK-Tools pins each of them by commit in its
   ``staging.pin``, and :ref:`staged_engines` on the same page lists those
   commits with the version each one carries.

How they connect
----------------

.. figure:: /_figures/ecosystem.*
    :align: center
    :alt: The repositories in one frame, ADK-Tools, sorted by what they are for: describe, run, build, check, draw and look, and the three kits. Below them the open tools in the image. Outside the frame Qucs-S and the field solvers.
    :width: 80%

    The repositories by what they are for, and the open tools they use. All
    but the two boxes at the bottom are in the image of ADK-Tools.

The same set in data-flow terms, following the files rather than the tools:

.. figure:: /_figures/ecosystem_dataflow.*
    :align: center
    :alt: Two ways side by side. On the left the run of packaging-flow, from system.chiplet and the ready dies through placing, routing, export and the checks to the verdict, with its checkpoints. On the right the work by hand in KiCad, from the die GDS to Chiplet Studio. Both use the Chiplets-KiCad-Plugin.
    :width: 90%

    Which file goes where. A run does the steps on the left and stops at each
    checkpoint for your signature. By hand you work in KiCad, on the right.

Two artefacts hold this together.

The ``.chiplet`` file is the **pivot format**. It records where every component
sits in one shared frame, how each die is mounted in z, its orientation, and
which artwork it refers to. Every tool downstream of layout writes it, reads
it or takes its flags from it, and it remains the authoritative placement
source even when a derived view, such as a 3Dblox assembly, is exported from
it.

The ``.lyp`` layer property files are the **shared layer source of truth**. The
interposer PDK owns them, and the converter, the layout tool and the viewer all
read the same files rather than each carrying its own layer table.

Who owns which rules
--------------------

.. list-table::
    :header-rows: 1
    :widths: 30 70

    * - Rule kind
      - Owner
    * - Can this metal shape be fabricated on this process
      - The relevant PDK. The ADK never touches these.
    * - Can these vias and pads be built on the interposer
      - The interposer PDK.
    * - Is this bump pitch achievable by this attachment method
      - The interconnect PDK provides the numbers, the ADK's IXN rules apply
        them to the assembly.
    * - May this die sit here, at this spacing
      - The ADK's ASM rules.
    * - Do the pads of this die land on the pillars actually drawn
      - The ADK's manifest-level check.

Finding your dependencies
-------------------------

Every tool locates the others through one shared discovery chain rather than
fixed relative paths, and the container sets the roots for you.
:doc:`/install/03_environment` has the full table.

Licensing in practice
---------------------

The ADK, the format specification and both PDKs are Apache-2.0, so a rule deck,
an adapter or a reader can be reused with minimal obligation. Three folders of
Python code in the interposer PDK are GPL-3.0 or MIT, among them the callbacks
of its device cells. The tools built on
KiCad and KLayout are GPL, as their upstreams require, and so are the flow
engines in the table above, apart from the files ``NOTICE.md`` lists.

The container image is a mere aggregation of independently licensed components.
Each keeps its own license, and ``NOTICE.md`` in the ADK-Tools repository
carries the per-component breakdown together with the corresponding-source
obligation that applies if you redistribute the image.
