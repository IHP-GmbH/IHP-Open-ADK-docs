Move the dies in VS Code
========================

.. include:: /common.inc

The floorplan is a tab of the ADK's VS Code extension. It draws the interposer
of a ``system.chiplet``, the dies on it and their pads, before any run. You move
and turn the dies there, and one press writes their new positions into the
file. The file stays the source: the floorplan is a view of it.

.. warning::
    The floorplan is part of the |current-status|.

What you need
-------------

- VS Code 1.98 or later on your computer, Docker, and an ADK-Tools clone with
  its image (:doc:`/install/00_release`).
- The extension of the same release, a ``.vsix`` file. You build it from the
  ``vscode/`` folder of packaging-flow with ``scripts/build-vsix.sh``.
  packaging-flow is not public yet.
- A folder below your work directory (``ADK_WORK``) that holds the
  ``system.chiplet`` and its dies. A worked example copied to your work
  directory is such a folder (:doc:`examples`).
- A size for the interposer and a position for each die in the file. When they
  are missing, run ``packaging-flow place system.chiplet`` in the container
  first. A die without a position is not drawn, and the tab says so.

Open the floorplan
------------------

1. On your computer, open the folder with ``adk-vscode``. It installs the
   extension and writes the settings the flow's tasks need:

   .. code-block:: bash

      "$ADK_TOOLS_ROOT/bin/adk-vscode" --lock <release-lock.json> --vsix <file.vsix> <folder>

   ``release-lock.json`` is in the adk-examples checkout. Later you can leave
   ``--vsix`` out. :doc:`/install/01_container` describes the command.
2. VS Code asks whether you trust the folder. The tasks run only in a folder you
   trust.
3. In the activity bar on the left, open **Runs**.
4. Right-click your design and choose **Open the floorplan**.

A folder set up with v2026.12 or earlier does not have the tasks the floorplan needs. Move
its ``.vscode/tasks.json`` away and run ``adk-vscode`` again.

Move and turn a die
-------------------

.. list-table::
    :header-rows: 1
    :widths: 34 33 33

    * - To
      - Mouse
      - Keyboard
    * - select a die
      - click
      - Tab to the die, then Space
    * - select several dies
      - Shift and click
      - Shift and Space
    * - move the selected dies
      - drag
      - arrow keys; with Shift, ten steps at once
    * - turn the selected dies by 90 degrees
      - **Turn 90°**
      - R
    * - write the new positions
      - **Write changes**
      - Enter
    * - drop the moves
      - **Put back**
      - Esc

Until you write, a move is only on the screen. A moved die has a dashed outline,
and the tab counts the moves that wait. Closing the tab drops them.

You can turn a die by 90, 180 or 270 degrees, also when the file names a profile
for the external pads (``system.external``).

**Write changes** writes all waiting moves in one step, or none. The moves are
checked first and refused when:

- two dies overlap or lie closer together than the assembly rules allow;
- a die lies outside the interposer, or too close to an edge that needs room for
  the external pads;
- a die would cover a device on the interposer.

After a refusal the dies go back to where the file has them, and the tab shows
the reason. After a write, the interposer has the same size and the connections
are the same. An external pin that had no edge yet can get one in the same
write.

Then start a new run. A run that exists keeps the positions it was made with.
Moving or turning a die also moves the wires. If the metal fill then misses a
density rule, the run stops at ``gds`` and says what to change: smaller widths in
``fill_keepout``, or another place for a die.

If the file changes while moves wait, for example because you edit it by hand, a
die that changed in the file loses its waiting move. The tab says so, and the
other moves stay.

Grid
----

The centre of a moved die goes to a grid of 1 um. To change the step, set
``adkPackaging.floorplanGrid`` in the VS Code settings, in um. The step has to be
a multiple of the manufacturing grid of the interposer. A die whose width or
height is an odd number of nanometres cannot be moved here. Write its position
into the file instead.

What the floorplan does not do
------------------------------

- It draws no connections, no wires and no external pads.
- It shows the devices on the interposer, but does not move them.
- It does not add or remove a die, and does not change the size of the
  interposer.

Without VS Code
---------------

The tab runs the same command you can type in the container:

.. code-block:: bash

    packaging-flow edit system.chiplet --move U1=1000,2490

In the example ``two_die_echo_shifted_gf180`` this moves ``U1`` down by 10 um.
The numbers are the centre of the die in um, measured from the lower left corner
of the interposer. A third number is the turn in degrees.
:ref:`tools/10_packaging_flow:From an editor` lists the tasks VS Code runs.

If something does not work
--------------------------

The tab gives no interposer size and draws nothing
    The file has no ``size`` under ``system.carrier``. Run ``packaging-flow
    place`` on it, or write the size yourself.
Nothing starts and the tab names a file
    A file in VS Code is not saved. Save it or undo the change. A write needs a
    new press after that.
The dies cannot be moved
    A write is still running, or the grid setting is not valid. The tab says
    which.
The tab says it is not certain whether the file was written
    Check that each die is where you put it, and move it again if not. The
    terminal of the task says what happened.
