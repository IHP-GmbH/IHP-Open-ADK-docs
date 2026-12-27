chiplet-cosim
=============

.. include:: /common.inc
.. include:: /tools/_staged_engines.inc

``chiplet-cosim`` simulates several dies together, as the system file connects
them, to show that the assembly behaves as intended before anything is built.
It reads the ``.chiplet`` document and each die's RTL or the gate-level netlist
its flow wrote, generates the Verilog top that wires them, runs the system
under cocotb with Icarus Verilog, and writes one ``cosim-verdict`` record that
says what passed and what was not checked. When a die is a SPICE netlist,
ngspice runs the whole system with the Verilog inside it.

It is for designers who want a functional check across die boundaries, and for
flows that want that check recorded beside their other results. It is a
checker, not a producer: it never writes a model, never edits the document and
never blocks the flow whose output it reads.

chiplet-cosim |chiplet-cosim-version| ships in the ADK-Tools image as the
``chiplet-cosim`` command, staged as ``/opt/adk-tools/staging/chiplet-cosim``.
It is licensed GPL-3.0-or-later; a few copied fixtures and two modules keep
Apache-2.0, and ``docs/LICENSING.md`` in the staged tree lists them.

.. warning::
   chiplet-cosim is a |current-status| at alpha maturity: its commands and
   record versions may change between versions. A verdict covers the
   simulated behaviour of the views it read and nothing else. Each record
   lists what it does not claim: timing, LVS, supply hookup, interposer
   electrical behaviour, and for mixed-signal runs device accuracy and
   corners.

.. _cosim_what_runs:

What you can simulate
---------------------

- **RTL** simulation works.
- **Gate-level** simulation with ``cosim run`` works with the sg13g2 standard
  cells, alone or together with the gf180mcu 7t5v0 standard cells. The only
  flip-flops it accepts are ``sg13g2_dfrbpq_1`` and
  ``gf180mcu_fd_sc_mcu7t5v0__dffsnq_1``; a netlist with another flip-flop, a
  latch or a clock gate ends as inconclusive.
- **Mixed** simulation, of Verilog dies together with SPICE dies, works from a
  ``cosim.yaml`` that you write. :doc:`/tools/14_mixed_simulation` has a whole
  example, every key of the file, and how to write the test.

From a packaging-flow run
-------------------------

To co-simulate a finished :doc:`/tools/10_packaging_flow` run, point it at the
run's folder that holds ``manifest.json`` (``runs/<stamp>/run`` in
packaging-flow's layout) and at a view store: an absolute path to a folder with
one eda-views record per die, named by the die's layout sha256.

.. code-block:: bash

    chiplet-cosim select <run> --view-store <store>
    chiplet-cosim from-run <run> --output <new folder> --view-store <store>

``select`` says whether the run's dies form a case it can simulate, without
running anything. ``from-run`` copies what it needs out of the run, checks
every copy against the run's manifest, simulates, and prints one ``VERDICT``
line; the record lands in the output folder.

From your own case description
------------------------------

To simulate from a case description of your own, a ``cosim.yaml``, check it and
run it:

.. code-block:: bash

    chiplet-cosim validate <cosim.yaml> --document <system.chiplet>
    chiplet-cosim run <cosim.yaml> --document <system.chiplet> --work <folder>

``validate`` writes nothing. ``run`` works on a copy of the case's folder, in a
new folder under the one ``--work`` names, and prints one ``VERDICT`` line, or
``LOCK refused`` and the reason when it does not accept the files. It exits 0
when the tests pass and 1 when one finds the design wrong. Any other code means
that there is no verdict.

For an RTL or gate config, ``chiplet-cosim validate`` can accept a wrong
connection between the dies. ``chiplet-cosim run`` finds most of them before
any test runs (:ref:`release_known_issues`).

``chiplet-cosim --help`` lists the other commands, among them drawing the dies
as an Xschem sheet and reading an edited sheet back. To edit a system's
connections in Xschem or Qucs-S, see :doc:`/edit_connections`.

Simulators and models
---------------------

The simulators come from a Nix devshell named by ``COSIM_DEVSHELL``, a store
path that a case's lock pins: Icarus Verilog and ``vvp``, and cocotb. The image
sets ``COSIM_DEVSHELL`` to ``/opt/adk-tools/cosim-devshell``, a link to that
store path; none of the devshell is on ``PATH``, and chiplet-cosim starts it
itself.

A mixed run does not read ``COSIM_DEVSHELL``. It takes ngspice, Icarus Verilog
and the Python with cocotb from variables of their own, which the image sets
too; :ref:`the mixed simulation page <cosim_mixed_variables>` lists them.

The PDK models are read under ``PDK_ROOT``: an ``ihp-sg13g2`` models entry
resolves to ``$PDK_ROOT/ihp-sg13g2``. A ``gf180mcuD`` models entry reads its
root from ``COSIM_GF180_ROOT`` and from nothing else. The image sets both.

Further reference
-----------------

The ADK-Tools image holds the engine's own notes in
``/opt/adk-tools/staging/chiplet-cosim/docs/``: ``usage.md`` for the common
paths through the commands, ``commands.md`` for every command and argument,
``reference.md`` for what each command does in detail, its exits and the
verdict record's contract, ``cosim-setup.md`` for drawing a mixed case on a
sheet, and ``cosim-readings.md`` for how each result is to be read.
