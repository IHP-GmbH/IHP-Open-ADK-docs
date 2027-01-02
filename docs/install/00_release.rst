The preview release
===================

.. include:: /common.inc
.. include:: /install/_release_tag.inc
.. include:: /_blocks/typical_01_two_die_minimal/values.inc
.. include:: /_blocks/typical_02_die_with_power/values.inc

.. warning::
    packaging-flow, interposer-pnr, assembly-lvs, chiplet-die-flow,
    chiplet-cosim and the worked examples (adk-examples) are not public
    yet. The image build stages the first five and reads die records from
    the examples, so a public reader cannot build the full image until
    they are.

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
  commit it names for that tree, beside the clone. The build looks for the
  folder names in ``staging.pin``, and two of them differ from the repository's:
  chiplet-system-spec goes into ``chiplet-spec``, and chiplet-die-flow into
  ``chiplet-flow``.
- **The adk-examples checkout.** Its ``die-views/`` folder holds the die
  records the build stages into the image. Its ``release-lock.json`` is the
  lock the examples run under.
- **A display** for the reviews the examples ask for. ``run.sh`` takes
  ``DISPLAY`` or a ThinLinc session; ``ADK_DISPLAY=:N`` names another.
- **Memory and cores.** Each example states what it needs before it starts a
  container and checks it in its first block.
- **Disk and time.** Plan two to three hours for the first build; later
  builds reuse its cache. :doc:`/install/01_container` says what the build does.

1. The checkouts
----------------

Keep both checkouts outside your work directory (``ADK_WORK``,
``~/adk-work`` by default), which the container can write: ``run.sh`` refuses
to start when ``ADK_WORK`` holds its clone or lies inside it. The ADK-Tools
clone is at the release tag |release-tag|. The die records in the adk-examples
checkout's ``die-views/`` folder have to match ADK-Tools' ``die-views.sha256``
at that tag. The sibling checkouts sit beside the
clone, or in the directory ``STAGE_SIBLINGS`` names.

Steps 2 to 4 of :ref:`build_the_image` set the paths, make the clone and check
the sources.

The two ``--check`` calls write nothing. ``stage-sources.sh --check`` finds
each sibling checkout and the commit ``staging.pin`` pins in it;
``stage-die-views.sh --check`` holds the records under ``STAGE_DIE_VIEWS_DIR``
to the listing ADK-Tools pins; when they do not match, update the adk-examples
checkout until they do. Either one names what is missing in seconds, before the
long build.

2. The image
------------

Do step 1 of :ref:`build_the_image` once on a computer, then steps 5 to 7 in
the same shell: they fetch the Nix packages, build the image and read its ID.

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

New in this release: a run checks the supply drop of the rails you give a
limit, a die build stops when a pad is cut off from the core, and the inductors
of the interposer have ngspice models. Each tool now has its own version number
(:doc:`/tools/07_adk_tools_image`). Read "Results to check again" first if you
have results from v2026.12.1.

Chiplet Studio, assembly-lvs, gds2kicad and the ADK's own checks work as in
v2026.12.1.

Results to check again
~~~~~~~~~~~~~~~~~~~~~~

- **Dies built with a project's** ``run.py``. In v2026.12.1 ``run.py`` ended
  with exit code 0 and said ``built`` also when LVS found a difference or gave
  no result. Open ``lvs-deck.log`` in the run folder's
  ``*-chipletflow-bondpadlvs`` folder: only the line
  ``Congratulations! Netlists match.`` is a match.
- **Dies with several pads on one supply.** v2026.12.1 did not notice when one
  of these pads had no metal connection to the core, because LVS still matches.
  Build such a die again: the new check names a pad that is cut off.
- **Dies built for an IHP PDK.** v2026.12.1 ran only the first of the PDK's two DRC
  files. The second has the latch-up rules and rules for vias. It is
  ``sg13g2_maximal.drc`` or ``sg13cmos5l_maximal.drc`` in the PDK, under
  ``libs.tech/klayout/tech/drc/rule_decks``. Run it on the finished layout, or
  build the die again with the ``Chiplet`` flow. Other LibreLane flows still run only
  the first file.
- **ihp-sg13cmos5l dies built in the container.** The images of v2026.11 to
  v2026.12.1 held an older copy of this PDK. A build without ``--pdk-root`` used
  it and did not say so. Our page said that such a build fails. Build the die
  again with the PDK of this release (:doc:`/tools/12_chiplet_flow`).
- **Dies with slow edges or heavy loads.** v2026.12.1 finished such a build with a
  warning in the LibreLane log. The timing it reports for these nets does not hold.
  Look in ``warning.log`` in the run folder for ``Max Slew violations found`` or
  ``Max Cap violations found``, or build the die again: the build now stops and
  names the worst pin.
- **Supply drop limits in** ``system.chiplet``. v2026.12.1 accepted
  ``ir_drop_limit_percent`` and did not use it. Its known issues said so, the run
  did not name the limit. Run the system again: the run now checks the drop. It
  stops at a rail over its limit, and also when something the check needs is
  missing, such as the current a die draws; it then names what to add.
- **Supplies with a high current.** v2026.12.1 checked the width of a supply's
  wires, not the current in its vias, and a wide rail could change layer through a
  single via. Give the rail an ``ir_drop_limit_percent``, state the current each
  die draws from it, and run the system again: the run now compares the current of
  the wires and vias too.
- **Supply drops from** ``interposer-pnr power-check``. If you gave it a traces
  file that you wrote or changed yourself, with slanted wires in it, the drop
  came out too low, without a message. With a feeding pad of about 2 um it could
  come out too high. Both are refused now, so run the check again.
- **Boards routed with** ``interposer-pnr route`` **on two or more metals.** Two
  pieces of metal of the same net could be closer than the layer's spacing rule,
  and v2026.12.1 ended without saying so. The interposer DRC finds such a place,
  and a complete packaging-flow run includes it. If you used the router alone,
  run that check on the layout or route the board again.
- **I/O pads on another layer than the landing layer.** If your ``.chiplet`` states an
  I/O pad on a layer other than TopMetal2 on IntM4TM2, v2026.12.1 drew it on TopMetal2
  and did not say so. The router now refuses it and names the pad.
- **Routing files given without their package.** If you gave ``--tech`` a routing file
  of your own while another interposer was configured, v2026.12.1 took the layer
  heights, KiCad rules or current limits of the configured one and did not say so. The
  command now stops and names both. Give the package with ``--tech`` and run it again.
- **Boards with drawings on metal inside a footprint.** A zone, shape or text on
  a metal layer inside a footprint is missing in the layout, and v2026.12.1 did
  not say so. The check of an edited board now refuses it and names the place.
- **The example of a mixed simulation.** Its record calls the signal edges on
  the net ``X`` ``inside`` the limit of the wires. That is wrong: the limit is
  about 9.3 ns, not 0.12 ns. The verdict does not depend on it. Do not take a
  delay or the shape of an edge from this example.
- **Supply meshes.** A mesh of an earlier release has vias under the supply pads,
  unless its stripes ran beside the openings. Run the system again with the same
  ``pdn_mesh.json``: the vias are now placed beside the openings, and a stripe
  that leaves no room for them is refused, with the pad and the place to move it
  to (:doc:`/from_scratch`).
- **Interposer pads on no net.** If a pad of the interposer has an empty ``net`` in
  the ``.chiplet``, ``interposer-pnr route`` of v2026.12.1 could lay a wire of
  another net across it and end without a finding. Look at the wires near such a
  pad, or route the board again.
- **Bump adapters you wrote yourself.** If your adapter left out ``IXN_spacing``,
  ``IXN_pitch`` or ``IXN_pad_size``, the assembly DRC of v2026.12.1 used the
  number of IHP's copper pillar in its place, without saying so, and it ignored a
  line whose name was misspelled. Bumps too close together for your process could
  then pass. Check that your adapter sets all three, spelled as here, with the
  values of your process, and run the check again. It now stops when one is
  missing or a name is misspelled, and names it
  (:doc:`/adk/02_adapter_contract`).
- **Interposer adapters with a rule value of their own.** The assembly DRC of
  v2026.12.1 ignored a line whose name was misspelled, for example
  ``drc_rules['ASM_B']`` in place of ``ASM_b``, and used the ADK's value. A value
  that was not a number counted as 0, and the rule then found nothing. Neither
  was reported. Check the names and the values in your adapter and run the check
  again. It now stops at both.
- **Per-method files written by hand.** If ``IXN_spacing`` in such a file was 0,
  negative, ``null`` or a text, the bumps of that method were not checked for
  their spacing, without a message. Correct the file and run the check again. It
  now stops at such a value (:doc:`/formats/06_ixn_methods`).
- **Dies that touch, and the pitch of the openings.** The assembly DRC passed two
  dies that share an edge. It also passed openings that touch each other,
  and bumps closer together than the method's pitch when their openings were
  smaller than the method states. All three are findings now
  (:doc:`/adk/03_asm_rules`, :doc:`/adk/04_ixn_rules`). Run it again on such a
  layout.
- **Dies with a sharp corner.** Two dies whose outlines have a corner under 90
  degrees could pass ``ASM.b`` although they come nearer than the limit at that
  corner. Rectangular dies with a gap between them, turned or not, were found.
- **Scripts that read the exit code of** ``packaging-flow verify``. A run whose
  checks all held, but which placed dies it did not build, now exits 35. It was
  1, the same as a failed check. A script that takes 1 for such a run has to
  take 35 now.
- **Fab files written by** ``packaging-flow fab-file``. If you took
  ``assembly.lvs`` out of the plan or skipped it, v2026.12.1 wrote the file also
  when the interposer could not be compared with the netlist, and did not say
  so. Run ``fab-file`` on that run again, with ``--out`` and a new folder: it now
  refuses when the comparison is missing.
- **Interposer layouts you checked with a baseline of your own.** If your baseline
  for ``adk-verify-carrier-drc`` counts a rule that the report did not list,
  v2026.12.1 called the rule improved and exited 0, although nothing showed that
  it had run. Run the check again: it now stops and names the rule.
  ``--update-baseline`` took such a rule out of the file, so compare your baseline
  with an older copy. A packaging-flow run is not affected: it uses an empty
  baseline.
- **Flip-chip dies with an empty CONNECTION field.** If a flip-chip die on your
  board had no ``CONNECTION`` and the export was given no method for all dies,
  ``chiplet-export`` of v2026.12.1 left out the landing pads and the bumps of
  that die and gave it a method and a height in the ``.chiplet`` that nobody
  chose. It did not say so, and the assembly DRC passed. Look in the interposer
  layout for the landing pads under every flip-chip die. If they are missing, set
  ``CONNECTION`` to the die's method and export again. The export now stops at
  such a die and names it.
- **DRC of the dies in a packaging-flow run.** On a die of ihp-sg13g2, v2026.12.1
  ran the main rule file only. On a die of ihp-sg13cmos5l or GF180MCU it ran none
  and took the result in the die's build record. A die that passed can have
  findings now. Before you send such a die to fabrication, start a new run with
  this release.
- **A die check that stopped.** If the DRC of a die was killed or ran out of
  memory, v2026.12.1 still let you sign the gate when the die's build record
  declared no errors. To find such a run, use
  ``packaging-flow verify-status <run> --verbose`` of the release that made it: it
  lists the die's DRC with ``ERROR`` beside a declared ``PASS``. Make the run
  again. A gate now waits until the check ends.
- **A gate signed with a waiver.** In v2026.12.1 a waiver stayed valid when the
  same check ran again and failed the same rule, also when it found more places.
  Look at the findings of such a gate again. A waiver now holds only for the check
  it was given on.
- **A run resumed after the interposer PDK changed.** v2026.12.1 went on with the
  changed technology file, so the later steps could use other settings than the
  first ones. If you updated the interposer PDK while a run waited for a
  signature, make that run again. ``resume`` now refuses it.
- **Assemblies made with the resolved v2 entry.** If the top cell of a die had the
  same name as the interposer's top cell or as the assembly, the assembly DRC of
  v2026.11 to v2026.12.1 could pass a wire-bond pad that is too close to a die
  (``ASM.g``), without a message. If two different dies shared a name, it could
  report a pad that is not at fault. Run ``resolved_v2_entry.py`` again and then
  the assembly DRC. No die has to be renamed (:doc:`/adk/11_resolved_v2_entry`).
- **Bumps checked with** ``pads_vs_pillars.py``. From v2026.07 to v2026.12.1 the
  script ended with ``PASSED`` and exit code 0 also when it had compared nothing:
  when no die was given a pad list, or when the pillar manifest belonged to
  another assembly. Only a warning said so. The command that
  ``resolved_v2_entry.py`` writes into its manifest gave no pad list (v2026.11 to
  v2026.12.1), so it compared nothing. If the line with ``PASSED`` says
  ``0 checked device(s)``, or a warning calls a die ``UNCHECKED``, run the script
  again with ``--pins`` or ``--gds-pads`` for each die. It now exits 2 when it
  compared nothing, and names each die it did not compare
  (:doc:`/adk/08_pads_vs_pillars`).

The flow (packaging-flow)
~~~~~~~~~~~~~~~~~~~~~~~~~

**Every die and every pillar at its place.** The assembly has one more check. It
compares each die in the finished layout with the place, turn and mirroring in
your design, and each pillar with the pads of the dies. Before, a die that was
drawn a little off its place could pass, when it broke no spacing rule and no
connection. If a die or a pillar is not at its place, the check fails. The check
does not compare the pads with the connection method: see "A die whose pads do
not fit its connection method is not found" below.

**Supply drop and current.** Give a rail a limit with ``ir_drop_limit_percent``
in ``system.chiplet``, and state the current each die draws from it:
``avg_amps`` and ``basis``, under ``power`` on the die or in the die's contract.
The run then has two new steps. ``power-statements``, before any die is built,
names what the check needs and your files do not state yet. The current of a die
that the run builds itself is asked for just before the routing.
``power-check``, right after the routing, compares the drop with your limit, and
the current in the wires and vias of the supplies with the limits in the
interposer's technology package. Too much of either stops the run, and the
message names the rail, the place and the limit. A resistor or a coil on the
interposer that feeds a supply is part of the calculation.

The check covers the average current of each die and the interposer's metal
alone. Bond wires, bumps and the metal inside the dies add to the drop. The
resistances and the current limits of IntM4TM2 are the public SG13G2 values.
They are not confirmed for the interposer yet. A wire you move on the board
afterwards is not part of the check. No check of the run compares
the current in the signal wires with a limit.

**Another interposer.** A run can use an interposer other than IntM4TM2, when
its technology package is in your registry. The technology also has to bring its
own rule files and its adapter for the assembly check
(:doc:`/formats/00_shared_data`). Such an interposer gets no wire-bond pads, no
seal ring and no metal fill from the flow. :doc:`/formats/01_chiplet` names the
steps that work on IntM4TM2 only. The assembly DRC has no rule that finds a die
over the edge of the interposer. ``packaging-flow run`` refuses such a die before it
starts (:ref:`asm_no_edge_rule`).

**A sheet for a file you already have.** ``packaging-flow sheet
system.chiplet`` draws the KiCad sheet of the file's connections, in a folder
beside it. Change the connections in KiCad and read them back with
``packaging-flow edit system.chiplet --sheet``. The command never replaces
another sheet (:doc:`/edit_connections`).

**The DRC of the dies.** A run now checks the layout of each die itself, for
ihp-sg13g2, ihp-sg13cmos5l and gf180mcuD: the main rules, density, antenna and,
for the two IHP processes, the stricter second file. The recommended rules are
not run. A die that is only a pad frame, or that is given as a black box, is not
run through density and antenna, and the sheet says so. The LVS of a die is still
the result in its build record. The DRC of a large die takes time: in one run of
the example ``mixed_gf180`` the GF180MCU die took about four hours on two
processors. It can also need more memory than the container's default: see
``ADK_MEM_LIMIT`` in :doc:`/install/01_container` before you start such a run.

**Turned dies.** A die turned by 90, 180 or 270 degrees goes through the whole
flow, also in a design with wire-bond pads. Before, the assembly LVS did not
compare a design with a turned die, and a design with wire-bond pads was refused.
A design without a turned die gives the same input to the LVS as before.

**Octagonal and round pad openings.** Before, a die with octagonal or round pad
openings could stop at the assembly LVS although its pads were right. The LVS now
looks for the metal inside the opening.

**Links compared with your simulation.** ``chiplet-cosim links-from-rtl`` reads
the links between the dies from the Verilog top you simulate. A run can compare
them with ``system.chiplet`` before it builds a die, and stops when they differ.
No other check of the run finds two exchanged links that go the same way. See
:ref:`cosim_links_from_rtl`.

**Antenna diodes in a mixed simulation.** When a die in a mixed simulation held an
antenna diode of the GF180MCU PDK, the run ended without a verdict, although the
simulation itself was complete. It now gets its verdict. A mixed simulation case
that was locked with an earlier version is refused. Lock it again with
``python -m chiplet_cosim.cosim lock`` (:doc:`/tools/14_mixed_simulation`).

**What the verdict says about dies.** When a run placed dies it did not build, its
verdict names each one, says which checks this run made on it, and what to ask
its maker for before fabrication.

**Which gates are signed.** The status sheet of a run ends with the gates that
are signed, those that have to be signed again, and those not signed yet.

**When the metal fill does not close,** the message says what you can change:
the widths in ``fill_keepout``, or the position of a die. Moving or turning a die
can lead to this stop, because it moves the wires.

**When the router refuses a route,** the message quotes the router's own error,
with the nets and the place where it names them. Before, it gave only the exit
code.

**The language of your shell.** A run no longer depends on the language set in
your shell. Before, the interposer DRC could stop on "invalid multibyte char".

**Newly refused.** ``edit`` stops when you give it an option it has no use for:
``--observer`` or ``--observer-python`` with ``--sheet``, and ``--kicad-cli``
with ``--board``. Before, it ignored them.

The die flow (chiplet-die-flow)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Every pad is followed to the core.** A build with ``flow: Chiplet`` follows
the metal of each pad to its core pin before DRC and LVS. It stops when a pad is
cut off or when metal joins two nets, and names the pad, the net and the place.
For a die with a resistor, an inductor or a capacitor drawn in metal between two
pads, set ``CHIPLET_PAD_METAL_CHECK: false`` in the die's ``config.yaml``; its
pads are then not checked.

``run.py`` **fails when it should.** It ends with 3 when the layout does not
match the schematic or a pad is cut off, and with 2 when a check gives no
result. ``chiplet.lvs-result.json`` in the run folder holds what LVS said.

**The ihp-sg13cmos5l PDK is in the image.** The image now holds the parts of this
PDK that a die build, its DRC and its LVS read, at ``$PDK_ROOT/ihp-sg13cmos5l``
(:doc:`/tools/12_chiplet_flow`). Before, it held only the layer sheet and the
KLayout technology file. The PDK's ngspice models are not in it.

**The second DRC file.** A die build with the ``Chiplet`` flow runs both DRC files of
an IHP PDK. A LibreLane build with another flow, such as the example die ``CF_IO``,
runs only the first. packaging-flow then runs both when the die enters a run.

**Slow edges and heavy loads stop a build.** Before, LibreLane only warned.

**A new stop for GF180MCU dies.** For GF180MCU dies the LVS step now gives the
antenna diode cell a name of its own in the copies of the CDL files it compares.
The build stops, names your file and says what to change, when a CDL file of the
die reads another file (``.INCLUDE``, ``.LIB``), names the antenna diode cell
anywhere but as the cell of a ``.SUBCKT``, ``.ENDS`` or ``X`` line, has a comment
on such a line, or has a line that ends in a carriage return alone. Both standard
cell libraries of the PDK and the GF180MCU dies of the examples hold nothing of
this.

**Loads on the pads.** A load you state for a die's pad now begins at the pad's
top surface. If your own ``set_load`` holds the pad's metal too, take that part
out. Keep the metal fill under the pad in, the flow does not add it.

**Bump pads.** On ihp-sg13g2 the ``Chiplet`` flow now builds dies with the pads for
solder bumps and for copper pillars (``bondpad_fc80_sg13g2``,
``bondpad_cp35_sg13g2``). Before, only ``pad-frame`` could place the solder pad
there. ``pad-frame`` refuses bump pads that are too near each other or the seal
ring.

For GF180MCU there is a pad for solder bumps, ``bondpad_fc92_gf180mcu``. The PDK
has no such cell, so the pad is drawn from the public design manual, and the
PDK's rule file does not check the manual's rules for bump pads. No die with this
pad has been fabricated. Its layer for the metal under the ball, ``UBMPPeri``, is
our reading of the manual: the foundry has to confirm it before a die is
fabricated.

**LVS of ihp-sg13cmos5l dies.** In earlier releases, a die on ihp-sg13cmos5l did
not count as checked, although its LVS had run, because the rule files of that PDK
were not on the list of known ones. The files of IHP-Open-PDK commit ``cc9afba5``
are on it now.

**GF180MCU dies can be built in the container.** In the images of v2026.11 to
v2026.12.1 such a build stopped before its first step, because the image left out
files that the PDK's settings name. Our known issue gave another reason. The image
now has these files, and the LVS of a die built there counts
(:doc:`/tools/12_chiplet_flow`).

**Wires and cells you place yourself** are described on
:doc:`/tools/12_chiplet_flow`.

**Antennas of a stock core.** The LEF of a stock core now states the gate areas
behind its signal pins, so the router can repair antennas there. The wires of a
die around such a core can differ from those of v2026.12.1.

The router (interposer-pnr)
~~~~~~~~~~~~~~~~~~~~~~~~~~~

Two pieces of metal could be closer to each other than the layer's spacing rule
within one net, and ``interposer-pnr route`` ended without saying so. The router
now goes over such a route once more, and refuses it with exit code 3 and the
place if a gap remains.

``route --rounds N`` lets the detailed router go over a dense design more often
than the 5 times it does by default, up to 64 times. It needs a technology with
two or more routing layers.

On two or more route layers, a route that asks for more than 5 rounds and names no
``--timeout`` gets more time in the same measure: 1800 s for 5 rounds, 23040 s for 64.

An I/O pad that the ``.chiplet`` states on a layer where the router cannot join it is
refused by name. Before, the pad was moved to the landing layer without a word.

A routing file given to ``--tech`` without its package is refused when it belongs to
another technology than the interposer package that is configured. Before, the layer
heights, KiCad rules or current limits of that package were used without a word.

A wire that ends exactly on the edge of a rectangular pad is now moved half its width
into the pad. Before, the route was refused.

A net that is widened for its current now changes layer through several vias where
its width has room for them, and never under the opening of a pad. The route's
report names the places with fewer vias than fit. Such nets are routed
differently from before.

**Wires at the pads.** On two or more routing layers, a wire that is widened for its
current now enters its pads at its full width, through the middle of a side. Before,
it could become as narrow as the layer allows at the pad. Where this is not
possible, for example at a small pad, the wire is still narrow there, and
``narrow_at`` in the route's report says where and why. The wires of a supply mesh
are as before.

Two pads that lie in line, with nothing in the way and no other pad on their net, are
now joined by one straight wire. The report lists these nets under
``straight_wires``. A net with three or more pads can still have bends.

When a route made this way is refused, the router tries the design once more and
lets each wire enter its pads anywhere, as before. The key ``pad_sides`` in the
report then says so, and a widened wire may be narrow at its pads.

So a new route of your design usually differs from the one v2026.12.1 made, and the
interposer and the assembly then have to be signed again. The supply drop can be
lower or higher than before. If a rail states ``ir_drop_limit_percent``, the run
checks the new route against it. A route on one layer does not change.

``interposer-pnr check-power`` says before a route what ``power-check`` will need.
``power-check`` also runs when only some of the rails state a limit; it names the
others and why it left them out. It stops on a value that cannot be right, also on
a rail without a limit. It also stops when a resistor or coil on the interposer
joins a rail with a limit to a supply or a ground that the sources file does not
list, and names it.

``power-check`` refuses a slanted wire, and a rail when OpenROAD leaves out one
of the pads that feed it. The check of an edited board refuses zones, shapes and
texts on metal inside a footprint. A hidden text is no longer refused.

The interposer PDK (OpenIntM4TM2)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

- ``inductor2`` and ``inductor3`` have ngspice models, for ``w`` 6 to 20 um,
  ``s`` 2.1 to 5 um and ``d`` up to 400 um (``inductor3`` from 80 um). The
  symbols start with a smaller ``w``, so ngspice stops until you set the size.
  The models were compared with EM simulations, not with silicon.
- A capacitor (``cap_cmim``) or thin film resistor (``tfr``) that a run places
  now has both terminals on TopMetal1 and is larger than before. Devices that
  you placed close together can overlap; move them apart.

**The check of the interposer layout.** ``adk-verify-carrier-drc`` now starts the
rule check that the technology package of your interposer PDK names
(``drc.runner`` in ``libs.tech/adk/technology.json``). It gives no verdict, and
says why, when the report lists no rule, when there is more than one report, or
when the report does not list a rule your baseline counts.

The KiCad export (Chiplets-KiCad-Plugin) and the chiplet format
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The export also runs in the stock KiCad 10.0.9, from the command line. The export
dialog was not tried there (:doc:`/install/02_host`).

A device on the interposer still cannot be on a net in a run: the flow refuses
it, as v2026.12.1 did. The format, the export and the sheets in Xschem are
prepared for it.

The ADK (IHP-Open-ADK)
~~~~~~~~~~~~~~~~~~~~~~

**A check of the drawn dies.** ``checks/dies_vs_placement.py`` compares the dies
drawn in an assembly GDS with the places the ``.chiplet`` records. You run it on
its own; a packaging-flow run does not (:ref:`adk_drawn_dies`).

**The distance between dies.** ``ASM.b`` now takes the dies two at a time. It
finds two sharp corners that come nearer than the limit (see "Results to check
again"). A slot in the outline of one die is no longer reported. When an adapter
leaves out a value of its own, the run now says at its end that it used the ADK's
number (:doc:`/adk/03_asm_rules`).

**The 3Dblox export.**
OpenROAD reads the export of an assembly in which dies of two technologies use
the same connection method, for example a processor and a PLL that both stand on
the same copper pillars. With v2026.12.1, ``chiplet2dbx.py --pins`` wrote these
files without a message, and OpenROAD refused them with ``ODB-0532``. Export such
an assembly again. The files of other assemblies are as before
(:doc:`/adk/07_chiplet2dbx`).

The interconnect PDK
~~~~~~~~~~~~~~~~~~~~

The example ``vendorx_on_intm4tm2`` draws its die and runs to its end. It fails
when a check stops, instead of printing ``PASS`` before.

The VS Code extension
~~~~~~~~~~~~~~~~~~~~~

The page of a run shows less at once: what you need to decide stands open, the
rest is under Details. A line in the signature form says what is still missing
before you can sign. At the foot of the page, "Commands" lists the commands that
the page's buttons ran, with how each one ended.

Compatibility with v2026.12.1
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Runs.** You can read a run that an earlier release finished, but not check it
again: ``verify-run`` refuses it. ``verify-status`` still names ``verify-run``
for such a run; ``verify-run`` then stops and says what to do. A run now needs
one more check, and a result counts only for the list of checks it was made
with. So ``verify-status`` shows every result of such a run as ``STALE``, and its
gates ask to be signed again. This alone does not make the
earlier results wrong; "Results to check again" names those that can be. To keep
the run as it is, use the container of its own release. To go on with this
release, start a new run. Finish a stopped run with the release it began with,
or start it again.

**Take the image, the examples checkout and the VS Code extension of the same
release.** The release lock of v2026.12.1 names another pin set, so
``run.sh --examples`` refuses this image with it.

**Layouts are not the same byte for byte.** The seal ring's text holds the
version of the interposer PDK, so the hash of every new interposer layout
differs from v2026.12.1, also when nothing else changed.

**Scripts.**

- ``verify`` and ``verify-open`` print the first 12 characters of a hash, not 8
  or 16. ``--json`` is as before.
- A signature that is no longer valid "no longer holds"; before, the gate "is
  dropped".
- The result line of the interposer's LVS, ``INTERPOSER_LVS_RESULT``, ends with
  a new field, ``device_errors=``.
- A die build has one step more, so the numbers of the step folders after it go
  up by one.

Changes in earlier preview releases
-----------------------------------

v2026.12.1
~~~~~~~~~~

New were Verilog and SPICE dies in one simulation, capacitors, inductors and
resistors placed on the interposer, a check of a board you edited without a new
run, and a floorplan you can edit in VS Code.

*Results to check again*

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

*Co-simulation (chiplet-cosim)*

**Verilog and SPICE dies together.** You can simulate Verilog dies together
with SPICE dies: ``chiplet-cosim run cosim.yaml --document system.chiplet
--work runs``. The page on mixed simulation shows a whole example
(:doc:`/tools/14_mixed_simulation`) and lists the limits. The image holds the
simulator, so there is no path to set.

With model files other than those v2026.12.1 was tested with, the run gives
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

*The flow (packaging-flow)*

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

*The router (interposer-pnr)*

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

*The die flow (chiplet-die-flow)*

On ihp-sg13cmos5l the ``Chiplet`` flow builds a die with the PDK's flip-chip
pad, ``bondpad_fc80_sg13cmos5l``. A run that uses such a die stops at the
assembly LVS with an error, because the pad draws no shape on the layer that
the check reads. No fab file is written.

The example die ``CF_IO`` (``examples/io_die``) now meets the density rules of
ihp-sg13g2. Its gate layer covered 14.49 % of the die, and the rule asks for at
least 15 %. The build recorded this and went on. The layer now covers 16.38 %,
and a build with a density finding now ends with an error, although it still
writes the ``final/`` folder; do not use the die in it. Only fill shapes on this
layer changed. If you built this die with an earlier release, build it again and
start a new run of the system that uses it.

*The interposer PDK (OpenIntM4TM2)*

The LVS of the interposer extracts ``inductor2``, ``inductor3`` and ``tfr``.
The two ends of a coil are now separate nets, so give each end its own name.
The deck always runs flat, and the verdict can change for a layout that ran in
deep mode.

*The KiCad export (Chiplets-KiCad-Plugin)*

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

*The die handout and the connection sheet (gds2kicad)*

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

*The VS Code extension*

The new tab "Open the floorplan" draws a design's carrier, its dies and their
pads before any run. You can move and turn the dies there with the mouse or the
keyboard. Nothing is written until you press "Write changes". It also shows the
devices on the interposer; those can be selected but not moved.

The run page says at the top what holds a run back: the die that is not ready,
the step that failed with its log and message, or the gate that cannot be
signed yet and why. When the run's board file was changed after the run checked
it, the signature form says so, because the layout you sign does not have that
change.

*Chiplet Studio*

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

*The image (ADK-Tools) and the ADK*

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

*Compatibility with v2026.12*

**Finish and verify a run with the release that made it.** v2026.12.1 starts
the interposer DRC in another way, so a run checked and signed with v2026.12
reads that check as ``STALE`` there and ``verify`` no longer passes it, although
its files and signatures are unchanged. A run of v2026.12.1 reads the same way
in v2026.12.

**Take the image, the examples checkout and the VS Code extension of the same
release.** The examples' release lock of v2026.12 names another pin set, so
``run.sh --examples`` refuses the image of v2026.12.1 with it. The extension of v2026.12
does not open a run made with v2026.12.1; the newer one opens your older runs.
The floorplan needs tasks that a folder set up with v2026.12 does not have:
move its ``.vscode/tasks.json`` away and run ``bin/adk-vscode`` with that
folder to write the tasks again.

**Files that v2026.12 refuses:**

- a run started with ``--reuse-from`` (manifest version 7);
- a sign request or answers file written by v2026.12.1 (version 3);
- a ``.chiplet`` with devices on the interposer (format 1.6) or with a supply
  drop limit (format 1.8), when it is given to the flow. v2026.12.1 accepts
  the limit, but no step of its runs uses it;
- the technology package of its interposer PDK (schema 1.5);
- a die folder whose contract is version 1.3, in the die handout;
- the record of a mixed simulation (version 0.16), in ``chiplet-cosim
  run-status``. v2026.12.1 reads the old records.

**Files that v2026.12 opens but does not understand.** It reads the assembly
written from a design with devices with only a version warning, leaves the
devices out of the routing and of the connection sheet, and can draw wires over
them. Use v2026.12.1 or later for such a design.

**Scripts.** ``verify`` says ``checkpoint 1`` where it said ``level 1``. The
JSON keys keep their names; a script that matches the text must be adapted.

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

A finer bump method on an interposer of your own
    The check of the interposer layout, ``adk-verify-carrier-drc``, leaves the
    bump spacing and pitch to the assembly DRC when a die's method allows less
    than the interposer's own rules. It does so only for the rules of IntM4TM2.
    On another interposer it reports a correct layout as faulty, with that
    interposer's own bump rule. Whether the bumps keep their method's limits is
    what ``IXN.b`` and ``IXN.e`` of the assembly DRC tell. No layout is passed
    that should fail.

The assembly DRC stops on a single die from ``blackbox_chiplet.py``
    The manifest that the script writes does not name the cell of the die, so the
    assembly DRC exits ``2`` and gives no verdict. In the die's record in the
    ``.boundaries.json`` file, add the key ``cell`` with the name of the die's top
    cell, for example ``"cell": "ACME_PHY"``. The check then runs to its end. On
    one die alone it checks only the die's area: overlap and spacing need a
    second die.

A die whose pads do not fit its connection method is not found
    No check compares the pads of a die with the connection method in its
    ``CONNECTION`` field. A die with the pad for solder bumps passes a complete run
    with a copper-pillar method, and a die with the pad for copper pillars passes
    one with solder bumps, although neither fits. So do not change only the
    ``CONNECTION`` field of a die. Compare its pads with the method yourself before
    the run: ``bondpad_fc80_sg13g2``, ``bondpad_fc80_sg13cmos5l`` and
    ``bondpad_fc92_gf180mcu`` are for ``sbump_sac305``, ``bondpad_cp35_sg13g2`` is
    for ``cupillar_opt1``. The name of the pad is ``name`` under ``pad_master`` in the die's ``build-record.json``. For
    a die from elsewhere, ask its maker which kind of bump its pads are made for.
    Most of our example dies use pads made for bond wires. No rule we know says
    whether a copper pillar or a solder bump fits such a pad.

A new system file for dies with solder bumps stops at the router
    ``packaging-flow edit`` writes the routing technology and the adapter for
    copper pillars into every new system file for IntM4TM2, from a sheet or from a
    pin table, also when the dies state ``sbump_sac305``. ``validate`` does not say
    so. The run checks the dies first and then stops at the route with
    ``attachment anchor mismatch``. Before the run, change the ``route`` line under
    ``flow`` by hand:

    .. code-block:: yaml

        route: {tech: ihp_sg13g2_intm4tm2_rdl2_sbump, interconnect_adapter: ihp_sbump}

    Nothing wrong has been drawn when the run stops.

A script that calls KiCad's ``ExportBoardToChipletFile``
    ``ExportBoardToChipletFile`` gives every flip-chip die the method
    ``cupillar_opt2``, whatever its ``CONNECTION`` field says. Use
    ``chiplet-export``.

Nix reports a mismatch in ``narHash`` for LibreLane
    This can happen on a computer that fetched the same LibreLane commit with
    git before: Nix remembers that copy and does not look at the archive again.
    Move the files ``~/.cache/nix/fetcher-cache-v*.sqlite`` away and run the
    command again. Nix writes them anew.

The image's source build needs one more public repository
    Building the tools image yourself compiles OpenVAF from source. That also
    needs a public fork of one of its libraries, which OpenVAF's own sources
    name. If the fork cannot be reached and your Nix store does not hold it yet,
    the build stops there. The finished image does not need it.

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

A route with one CPU stops with ``DRT-0623``
    OpenROAD's detailed router needs two threads. With one CPU, or with
    ``OMP_THREAD_LIMIT`` set to ``1``, ``interposer-pnr route`` stops and writes no
    routes. Give it two or more CPUs: for the container, see ``ADK_CPUS`` and
    ``OMP_THREAD_LIMIT`` in :doc:`/install/01_container`.

The tests of chiplet-system-spec that start OpenROAD fail
    ``HCDP_STRICT_LIVE=1 python -m pytest -m live_openroad``, from the README in
    the ``description`` folder, ends with one failed test and four errors, and
    ``scripts/checkpoint.sh`` runs the same tests. Your installation is not the
    cause. The tests route two dies on one routing layer, and some wires then
    pass a pad of another net at 1.81 or 1.93 um, where the rule asks for 2 um.
    Since v2026.11.4 ``interposer-pnr route`` refuses such a route, because the
    DRC of the interposer would fail. The tests still expect the route to be
    accepted. A plain ``pytest`` leaves them out.

    If ``interposer-pnr route`` refuses your own design because of such gaps,
    route on two layers. Name ``ihp_sg13g2_intm4tm2_rdl2`` as the ``tech`` under
    ``route``, or, for solder bumps, ``ihp_sg13g2_intm4tm2_rdl2_sbump`` with
    ``ihp_sbump`` as the ``interconnect_adapter``. With the first name, both designs
    of these tests route without a gap. See
    :doc:`/tools/11_interposer_pnr`.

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

A run given a KiCad sheet refuses an edited board after ``--stop-after export``
    When you stop such a run with ``run --stop-after export`` and edit its
    board, ``resume`` ends with exit code 3 and ``HandEditDetected``. Stop the
    run with ``--stop-after sheet-review`` instead. From there, ``resume`` takes
    the edited board.

    If you have already met this, you can keep the run, although the message
    says that only a changed design and a new run help. Save your edited board
    outside the run, put the board back as the run made it and ``resume``. Then
    put the edited board in again and run ``packaging-flow check-board $RUN``
    (:ref:`Editing the wires of a run <tools/10_packaging_flow:Editing the wires of a run>`).
    This needs a copy of the board from before your edit. Without one, start a
    new run.

A die build with the ``librelane`` command can end with exit code 0 although LVS does not match
    This concerns a bond pad die that you build with ``librelane`` and the
    ``Chiplet`` flow. When LVS finds a difference, or gives no usable result,
    the command still ends with exit code 0. The end of its log says what LVS
    found, and ``chiplet.lvs-result.json`` in the run folder holds the verdict:
    only ``match`` is a match. In v2026.12.1 the project's ``run.py`` had the
    same fault; it now ends with a code other than 0.
    ``chiplet-die-flow build-die`` ends with exit code 0 as before, but it
    writes no ready die when LVS does not match.

LVS of a bond pad die on ihp-sg13cmos5l can take very long or not finish
    The LVS step can take very long or not finish, depending on the core. It
    then gives no result, and the die has not been checked. Look at the end of
    ``lvs-deck.log`` in the run folder's ``*-chipletflow-bondpadlvs`` folder.
    The comparison starts with the line ``Starting SG13CMOS5L LVS Comparison``.
    In our runs, one that finished gave its result three minutes after this
    line, and one that did not had none after 95 minutes. If there is no result
    30 minutes after this line, stop the run and treat the die as not checked.
    The results of the earlier steps stay in the run folder. With
    ``RUN_LVS: false`` the build finishes, but LVS has then not checked the die.

The timing model of a pad leaves out metal fill under it
    In two of our dies, drawn in ihp-sg13cmos5l, this fill adds about 16 fF to the
    66 fF of an 80 um pad, by calculation. A full plate of fill on each layer would
    add 28 fF. Add the part of the fill to the load you state for the port.

The timing of a die leaves out metal fill beside its own wires
    The loads that the flow reads from the layout do not count the metal fill
    beside the wires. In two of our dies, drawn in ihp-sg13cmos5l, this fill adds
    up to about 36 fF to a wire inside a die and up to about 47 fF to a wire
    between the two dies, both ends together, by calculation. Long wires get the
    most. Leave room for it in the loads, the edges and the hold times of your
    die.

A run inside the container builds only ihp-sg13g2 dies from their RTL
    A run does not tell a die build which PDK folder to use, so in the container it
    uses the one of ihp-sg13g2. A die on ihp-sg13cmos5l or GF180MCU that the run has
    to build stops before its first step. Build such a die first with
    ``chiplet-die-flow build-die --pdk-root`` (:doc:`/tools/12_chiplet_flow`), and
    place it in the system as a ready die.

A GF180MCU die built twice is not the same file
    Building the same GF180MCU die twice gives the same layout but not the same
    file, so a new build asks for its signatures again.

The LVS of a GF180MCU die does not compare the names of its pins
    The PDK's LVS rule file compares the circuits, but not the names of the die's
    pins. The die still counts as checked, and its ``build-record.json`` says
    ``"ports": "not_checked"``. The die build follows the metal from each pad to its
    core pin. No step compares the pin names of the core's netlist with those of its
    layout: if two are exchanged, the LVS can still end with "Netlists match".
    :ref:`A short script <gf180_pin_names>` compares them in the report of the LVS.

A die with octagonal or round pad openings has no die abstract
    ``packaging-flow die-abstract`` does not take a die with octagonal or round
    pad openings. The die flow's pads for solder bumps are octagonal and its pads
    for copper pillars are round. The floorplan in VS Code shows such a die with
    its size and without its pads. The message says to write the abstract with
    ``chiplet-die-flow die-abstract``, but that command refuses the die too. A run
    does not need this file. A run draws its own abstract of a die from another
    process, for rectangular and octagonal openings; it refuses round ones.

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

A signal that joins two dies cannot also have a pad of its own
    The system file gives each port of a die one place. A port in a bus or a link
    cannot also stand on an edge under ``external``, for example to bring the
    signal out or to probe it, and the file is refused. A supply rail is not
    affected.

``--reuse-from`` takes nothing from a relative path
    ``packaging-flow run --reuse-from runs/<stamp>`` runs every step again and
    does not say so. The results are right, only the time is lost. Give an
    absolute path: ``--reuse-from "$PWD/runs/<stamp>"``.

The current of the supplies is checked only in a run where at least one rail states a drop limit
    ``amps`` and ``current_density_ma_per_um`` set the width of a rail's wires. The
    number of vias where it changes layer follows from that width, not from the
    current. The run compares the current of the wires and vias with a limit only
    when at least one rail states ``ir_drop_limit_percent`` and the dies state
    their current. The rail's own ``amps`` are not read as the load.

``power-check`` can show a voltage drop that is too high
    OpenROAD uses only part of a wire that runs across the preferred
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
    locked to its image. Some values differ in this release. ``packaging-flow
    verify`` ends with exit 35 where the guide says |typical-01-verify-expected|.
    The second example states 5 mA on each rail, where its rows in the guide
    state |typical-02-rail-ma| mA.
    The router draws both examples differently now, so the number and the total
    length of the wire segments are not those of the guide. Both rails of the second example
    keep their width up to every pad: the route says ``met`` where the guide says
    ``met_except_pin_access``.
