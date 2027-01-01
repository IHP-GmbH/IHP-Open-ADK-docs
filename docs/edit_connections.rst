Edit the connections on a sheet
===============================

.. include:: /common.inc

You can change how the dies of a ``system.chiplet`` are connected on a
schematic sheet, in KiCad, Xschem or Qucs-S. One command draws the sheet from
the file, you edit it in the tool, and ``packaging-flow edit --sheet`` writes
your changes back into the file. The file stays the source: the sheet is a view
of it.

To draw the connections of a new system, whose file has no links yet, see step 2
of :doc:`from_scratch`.

Which tool
----------

.. list-table::
    :header-rows: 1
    :widths: 25 25 25 25

    * -
      - KiCad
      - Xschem
      - Qucs-S
    * - In the ADK-Tools image
      - yes
      - yes
      - no, install it yourself
    * - Reading the sheet back
      - one command
      - two commands
      - two commands
    * - Devices on the interposer
      - no sheet for such a file in this release
      - shown
      - no sheet for such a file in this release
    * - Values of those devices
      - not on the sheet
      - can be changed
      - not on the sheet
    * - Net names (letters, digits, ``_ . + -`` and an index such as ``[0]`` after the first character)
      - all of these
      - no dot at the start or the end, and none in a name with an index
      - not ``gnd`` in lowercase, and not ``_net`` with a number
    * - The sheet itself in a run
      - yes, when the file names it (see `Read it back`_)
      - For a run, use KiCad. The run takes your connections from
        ``system.chiplet``, but cannot use this sheet
        (:ref:`release_known_issues`).
      - For a run, use KiCad, as for Xschem.

Before you start
----------------

Commit ``system.chiplet``, or keep a copy of it in the same folder. The first sheet you read back
can rewrite lines you did not touch: a ``buses`` row becomes one ``links`` row
per wire. The nets stay the same, but undoing the edit on the sheet does not
bring the short row back.

A sheet cannot be drawn while the file lists a port under ``alone``, the ports
whose pads each get a net of their own. Move the port to ``open``, the ports
without a net, first. There is also no sheet yet for a file with a device on
the interposer that is connected to a net. Change the connections of such a
file in the file itself.

The commands on this page run in the ADK-Tools container
(:doc:`/install/01_container`).

Draw the sheet
--------------

**KiCad.**

.. code-block:: bash

    packaging-flow sheet system.chiplet

This writes a KiCad project into a folder beside the file, named after it:
``system/system.kicad_pro``. Open that project. The command never replaces
another sheet: when the folder already holds one, it says what to do.

**Xschem.** The new folder must lie outside the folder of ``system.chiplet``:

.. code-block:: bash

    chiplet-cosim sheet-export --tool xschem system.chiplet --out-dir ../my-sheet
    chiplet-cosim sheet-open --tool xschem ../my-sheet

For a file with devices on the interposer, add
``--package $INTERPOSER_PDK_ROOT`` to ``sheet-export``.

**Qucs-S.** The image does not hold Qucs-S. Install it, and either put
``qucs-s`` on the ``PATH`` or name it with ``--qucs-s`` when you open the sheet
or read it back. The commands are those of Xschem with ``--tool qucs-s``. We
tried them with Qucs-S 25.2.0.

``sheet-open`` needs a screen. Without one it says so, and you can open
``top.sch`` from the sheet's folder yourself. To find out whether a tool can
read sheets back on your computer, run
``chiplet-cosim sheet-tool-check --tool xschem``, or the same with ``qucs-s``.

Edit it
-------

The sheet has one symbol per die and one ``EXT_PAD`` symbol per pin that leaves
the interposer. Pins with the same label are connected. A pin with neither a
label nor a no-connect marker is one the file does not connect yet.

**Signals.** Change a label to rename a net or to move a pin to another net.
Give every pin of the net the new name. A signal joins two die pins; a net over
more of them has to be a rail. Write one net per label: a range or a
list, such as ``TX[1:0]`` or ``TX0,TX1``, is refused. To leave a pin open, put
a no-connect marker on it.

**Rails in KiCad.** A rail is a supply or a ground net. A pin on a rail has a power symbol in place of a label:
``GND`` for a ground, ``SUPPLY`` for a supply. Its ``Value`` is the rail's name,
and the ``Volts`` field of ``SUPPLY`` is the voltage, a plain number above
zero. Change every symbol of the rail alike; with only one changed, the sheet
is refused.

**Rails in Xschem and Qucs-S.** The pins have labels as signals do. One
``chiplet_rail`` symbol per rail holds its class, ``ground`` or ``power``, and
its voltage. When you rename a rail, change its label at that symbol too.

**Devices, in Xschem only.** You can change their values, but you cannot add or
remove a device on the sheet. Lengths are in metres there, so 7 um is
``7.0e-6``.

Do not edit the die symbols: their pins come from the die's folder. Leave the
line with ``sheet-digest`` as it is. It says which state of the file the sheet
was drawn from.

In Xschem and Qucs-S, do not write simulation results into the sheet's folder:
the next ``sheet-open`` or ``sheet-import`` then refuses it.

A run you have already made does not change. The edited file needs a new run,
and :ref:`tools/10_packaging_flow:Checkpoints and signatures` says which
signatures it can keep.

Read it back
------------

**Xschem and Qucs-S** need one step first, which turns the sheet into a
connections file:

.. code-block:: bash

    chiplet-cosim sheet-import --tool xschem ../my-sheet --out-dir ../my-connections-1

Give a new ``--out-dir`` each time. An existing connections file is never
overwritten, so with the old folder the command is refused, and the next step
would read your earlier edit again. In the next step, use
``../my-connections-1/connectivity.json`` in place of the KiCad sheet.

**Look first.** With ``--list``, nothing is written:

.. code-block:: bash

    packaging-flow edit system.chiplet --sheet system/system.kicad_sch --list

The list names each net and each setting that would change. A renamed net is
one line ``removed`` and one line ``added``, with the same pins. The command
exits with 33, which only says that it made the list and wrote nothing.

If you remove a rail, the limits that the file has for it go too. In the list, a
wire width or a current is on a line that starts with ``dropped``, and a voltage
drop limit is in a note. A rail that you only rename keeps its limits.

A new or renamed rail also has a line for its class and its voltage, and a new
die one for its attachment method and its thickness. When the sheet gives an
edge to an external pin that had none yet, a note says so.

If the list shows no change although you made one, there are two usual causes.
You did not save the sheet, or, in Xschem and Qucs-S, you gave the folder of an
older connections file.

**Then write.** The first lines of the list give a hash. Give it in place of
``--list``. The command writes only if the sheet and the file are still as they
were listed:

.. code-block:: bash

    packaging-flow edit system.chiplet --sheet system/system.kicad_sch --base-sha256 <hash>

The command prints the changed lines of the file and ends with ``wrote``. To
compare the nets with your copy, run
``packaging-flow compare-nets system.chiplet <copy>``: it names each net that
differs. It refuses a file whose dies are not placed yet. For such a file, use the
list above.

After a KiCad sheet, the command also keeps ``system.connectivity.json`` beside
the file and may warn that the run draws its board without this sheet. To have
the run use the sheet, add this line under ``flow.packaging_flow`` in
``system.chiplet``:

.. code-block:: yaml

    sheet: {form: system.connectivity.json}

The example ``typical_03_from_schematic`` (:doc:`examples`) has this line. A
file with this line refuses an Xschem or Qucs-S sheet. Remove the line first
if you change the tool.

You can go on editing the same sheet and read it back again.

Go back
-------

Put your copy of ``system.chiplet`` back, or the committed version. The sheet
you edited then no longer matches the file, and the next ``edit --sheet``
refuses it, as the next section describes. Go on with the fresh sheet it names.

If you only want to undo one change and do not mind the longer rows, undo it on
the sheet and read the sheet back.

When the file has changed since
-------------------------------

If ``system.chiplet`` changed after the sheet was drawn, ``edit --sheet``
refuses the sheet and lists what differs. It exits with 31, which means that
the sheet was refused. Nothing is written to the file. A fresh sheet, drawn from
the file as it is now, is put in a new folder beside the old one, and the
message names it. Make your changes there and read that sheet back.

If the old sheet is what you want, give ``--take-sheet`` in place of
``--sheet``, and leave ``--list`` out:

.. code-block:: bash

    packaging-flow edit system.chiplet --take-sheet system/system.kicad_sch

The dies, connections and rails that were changed in the file since then are
replaced by what the sheet says. This first call only shows them and exits with
33. The same command with the ``--base-sha256`` it names writes them.

A sheet from someone else
-------------------------

A sheet folder can hold commands that run when Xschem opens it. So
``sheet-open`` and ``sheet-import`` accept only a folder that ``sheet-export``
wrote on this computer, with no file changed but ``top.sch``. For a sheet from
someone else, ask for their ``system.chiplet`` and draw the sheet yourself. If
you know who made the folder and trust it, ``sheet-import --trust-folder``
skips this check; commands in the folder can then run. A folder with an edited
die symbol or an added file is refused all the same.

Next
----

Go on with ``validate`` and a new run, from step 3 of :doc:`from_scratch`. If you
simulate the dies together in Verilog, compare the new links with that simulation
first (:ref:`cosim_links_from_rtl`). How
the commands recognise a sheet and what a connections file holds is on
:doc:`/formats/10_sheet_connections`.
