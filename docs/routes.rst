Choose a route
==============

.. include:: /common.inc

There are two routes from die layouts to a checked assembly. They differ in
who draws the interposer: the engine, from a description of the system, or
you, by hand.

The packaging-flow run
----------------------

You describe the system: which dies, how their pins connect, the rails, the
pins that leave the carrier, and the carrier technology. The run places the
dies, routes the interposer, builds the layout and checks it, and halts at
up to four checkpoints where you review and sign. A change is a new run.

You describe the system in one of two ways:

- Write the system file yourself. :doc:`from_scratch` follows this way, step
  by step.
- Draw the system on a KiCad schematic sheet, and ``packaging-flow edit
  --sheet`` reads the sheet into the system file. The third typical
  application, ``typical_03_from_schematic`` (:doc:`examples`), starts this
  way.

To change the connections of a system file you already have, on a KiCad, Xschem
or Qucs-S sheet, see :doc:`edit_connections`. To move its dies with the mouse, see
:doc:`floorplan`.

From the system file on, both ways run the same. You drive the run from a
shell, or from VS Code (:ref:`tools/10_packaging_flow:From an editor`).

This route fits when you want the engine to place and route, and a verdict
with a signature at each checkpoint. A run also checks the placed assembly's
connectivity with assembly LVS (:doc:`/tools/09_assembly_lvs`). Automated 2.5D
place and route is a proof of concept: the placement and route a run draws are
a geometric draft that its checks and your review judge. packaging-flow and the
worked examples are not public yet, so a public reader can read this route but
not yet run it.

The board route
---------------

You lay out the interposer yourself in the KiCad fork: the dies as
footprints, the routing by hand, checked against the assembly rules while you
draw. The board is then exported, converted to the interposer and complete
GDS, and checked by the ADK rule decks. :doc:`/flow/01_overview` maps the
route stage by stage.

This route fits when you want to draw the interposer yourself and run each
step when you choose. Its stages do not call assembly LVS.
