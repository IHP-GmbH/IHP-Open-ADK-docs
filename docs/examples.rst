Examples
========

.. include:: /common.inc

The worked examples are a repository of their own, adk-examples. Each example
is a folder with a ``system.chiplet`` that describes the system, the files it
reads, and in most cases a ``README.md`` that you follow from top to bottom. The
first blocks start the container and copy the example into your work directory.
All examples of a checkout run in the one image its ``release-lock.json``
names. :doc:`/install/00_release` gets you that image. The repository is not
public yet.

Each example answers one question. Start with the first one.

.. list-table:: Where to start
    :header-rows: 1
    :widths: 55 45

    * - Your question
      - Example
    * - What is the shortest way to a checked layout?
      - ``typical_01_two_die_minimal``
    * - Do my two dies understand each other?
      - ``mixed_01_verilog_and_spice``
    * - How wide must the supply wires be?
      - ``typical_02_die_with_power``
    * - Can I start from a schematic?
      - ``typical_03_from_schematic``
    * - Can I use dies from somebody else?
      - ``typical_04_pll_and_processor``
    * - My analog block is ready and its neighbour is not. What now?
      - ``typical_05_comparator``
    * - What do I review at each checkpoint?
      - ``two_die_echo_shifted_gf180``
    * - I have the RTL of one die. Can the run build it?
      - ``driver_from_rtl_echo_gf180``

To work from VS Code, open the page ``AUTOMATION.md`` of one of the last two.

What a run does
---------------

A layout example is only input for the engines. packaging-flow reads the system
file and drives the run. It calls the other engines along the way, among them
chiplet-die-flow when a die is built from its RTL, interposer-pnr to place the
dies and route the interposer, and assembly-lvs to check the assembled
connections. The run stops at four checkpoints (the dies, the interposer, the
assembly and the external interface) until you sign each one. After the last
signature it writes the verdict.

Most READMEs open with a table that says what the example claims before you run
it: the command, what holds when it passes, how long it takes, and what it does
not claim. When a run disagrees with what a block expects, the block prints
STOP, and you go no further.

.. note::
    The examples are part of the |current-status|. Nobody has yet followed the
    two ``AUTOMATION.md`` pages step by step in VS Code. The results they expect
    come from a run in the container shell. No die here
    is qualified. A verdict covers only the checks that ran. No assembly here has
    been fabricated, and no verdict is a sign-off for fabrication. Run times
    come from one computer and are a guide only.

Typical applications
--------------------

Small systems, each with one new thing, the way a data sheet shows a part in
its typical circuit. Each folder also has a one-page summary, ``SHEET.md``, with
a block diagram or the schematic. A pad frame is a die with pads and no circuit.
It stands in for a die that is not designed yet.

.. list-table::
    :header-rows: 1
    :widths: 36 64

    * - Folder
      - What it shows
    * - ``typical_01_two_die_minimal``
      - Two pad frames, four signals between them and two supply rails. The
        flow chooses the size of the interposer and the place of the dies.
    * - ``typical_02_die_with_power``
      - A designed die and a pad frame. Each rail states its current. The run
        sizes the wires of the rail from it and checks how much voltage they
        lose.
    * - ``typical_03_from_schematic``
      - The system of the first one, drawn on a KiCad sheet and read into the
        system file.
    * - ``typical_04_pll_and_processor``
      - Two dies built elsewhere, a PLL on ihp-sg13g2 and a processor on
        ihp-sg13cmos5l, 2500 um apart. Each die keeps supplies of its own, six
        rails in all.
    * - ``typical_05_comparator``
      - An analog die, built around a published comparator, beside a pad frame.
        The run connects the comparator and does not simulate it.

The DRIVER and ECHO link
------------------------

A larger system in two technologies: a DRIVER die on IHP SG13G2 with a level
shifter on every lane, and an ECHO die on GF180MCU at 3.3 V, joined by 22 lanes
and three rails. All folders below use it. The run does not simulate the two
dies.

.. list-table::
    :header-rows: 1
    :widths: 36 64

    * - Folder
      - What it shows
    * - ``two_die_echo_shifted_gf180``
      - Both dies ready, from the system file to the verdict.
    * - ``driver_from_rtl_echo_gf180``
      - The same link, with the DRIVER built from its RTL in the run.
    * - ``two_die_echo_shifted_gf180_start``
      - The start of the workshop: a KiCad sheet with the dies placed on it and
        no lane drawn. It has no README; the workshop pages use it.
    * - ``two_die_echo_shifted_gf180_start_reference``
      - The same sheet with every lane drawn, run through all four checkpoints.
        A script signs here in place of a person.
    * - ``two_die_echo_shifted_gf180_classic``
      - The drawn sheet with the interposer size and the die positions left
        open. It has no README. The run can stop at the metal fill with the
        positions the flow chooses; the known issues in
        :doc:`/install/00_release` give the values to set.

Simulation of two dies
----------------------

``mixed_01_verilog_and_spice`` simulates a die written in Verilog together with a
die written as a SPICE circuit, with the wire between them, and ends in a
verdict. You then put a fault into the Verilog and see the verdict change. It has
no layout and nothing to sign. :doc:`/tools/14_mixed_simulation` describes the
files it uses.

Pages in an example folder
--------------------------

- ``README.md``: the run from the container shell, block by block. Each block is
  also a script under ``scripts/``.
- ``SHEET.md``, in the typical applications: the example on one page.
- ``AUTOMATION.md``, in ``two_die_echo_shifted_gf180`` and
  ``driver_from_rtl_echo_gf180``: the run from VS Code, one task per step,
  signed from the form the run's map opens.
- ``INSPECTION.md``, in ``two_die_echo_shifted_gf180``: a signed run, opened and
  followed net by net through the schematic, the system and assembly files, the
  board and the interposer GDS.

The pages of the three-day workshop are in the ``workshop/`` folder of
adk-examples, starting at its ``README.md``. They belong
to release v2026.11.3: use them from the branch ``workshop-v2026.11.3``. On
``main`` the workshop's ``run.sh`` stops, because the release lock there names a
newer image.
