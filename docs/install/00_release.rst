The preview release
===================

.. include:: /common.inc
.. include:: /install/_release_tag.inc
.. include:: /_blocks/typical_01_two_die_minimal/values.inc

.. warning::
    packaging-flow, interposer-pnr, assembly-lvs, chiplet-die-flow,
    chiplet-cosim and the worked examples (adk-examples) are not public
    yet. The image build stages the first five and reads die records from
    the examples, so a public reader cannot build the full image until
    they are.

    .. include:: /install/_image_build_stops.inc

The preview release is three things that move together: an ADK-Tools release
tag, the image you build from it, and an adk-examples checkout.
No image is published: you build the one you run, and it gets an ID of its
own. The checkout's ``release-lock.json`` names the reference image the
examples were checked on and the pin set that image was built from.
``run.sh --examples`` holds your image to that pin set: an image built from
the same pins runs, with one note naming both IDs, and any other image is
refused before a container starts.

This page gets you that image and the host pieces the examples need. Each
example's README then starts from its first block, which calls ``run.sh``.
:doc:`/examples` lists the examples.

.. note::
    The release is a preview. :doc:`/examples` says what is not verified.

What you need
-------------

- **Docker**, with the daemon running and your user able to talk to it.
  The image carries every tool a run uses (OpenROAD, LibreLane and its Python,
  the SG13G2 PDK, the co-simulation engines and the waveform viewers), so
  running it needs only the pieces in this list.
- **Nix**, for the build. ``build.sh`` copies OpenROAD, LibreLane, the SG13G2
  PDK and the simulation engines and viewers from the host's Nix store into the
  image's own, so they have to be in that store before the build. Running the
  image you built needs no Nix.
- **git**, for the checkouts, and **python3**, which the build scripts use.
- **The sources the build stages.** Besides the ADK-Tools clone and its
  submodules, the build needs a checkout of each sibling repository that
  ADK-Tools' ``staging.pin`` lists, holding the commit it pins and any extra
  commit it names for that tree, beside the clone.
- **The adk-examples checkout.** Its ``die-views/`` folder holds the die
  records the build stages into the image. Its ``release-lock.json`` is the
  lock the examples run under.
- **A display** for the reviews the examples ask for. ``run.sh`` takes
  ``DISPLAY`` or a ThinLinc session; ``ADK_DISPLAY=:N`` names another.
- **Memory and cores.** Each example states what it needs before it starts a
  container and checks it in its first block.
- **Disk and time.** The first build takes about an hour, and later builds
  reuse its cache. :doc:`/install/01_container` says what the build does.

1. The checkouts
----------------

Keep both checkouts outside your work directory (``ADK_WORK``,
``~/adk-work`` by default), which the container can write: ``run.sh`` refuses
to start when ``ADK_WORK`` holds its clone or lies inside it. The ADK-Tools
clone is at the release tag |release-tag|. The die records in the adk-examples
checkout's ``die-views/`` folder have to match ADK-Tools' ``die-views.sha256``
at that tag. The sibling checkouts sit beside the
clone, or in the directory ``STAGE_SIBLINGS`` names.

.. literalinclude:: /install/_recipe/clone.sh
    :language: bash

The two ``--check`` calls write nothing. ``stage-sources.sh --check`` finds
each sibling checkout and the commit ``staging.pin`` pins in it;
``stage-die-views.sh --check`` holds the records under ``STAGE_DIE_VIEWS_DIR``
to the listing ADK-Tools pins; when they do not match, update the adk-examples
checkout until they do. Either one names what is missing in seconds, before an
hour of build.

2. The image
------------

Add :ref:`LibreLane's source <librelane_source>` to Nix's store once and
:ref:`allow the binary cache <nix_binary_cache>`; without these two steps
``nix build`` stops in this release. Then build the image as
:doc:`/install/01_container` describes, from ``nix build`` to
``./build.sh``, in the clone and with the same ``STAGE_DIE_VIEWS_DIR``. Then
read the ID of the image you built:

.. code-block:: bash

    export ADK_TOOLS_IMAGE="$(docker image inspect --format '{{.Id}}' adk-tools:dev)"

``run.sh`` takes the image only by that ID, ``sha256:<64 hex>``, and has no
default. A tag is refused, because a tag on a shared daemon can be moved to
another image between two runs.

3. Run an example
-----------------

Copy nothing by hand. Open the example's README in your adk-examples checkout
and paste its blocks in order, from the host block that starts the container.
That block calls ``run.sh --examples`` with your checkout, which ``run.sh``
mounts read-only at ``/examples``. ``run.sh`` prints one line for each choice
it made (the work directory, the image, the display, the caps and the release
lock it held the image to). Your build is not the reference image, so one of
those lines names both IDs:

.. code-block:: text

    run.sh: the image sha256:<your ID> is not the reference image sha256:<reference ID> the release lock <checkout>/release-lock.json names; it runs held to the lock's pin set

An image whose ``org.ihp.adk-tools.pin-set`` label, which ``build.sh`` writes,
is not the lock's pin set is refused with a line that names both values, and
no container starts.

A die run recorded under another release's SG13G2 PDK does not resolve under
this one: its die checks and views refuse it. Rebuild the die under this
release.

The release lock
----------------

``release-lock.json`` is one canonical JSON object, sorted keys, a two-space
indent and a final newline, with exactly these keys:

``adk_tools``
    The ADK-Tools commit the examples go with, the one to build.
``image``
    The reference image's ID, as ``docker image inspect --format '{{.Id}}'``
    prints it.
``image_manifest``
    Schema ``/2`` only: the ID Docker's containerd image store gives the
    reference image. An image you build is found by its own ID on either
    image store, so this key changes nothing for it.
``pin_set``
    The sha256 of ``ci/pin-set.json`` at that commit, the value ``build.sh``
    writes into the image's ``org.ihp.adk-tools.pin-set`` label.
``schema``
    ``adk-examples.release-lock/1``, or ``adk-examples.release-lock/2`` when
    ``image_manifest`` is there.

``run.sh`` refuses any other form, a schema that does not match the keys, and
a lock that names one ID as both ``image`` and ``image_manifest``. It does not
read ``adk_tools``: an image of the same pin set may come from another
ADK-Tools commit.

To hold the examples to a lock of your own, write it in this form and set
``ADK_EXAMPLES_LOCK`` to its path; each example's first block passes it to
``run.sh`` as ``--lock``. The adk-examples checkout's ``docs/RELEASE_LOCK.md``
says the same from the examples' side.

What this release changes
-------------------------

New in this release: Verilog and SPICE dies in one simulation, capacitors,
inductors and resistors placed on the interposer, a check of a board you edited
without a new run, and a floorplan you can edit in VS Code. Read
"Results to check again" first if you have results from v2026.12.

Results to check again
~~~~~~~~~~~~~~~~~~~~~~

These corrections can change a result you already have from v2026.12.

- **Co-simulation of a net with an index in its name.** If a net's name has an
  index, such as ``lane[1]``, repeat your earlier co-simulations. The old
  version could leave such a net unconnected and still report a pass.
- **Layouts exported from KiCad.** The export refuses a via whose metal touches
  another net or is closer to it than the interposer PDK allows, and names the
  via, the net and the layer. v2026.12 could write such a short, and the DRC
  does not show it; an LVS of the layout does. If you made a layout with
  v2026.12, export it again.
- **The interposer's DRC.** A layout that passed can now fail. The DRC reports
  vias and slits that lie partly outside their metal, a MIM capacitor or pad
  opening that ends exactly at the edge of its metal, and a backside etch or
  bump opening that overlaps the seal ring. The new deck ``tfr`` checks thin
  film resistors. No rule value changes.
- **Interposers with Via4.** The routing files give Via4 larger landings. A
  square landing drawn with the old value fails the rules ``V4.c1`` and
  ``M5.c1``, so route a layout with Via4 again.
- **Partner dies.** ``emit-partner-die`` draws the pads of an ``sg13g2``,
  ``sg13cmos5l`` or ``gf180mcu`` die on that technology's own pad layer.
  v2026.12 drew them on another layer, where the assembly LVS does not read
  them. Write these dies again.
- **Electromagnetic results on the interposer.** The openEMS and Palace
  stackups give the silicon of the interposer a conductivity of 0.025 S/m; it
  was 2.0 S/m. Results on them change.

Co-simulation (chiplet-cosim)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Verilog and SPICE dies together.** You can simulate Verilog dies together
with SPICE dies: ``chiplet-cosim run cosim.yaml --document system.chiplet
--work runs``. The page on mixed simulation shows a whole example
(:doc:`/tools/14_mixed_simulation`) and lists the limits. The image holds the
simulator, so there is no path to set.

With model files other than those this release was tested with, the run gives
its verdict and says so. The verdict is about the connections between the dies,
not about the accuracy of the models.

For a wire routed on the interposer, ``chiplet-cosim run-status`` says which
case its capacitance was computed with, and warns when a signal edge is outside
what that case is for. A wire file without cases gets no such warning yet;
compare the edge yourself. The run's record, ``cosim-verdict.json``, holds both
numbers for each such net under ``edges``: ``measured_s``, the fastest edge in
the run, and ``edge_min_s``, the shortest edge the wire file is good for. Both
are in seconds. ``measured_s`` is null when the run measured no edge.

**Sheets in Xschem and Qucs-S.** ``chiplet-cosim sheet-export`` draws a project
file as a sheet, ``sheet-open`` opens it, and ``sheet-import`` reads the edited
sheet back for ``packaging-flow edit --sheet``. An Xschem sheet can also show
the devices on the interposer, and you can change their values there. Qucs-S
cannot show them.

**Newly refused, or no longer a pass.**

- A co-simulation ends as inconclusive when the compiler warns about the file
  that connects the dies, for example when a one-bit pin is on a two-bit net.
  Before, it went on and could pass. The message says which pins to check.
- A mixed case now refuses a net that two digital outputs drive. Declare
  Verilog dies that take turns on a net as bidir.
- In a sweep, a test that fails by a plain assert is listed as inconclusive, as
  its verdict already was.
- Results of a sweep become stale when a file it read has changed. Sweeps of
  earlier releases read ``unknown`` until they run again.
- ``select`` and ``from-run`` do not cover a run that holds a component they do
  not know, such as a device on the interposer. They name the component.
- A sheet can hold commands that run when Xschem opens it. ``xschem-read`` and
  ``setup-xschem-read`` therefore open only a sheet folder that this computer
  wrote. A sheet written with v2026.12 is refused as well: write it again, or
  use ``--trust-folder`` if you trust it.

A gate-level co-simulation with an ihp-sg13g2 die and a gf180mcuD die no longer
depends on the alphabetical order of the die names. When you cancel a command,
the simulator it started ends too.

The flow (packaging-flow)
~~~~~~~~~~~~~~~~~~~~~~~~~

**Devices on the interposer.** A ``system.chiplet`` can place capacitors
(``cap_cmim``), inductors (``inductor2``, ``inductor3``) and thin film
resistors (``tfr``) on the IntM4TM2 interposer, under ``system.macros``. The
run draws them into the layout with the interposer PDK's own cells and keeps
the wires away from them. No net can end on a device yet, and no step checks a
device's value. Name ``ihp_sg13g2_intm4tm2_rdl2`` as the ``tech`` under
``route``; the technology with one routing layer refuses devices. ``edit
--board`` and ``edit --table`` refuse such a file, and a sheet cannot add or
remove a device.

**Checking an edited board.** ``packaging-flow check-board RUN`` takes the
board of a run after you moved wires in it, checks it, and makes the layout and
its checks again from that board, without a new run. The dies keep their
signatures; the interposer, the assembly and the external gate need new ones.
Wires can move only within their own layer: a moved die or pad, another layer,
an added via or a changed net name is refused with a list of what differs.
The command does not work on a run with devices on the interposer
(:ref:`release_known_issues`).

**Starting a system file.** ``packaging-flow edit NEW.chiplet`` makes the file
from a KiCad schematic (``--sheet``) or from a pin table (``--table``). Run
``packaging-flow place`` next, since its dies have no positions yet. The
handout folder of a ``system.chiplet`` holds a KiCad sheet that already draws
what the file states: the dies placed, the rails and the external pads wired,
the open pins marked. Before, that sheet was empty.

**Taking steps from an earlier run.** ``packaging-flow run --reuse-from
RUN_OR_STATE`` takes the build of a die and its bumps from an earlier run when
inputs, tools and settings are the same; every other step runs.
``packaging-flow state write`` saves the results of a run under a name for
this, and ``state export`` and ``state import`` carry them to another machine.
A saved state holds the layouts of your dies, so take care whom you send it to.

**A plainer status sheet.** The sheet of ``verify-status`` and of the signing
commands says in its first lines whether the run or gate can be signed, and
each check that does not pass says why and what to do next. The earlier detail
is behind ``--verbose``.

**Smaller additions.** ``run --stop-after STAGE`` stops a run after the step
you name and exits with 30; ``resume`` continues it. Commands that only read a
run take ``latest`` for the newest finished run under ``./runs``.

**Newly refused.**

- A die with two pads closer together than the bump pitch of its attachment
  method, a ready die whose pin list names another net than the label on the
  pad in its layout, and a die of a ``.chiplet`` file that would lie off the
  manufacturing grid. Before, the first was found only at the ``gds`` step or
  not at all, and the other two went on.
- ``edit FILE.chiplet --sheet`` refuses a schematic drawn from an earlier state
  of the file, or one with no recorded import that would change or remove what
  the file states. A schematic last imported with v2026.12 counts as such.
  ``--list`` shows what a schematic would write and changes nothing.
- ``edit FILE.chiplet --sheet`` refuses the connections file of an Xschem or
  Qucs-S sheet when the ``.chiplet`` already names another one under
  ``flow.packaging_flow.sheet.form``, as a file made from a KiCad sheet does. A
  run would draw the nets under the names of the old sheet. To use the new
  sheet, remove the ``sheet`` entry from ``flow.packaging_flow`` and give the
  same command again. The KiCad sheet keeps the old names.

The router (interposer-pnr)
~~~~~~~~~~~~~~~~~~~~~~~~~~~

The check of an edited board refuses a zone, shape or text on a metal layer,
since the layout would not contain it, a wire that ends in the open, and a wire
or via that belongs to no net. Each message gives the place. Before, nothing
was said. A corner rounded in KiCad now keeps its net connected; before, it was
refused as open. Boards that started from your own board template are not
checked for the drawings and loose wires.

``interposer-pnr power-check`` works with the shipped IntM4TM2 technologies,
with resistances taken from SG13G2 that IHP has not confirmed for the
interposer; every result says so. Its report is version 4, and a script that
expects version 2 needs a change.

The die flow (chiplet-die-flow)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

On ihp-sg13cmos5l the ``Chiplet`` flow builds a die with the PDK's flip-chip
pad, ``bondpad_fc80_sg13cmos5l``. A run that uses such a die stops at the
assembly LVS with an error, because the pad draws no shape on the layer that
the check reads. No fab file is written.

The interposer PDK (OpenIntM4TM2)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The LVS of the interposer extracts ``inductor2``, ``inductor3`` and ``tfr``.
The two ends of a coil are now separate nets, so give each end its own name.
The deck always runs flat, and the verdict can change for a layout that ran in
deep mode.

The KiCad export (Chiplets-KiCad-Plugin)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Every export writes ``<board>_via_check.json``, which says what the new check
of the vias covered and what it could not judge. The sizes and spaces of the
vias come from the interposer PDK: the export stops when a rule is missing
there, or when the vias of your IHP-Open-PDK do not follow it.

**Newly refused.**

- A board that KiCad changed while loading it: a via made deeper, or a track or
  via that was given another net. In the KiCad window, an unsaved change of a
  net is refused too; save the board first.
- A die orientation other than ``face_up`` and ``flip_chip``, before anything
  is written. v2026.12 wrote the file and reported success.

The die handout and the connection sheet (gds2kicad)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The connection sheet names the devices on the interposer in a list below the
drawing. The devices themselves are not drawn. v2026.12 left them out of the
sheet without a word. The die handout takes a die folder whose
``die-contract.json`` is version 1.3, which can state the current a supply
draws.

**Newly refused.**

- A source ``.chiplet``, one with a ``system`` block, given to the schematic
  tool. Run ``packaging-flow run`` on it first and draw the ``design.chiplet``
  that the run writes. v2026.12 drew an empty sheet and reported success.
- A die contract that states a current and is stamped below 1.3, or that states
  a current without saying whether the die's owner stated it or it is assumed.

The VS Code extension
~~~~~~~~~~~~~~~~~~~~~

The new tab "Open the floorplan" draws a design's carrier, its dies and their
pads before any run. You can move and turn the dies there with the mouse or the
keyboard. Nothing is written until you press "Write changes". It also shows the
devices on the interposer; those can be selected but not moved.

The run page says at the top what holds a run back: the die that is not ready,
the step that failed with its log and message, or the gate that cannot be
signed yet and why. When the run's board file was changed after the run checked
it, the signature form says so, because the layout you sign does not have that
change.

Chiplet Studio
~~~~~~~~~~~~~~

Chiplet Studio lists the steps of a file's ``flow:`` block and starts none of
the programs they name. In v2026.12 a button in the Flow Pipeline panel started
them, so open only files you trust with that version. The Python classes
``FlowEngine``, ``FlowStep`` and ``StepStatus`` are gone.

``chiplet-studio --view-only <file>`` opens a design that cannot be edited or
saved. A design that the flow has not finished opens read-only, with the
command that finishes it; before, it was refused. A design with a component
type that Studio does not handle, such as a device on the interposer, opens
read-only too. v2026.12 read such a component as a die, and saving the design
wrote it back as one.

The image (ADK-Tools) and the ADK
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

- ``run.sh --vscode`` starts a container that VS Code can attach to
  (:doc:`/install/01_container`). It keeps the VS Code server and its
  extensions between runs, about 630 MB or more for each work folder.
- ``run.sh`` keeps the record of the sheets that ``chiplet-cosim`` wrote
  between runs, in ``~/.local/state/adk-tools/work/``. If you delete it or move
  the work folder, sheets written before are refused; import your own with
  ``--trust-folder``.
- ``run.sh`` limits programs that use OpenMP, ngspice among them, to the CPUs
  of the container (``ADK_CPUS``). A smaller ``OMP_THREAD_LIMIT`` of your own
  is kept.
- ``python`` in the image is the Python that holds the flow's packages.
  ``python3`` is still the system's Python.
- When you make a new assembly and name no carrier technology, the flow takes
  the interposer PDK of the image. To use another carrier by default, set the
  root ``CARRIER_TECHNOLOGY`` in your own registry layer.
- The strict check of an assembly (``checks/assembly_admission.py --profile
  strict``) needs chiplet-format-io 1.43.0 or later.

Compatibility with v2026.12
~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Finish and verify a run with the release that made it.** This release starts
the interposer DRC in another way, so a run checked and signed with v2026.12
reads that check as ``STALE`` here and ``verify`` no longer passes it, although
its files and signatures are unchanged. A run of this release reads the same
way in v2026.12.

**Take the image, the examples checkout and the VS Code extension of the same
release.** The examples' release lock of v2026.12 names another pin set, so
``run.sh --examples`` refuses this image with it. The extension of v2026.12
does not open a run made with this release; the new one opens your older runs.
The floorplan needs tasks that a folder set up with v2026.12 does not have:
move its ``.vscode/tasks.json`` away and run ``bin/adk-vscode`` with that
folder to write the tasks again.

**Files that v2026.12 refuses:**

- a run started with ``--reuse-from`` (manifest version 7);
- a sign request or answers file written by this release (version 3);
- a ``.chiplet`` with devices on the interposer (format 1.6) or with a supply
  drop limit (format 1.8), when it is given to the flow. This release accepts
  the limit, but no step of a run uses it yet (:ref:`release_known_issues`);
- the technology package of this interposer PDK (schema 1.5);
- a die folder whose contract is version 1.3, in the die handout;
- the record of a mixed simulation (version 0.16), in ``chiplet-cosim
  run-status``. This release reads the old records.

**Files that v2026.12 opens but does not understand.** It reads the assembly
written from a design with devices with only a version warning, leaves the
devices out of the routing and of the connection sheet, and can draw wires over
them. Use this release for such a design.

**Scripts.** ``verify`` says ``checkpoint 1`` where it said ``level 1``. The
JSON keys keep their names; a script that matches the text must be adapted.

Changes in earlier preview releases
-----------------------------------

v2026.12
~~~~~~~~

*The flow (packaging-flow)*

**Runs without review.** ``packaging-flow run --no-review`` runs every step
and every check of a ``system.chiplet`` run and passes the gates without
stopping. Such a run writes no signature: it cannot be signed, resumed into a
reviewed run, verified or sent to the fab. The status sheet, the map and the
checklist show it as a run without review.

Open and sign a run made with ``--no-review`` only with v2026.12 or a later
release. Earlier releases do not know the mode and would let you sign it.

**A summary of a run.** ``packaging-flow summary`` prints what a run folder
records, section by section. ``--json`` gives the same as data, ``--check``
checks it, and ``--diff RUN`` compares two runs.

**A project's own review texts.** A project can word the sentences shown at
review and signing in a texts file of its own; ``review-texts --list`` lists
the sentences it can replace. See ":ref:`a project's review texts
<tools/10_packaging_flow:A project's review texts>`" in the verification
guide.

**Importing a pin table.** ``edit --table`` imports a pin table into a placed
``.chiplet``.

**What a run read.** A run records what each step read and wrote, and the map
draws it.

*Co-simulation (chiplet-cosim)*

``chiplet-cosim from-run`` reads a run written in manifest version 6. Runs of
versions 3 to 5 behave as before.

*The die handout (gds2kicad)*

The die handout's refusal of a pad whose role or direction is not a contract
word, or that states more than one, now names the pad index to correct.

*The KiCad export (Chiplets-KiCad-Plugin)*

**New refusals.** The export refuses a line, arc, circle or curve drawn on a
no-fill keep-out layer, and names each with its layer and position. Before,
such a drawing was left out of the layout without a message.

The export stops when it cannot read the no-fill keep-outs or the list of
capacitors. Before, it warned and went on without them.

A capacitor (``cap_cmim``) whose width or length is not a finite number is
refused by its reference.

**Newly accepted.** A routed net with cut arrays, such as a power mesh,
exports. Before, every such net was refused.

The bump file of each die keeps each pin's role and direction when the pin
list states them. Pin lists of version 1.1 and 1.2 are read without a warning.

A board whose ``INTERCONNECT_ADAPTER`` or ``INTERPOSER_ADAPTER`` text variable
cannot be used is still refused, now before any output is written and with a
message that names the variable.

*Compatibility with v2026.11.5*

A run whose project replaces review texts is written in a newer manifest form
(version 6). v2026.11.5 refuses to open such a run and says so; runs with the
shipped texts open there as before.

Every run of v2026.12 writes its map in version 3. The VS Code panel of
v2026.11.5 refuses such a run and says so; the panel of v2026.12 reads
versions 2 and 3. A run made with v2026.11.5 opens in the new panel without
the reason beside each checklist item.

v2026.11.5 and earlier
~~~~~~~~~~~~~~~~~~~~~~

A run composes its layout from the routed geometry. interposer-pnr's
``routed-geometry`` command writes every net's wires and vias, the placed dies
and the carrier's metal stack into one document, and the ``gds`` row composes
the interposer and assembly GDS from it when the signoff check reads the board
as drawn. A board a person edited after the run sent it is composed from the
board (:doc:`/tools/10_packaging_flow`).

- The run stops at the ``gds`` row when the metal fill cannot meet a metal's
  density rule. It names each metal and its coverage, says what usually causes
  it, and no signature waives it.
- ``interposer-pnr route`` fails (exit 3) on any gap between two nets below
  the layer's spacing rule, on both routing backends
  (:doc:`/tools/11_interposer_pnr`).
- At signing, a signature record that does not read is refused first,
  whatever gate you name. When a die gate the run recorded as signed has no
  record filed under its key, every gate of the run is refused, not only that
  die's.
- A technology package with no KiCad view passes its set B check with the note
  ``PACKAGE_NO_KICAD_VIEW``. Every run writes a KiCad board, so a run on such
  a technology stops where the board is written
  (:doc:`/formats/01_chiplet`).

``packaging-flow edit <file.chiplet> --move ID=X,Y[,ROT]`` sets a placed die's
position and turn, checked as ``place`` checks a file;
``packaging-flow gds-xor`` says whether two layouts draw the same geometry.
``place`` and ``edit --move`` also draw the placement as an SVG picture and
print where it is.

In VS Code, the design's map shows the newest placement picture while it
matches the design's ``.chiplet`` as it is now, and none once the
``.chiplet`` changes by hand or by an edit that draws no picture.

A run draws the connection sheet of the assembly as a picture, in a row
of its own after the schematic. Open it in a web browser, or in any program
that shows SVG pictures; ``verify-open <run> connection_sheet
assembly.connection_sheet`` prints its path. Where a review is not part of a
run because a row was skipped, the reason names the ``connection-sheet`` row
when it is the one skipped.

Co-simulation from a case description with a die modelled in RTL runs in
the image: its PDK copy carries the SG13G2 IO cell model
(``ihp-sg13g2/libs.ref/sg13g2_io/verilog/sg13g2_io.v``) that ``chiplet-cosim``
compiles with such a die, and the four Xschem device symbols it needs to draw
the transistor level below a die from the die's netlist
(:doc:`/tools/13_chiplet_cosim`).

.. _release_known_issues:

Known issues
------------

These are known in |release-tag|.

The wire-bond pad check can be wrong when a die's top cell shares its name
    This is about layouts built with the resolved v2 entry
    (:doc:`/adk/11_resolved_v2_entry`). When the top cell of a die has the same
    name as the top cell of another die or of the interposer, or as the
    assembly itself, KLayout renames the die's cell in the assembled layout, and
    the boundary manifest still holds the old name. The assembly DRC then reads
    the wrong pads for rule ASM.g. If the name is the interposer's or the
    assembly's, a pad too close to a die is not reported. If two different dies
    share the name, a die's own pads can be reported as interposer pads.
    Several instances of the same die are not affected. Give each die a top cell
    name of its own, in its GDS file and in the ``.chiplet`` file, and run
    ``derive_attachment_sidecar.py`` again.

The assembly DRC stops on a single die from ``blackbox_chiplet.py``
    The manifest that the script writes does not name the cell of the die, so the
    assembly DRC exits ``2`` and gives no verdict. In the die's record in the
    ``.boundaries.json`` file, add the key ``cell`` with the name of the die's top
    cell, for example ``"cell": "ACME_PHY"``. The check then runs to its end. On
    one die alone it checks only the die's area: overlap and spacing need a
    second die.

The ``vendorx_on_intm4tm2`` example ends with ``DEMO FAILED``
    The example of the interconnect PDK writes a die into the boundary manifest
    that its layout does not contain, and the assembly DRC stops at ASM.g. The
    ``PASS`` lines it prints before are not results. The table in
    :doc:`/tools/06_interconnect_pdk` shows what the corrected example gives. The
    corrected example is on ``main`` of |interconnect-repo|.

A whole run with solder bumps has not been tested
    For a die whose ``CONNECTION`` field (:doc:`/flow/03_interposer_design`)
    names ``sbump_sac305``, the export draws the solder-bump landings on the
    interposer, or it stops before it writes the GDS and says why. A whole run
    with such a die has not been tested. For a run up to the fab file, use
    ``cupillar_opt1``, ``cupillar_opt2`` or ``cupillar_opt3``.

``nix build`` stops with a hash mismatch at ``yosys-slang``
    The archive of this source has changed in one line; its code has not. Allow
    the binary cache as :doc:`/install/01_container` describes: Nix then takes
    the plug-in from there, already built.

A LibreLane Classic flow run in the image fails at ``Magic.StreamOut``
    The image's Magic is 8.3.610, from LibreLane's Nix closure, and the PDK's
    Magic techfiles require 8.3.617 (ihp-sg13g2) and 8.3.657
    (ihp-sg13cmos5l). Build dies with chiplet-die-flow's Chiplet flow
    (``meta.flow: Chiplet``, :doc:`/tools/12_chiplet_flow`), which runs no
    Magic step.

A partner die regenerates byte-equal under KLayout 0.30.5 and 0.30.6 only
    The pads-only layout ``emit-partner-die`` writes is byte-identical across
    runs under those two KLayout releases. Under another release the layout
    can differ in bytes while every cell, layer and shape is the same. Compare
    structure, not bytes, when the KLayout release differs.

A partner die's build record names the reader release it was written with
    A newer die flow or ``.chiplet`` reader release does not re-admit an older
    folder silently. Re-run ``emit-partner-die`` on the same package and
    replace the four files, and their recorded digests, when the reader
    release moves.

A partner die's signoff is recorded, never checked
    The flow carries the owner's signoff statement verbatim into the build
    record and the run's evidence. It does not verify the checks it names, and
    the layout digest in it is never compared with the derived layout. A run
    that places such a die is never read as verified ("not every die was built
    in this run"), and its die gate needs a person's acceptance.

A stopped ``escape-capacity`` stage can leave a defunct OpenROAD process
    ``run.sh`` starts the container without an init process, so the command
    you give it becomes the container's first process. When that command is
    ``interposer-pnr escape-capacity`` itself, each stage stopped at its
    ``--timeout`` or by an interrupt takes about 5 s longer to stop, and the
    stopped OpenROAD can stay listed as defunct until the container exits.
    Results are not affected: the stage is recorded as stopped either way. Run
    the command from a shell in the container (``run.sh`` with no command, or
    ``run.sh bash < script.sh``), where neither happens.

Only a ``no_connect`` pad listed under ``open`` gets through assembly LVS
    A pad of role ``no_connect`` listed under the system file's ``open`` block
    is carried through assembly LVS. A port of any other role listed under
    ``open`` stops the run at assembly LVS (``AssemblyLvsInvalid``), after the
    die and interposer gates. That covers a spare signal pad, and a pin that
    ``gds2kicad --classic`` writes as ``open`` from a no-connect flag when
    its pad has another role.

    A signal pin has a way round it: after the last sheet read, move it by
    hand in the system file from ``open`` to ``alone``. The file then
    validates and the run carries the pin as a net with one connection. The
    next ``packaging-flow edit --sheet`` writes it back under ``open``, so
    redo the move after each sheet read. A power or ground pin has no such
    way round in this release.

    A pad of role ``no_connect`` that the system file wires to another pad or
    to a carrier pad is refused, but only when the run builds its assembly
    LVS inputs, after the die and interposer gates. List such a pad under
    ``open`` and nowhere else.

The router can draw a wire over a die pad that no connection uses
    The router does not keep clear of such a pad, so the wire of another net
    can cross it and would touch it in the finished assembly. The run finds it:
    the assembly LVS check (``assembly.lvs``) fails with ``definite_short``, and
    ``out/reports/assembly_lvs.json`` names both nets, for example
    ``U1_PAD_FCLK`` and ``d2d_r1_n``. The DRC checks and the signoff check pass,
    so they do not show it.

    Move that wire off the pad on the routed board, and run again from that
    board with ``packaging-flow check-board $RUN``
    (:ref:`Editing the wires of a run <tools/10_packaging_flow:Editing the wires of a run>`).
    Then sign the interposer again. Do this in a run that you want to sign, not
    in one with ``--no-review``: a new run draws the wires again.

    ``check-board`` does not work in a run whose design states ``fill_keepout``
    or has devices on the interposer. In such a run, move one of the two dies by
    some tens of um and start a new run, then look at ``assembly.lvs`` again:
    the new wires can cross a pad too. This can take several tries: in our trial
    on one design with two such pads, 1 of 15 positions cleared both.

A stated supply drop limit is not checked
    A run accepts a supply drop limit (``ir_drop_limit_percent``) and the dies'
    currents (``power``) in ``system.chiplet``, but it does not check the
    supply drop against them, so it can pass while a die gets too little
    voltage. Long and narrow supply wires drop the most. Before you sign the
    interposer, check the run's routed wires by hand, in the project folder:

    .. code-block:: bash

        R=runs/<run>/run
        interposer-pnr power-check --ir-check \
            --chiplet $R/design.chiplet --tech ihp_sg13g2_intm4tm2_rdl2 \
            --bumps $R/pnr/bumps.json --traces $R/pnr/traces.json \
            --sources sources.json --loads loads.json \
            --interconnect-pdk-root inputs/registry/interconnect_pdk \
            --work-dir power --report power.json

    ``pnr/traces.json`` holds the routed wires. Changes that you made on the
    board at the review are not in it. ``--tech`` is the ``tech`` of ``route``
    in ``system.chiplet``, and ``--interconnect-pdk-root`` is the folder that
    ``registry`` names there; leave the option out when the file has no
    ``registry``. If the ``route`` command in ``$R/manifest.json`` has
    ``--requirements`` or ``--reserved``, add them with the same files.

    You write ``sources.json`` (the voltage and the limit of each supply net)
    and ``loads.json`` (the average current of each die on each net), because
    the command does not read these values from ``system.chiplet``.
    ``/opt/adk-tools/staging/interposer-pnr/docs/usage.md`` in the image
    describes both files. The command exits with 0 when every net is within its
    limit. It prints ``IR fail`` for a net above its limit and exits with 3.
    When it stops for another reason, it prints a message that begins with
    ``error:`` and writes no ``power.json``.

    A die loses the drop of its supply plus the rise of its ground, so check
    both nets and add the two in volts. The result is the drop in the
    interposer's metal alone, with resistances that IHP has not confirmed for
    the interposer. Bond wires, bumps, the package and the metal inside the die
    add to it.

``fab-file`` does not say when the interposer's LVS could not run
    If you take ``assembly.lvs`` out of the plan or skip it, run
    ``packaging-flow verify`` before you send the fab file and look for a line
    that starts with ``(lvs)``: when the interposer could not be compared with
    the netlist, ``fab-file`` writes the file and does not say so.

A die with the flip-chip pad of ihp-sg13cmos5l stops a run
    A run that uses a die with ``bondpad_fc80_sg13cmos5l`` stops at the
    assembly LVS with an error, after the die and interposer checkpoints, and
    writes no fab file. The check looks for the die's pads on layer 41/0, and
    this pad is marked on 41/36 only. A change of the interposer does not help.

    If you need the fab file with this release, build the die with the ordinary
    bond pad: set ``PAD_BONDPAD_NAME`` to ``bondpad_70x70_5L`` and load the
    LEF, GDS and CDL of that pad. In the image they are under
    ``/opt/adk-tools/staging/chiplet-flow/``:
    ``ip/bondpad_70x70_5L_cf/lef/bondpad_70x70_5L.lef``,
    ``ip/bondpad_70x70_5L_cf/gds/bondpad_70x70_5L.gds`` and
    ``vehicle/bondpad_only/picorv32a_cmos5l/bondpad.cdl``. Set the pad positions
    again, because this pad is 70 um wide, not 80. VDD and VSS pads must stand
    on the left or right side of the die, within the height of the core area:
    with this pad the flow does not connect them on the top or bottom side.
    Attach the die with a Cu pillar method, for example ``cupillar_opt1``. A die
    built this way has not been tried on a whole run.

A GF180MCU die built inside the container is not accepted as checked
    A GF180MCU die built with the PDK inside the container is not accepted as a
    checked die: the run says "The LVS did not run the PDK's official deck from
    its own folder." The rules that ran are the same files; the container
    leaves out the deck's test data, so the hash of the folder differs. Build
    the die outside the container with a full GF180MCU PDK.

A net renamed outside the KiCad sheet can keep its old name on the board
    In a design made from a KiCad sheet, a net renamed by hand in the
    ``.chiplet`` file, or on the sheet or the board of a run and read back with
    ``edit RUN``, keeps its old name on the board and in the routed geometry,
    without a warning. The wires join the right pins. Change the name in the
    KiCad sheet and not in the file: put the old name back in the ``.chiplet``
    file, rename the net in the KiCad sheet and read the sheet with
    ``edit --sheet``.

A board edited by hand cannot be used in a run with devices on the interposer
    When a design has devices on the interposer and you move a wire in the
    board of its run, ``check-board`` accepts the board, and so does ``resume``
    after ``run --stop-after export``. The run then stops at the ``gds`` step
    and names ``--carrier-devices`` and ``--routed-geometry``. No layout is
    made from that board, and the signatures of the dies stay valid. To go on
    in the same run, copy ``run/pnr/sent/<name>.sent.kicad_pcb`` over
    ``run/pnr/<name>.draft.kicad_pcb`` and run
    ``packaging-flow check-board $RUN``, not ``resume``. The wires you moved
    cannot be kept.

A run cannot use the connections file of an Xschem or Qucs-S sheet
    When ``flow.packaging_flow.sheet.form`` names such a file, the run stops
    at ``routed-geometry`` with "this form was not made from a KiCad
    schematic". Leave that key out of the ``.chiplet``: ``edit --sheet`` has
    already written the sheet's connections into the file, and the run uses
    those.

``power-check`` can show a voltage drop that is too high
    OpenROAD can leave out a pad of about 2 um that feeds the net, without a
    message. In our trials the drop was then up to double the real one. Use
    pads of 10 um or more to feed a net. To check a result you already have,
    open ``<work-dir>/<design>.power.<net>.voltage.csv``: a feeding pad that is
    missing there, or is not at the voltage of its net (0 V for a ground), was
    left out.

    OpenROAD also uses only part of a wire that runs across the preferred
    direction of its layer, when a pad covers only part of the wire's width and
    sticks out past its end. Let such a wire end at least half its width beyond
    the centre of the pad.

The classic sheet example stops at the metal fill with the placement place chooses
    The example ``two_die_echo_shifted_gf180_classic`` of adk-examples leaves
    the interposer size and the die positions open. ``packaging-flow place``
    chooses 1800 x 3000 um, and the run then stops at the ``gds`` step: one
    800 um window on Metal4 and one on Metal5 have too little metal. After
    ``place``, change three values in ``system.chiplet`` before the run:
    ``size`` to ``[2000, 3500]``, ``at`` of U1 to ``[1000, 2500]`` and ``at``
    of U2 to ``[1000, 1000]``. Keep these values: with a die moved by as little
    as 20 um the fill can fail again.

``chiplet-cosim validate`` can accept a wrong connection between the dies
    For an RTL or gate config, ``chiplet-cosim validate`` can accept a wrong
    connection between the dies, such as a misspelled pin of an RTL die or a
    net that no die drives. ``chiplet-cosim run`` checks the connections before
    any test runs, and ``BINDING_ERROR`` in its answer names the place. Two
    swapped inputs, or two swapped outputs, of one die are found only by a
    test.

The reason given for "pad names not checked" can be wrong
    When a run says "pad names not checked. The die's layout has no labels on
    its pads.", the layout can have labels all the same: under other names than
    those in the pin list, or in a cell below the top cell, where the check
    does not look. If the pin list is mirrored or two names are swapped, the
    die is then connected wrongly and the run does not say so. Compare the pin
    list with the layout by hand before you sign the die.

The from-scratch guide was run on an earlier release's image
    The blocks of :doc:`/from_scratch` and the values it states are those the
    worked examples ran on the |typical-01-release| image (ADK-Tools
    |typical-01-adk-tools|). They move to this release once the examples are
    locked to its image.
