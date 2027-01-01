packaging-flow
==============

.. include:: /common.inc
.. include:: /tools/_staged_engines.inc

``packaging-flow`` runs an assembly from one ``system.chiplet`` to a verdict.
It admits each ready die from its contract (or builds it with
:doc:`/tools/12_chiplet_flow`), places the dies and routes the carrier with
:doc:`/tools/11_interposer_pnr`, writes the interposer and assembly GDS, runs
the DRC decks, the terminal map and :doc:`/tools/09_assembly_lvs`, and halts
for a person's signature at up to four checkpoints on the way. Everything it does is
recorded in a manifest that ``packaging-flow verify`` recomputes from the files
on disk.

It is meant for chip and package designers putting several dies on one carrier,
and for anyone bringing up a new die technology or interposer who wants the
same checks on their own design. The technology, the dies and the carrier come
from the input file and the registries it names, not from the flow. At this
release those cover dies in IHP SG13G2, IHP SG13CMOS5L and GF180MCU on the IHP
IntM4TM2 interposer.

Version |packaging-flow-version| ships in the ADK-Tools image as the ``packaging-flow`` command.
It is licensed GPL-3.0-or-later.

.. warning::
   packaging-flow is part of the |current-status|. Its subcommands, run layout
   and messages may still change between versions; its exit codes are never
   renumbered. A verdict covers only the checks the run lists, a signature is
   a review and not a qualification, and nothing it writes is a sign-off for
   fabrication.

This page covers ``run``, ``resume``, ``status``, ``map``, ``validate``,
``verify``, ``verify-status``, ``verify-run``, ``verify-sign``, ``sign-request``,
``verify-accept``, ``verify-open``, ``review-copy``, ``review-levels``,
``review-texts``, ``views``, ``net-pins``, ``summary``, ``check-board``,
``edit``, ``sheet``, ``place``, ``compare-nets``, ``gds-xor``, ``die-abstract``,
``floorplan-data``, ``device-facts``, ``device-geometry``, ``lvs-bundle``,
``lvs-verify``, ``fab-file``, ``state`` and ``tasks``.
``packaging-flow --help`` lists every subcommand of the version in your image, and ``packaging-flow <command>
--help`` its options.

Where it runs
-------------

packaging-flow runs inside the image (:doc:`/tools/07_adk_tools_image`). It
starts the other tools from ``PATH``: ``interposer-pnr``, KLayout,
``chiplet-export``, ``adk-verify-carrier-drc``, ``assembly-lvs``, and
``chiplet-die-flow`` when a die is built in the run. A run names a tool it
cannot find before the stage that needs it starts. It finds the ADK, the
interposer PDK and the interconnect PDK through ``ADK_ROOT``,
``INTERPOSER_PDK_ROOT`` and ``INTERCONNECT_PDK_ROOT``, which the image sets;
:doc:`/install/03_environment` describes the discovery chain. A run starts only
from a file inside the workspace, ``/work`` by default (``--workspace``).

A die can enter a run in two ways. A ready die, built elsewhere, is a folder
with its layout, pin list, build record and die contract, as
``chiplet-die-flow emit-ready-die`` writes it, and is admitted from that
contract; :doc:`/tools/12_chiplet_flow` describes one. A die built in
the run goes through ``chiplet-die-flow build-die`` and LibreLane, which the
image carries for IHP SG13G2 only.

The image installs packaging-flow's ``console`` extra, so ``run`` and
``resume`` also show their progress in the terminal.

The examples in :doc:`/examples` drive every step below block by block, and
``two_die_echo_shifted_gf180`` is the one this page follows. The commands use
the shell its README's second block sets up: ``EX`` is the example folder under
``/work``, ``RUN`` is the run folder a run prints, and ``WD`` is ``$RUN/run``,
the folder the stages write into. That block also points
``INTERCONNECT_PDK_ROOT`` at the example's own registry copy.

Checking the input
------------------

``validate`` reads a ``system.chiplet`` without running anything:

.. code-block:: bash

    packaging-flow validate $EX/system.chiplet

It prints one line per finding, ``[SEVERITY PFL-xxxx] file:line: message``,
then a count of the lines that refuse a run, the notes, and the ports no net
accounts for. It writes a pre-run map to ``.packaging-flow/map.json`` beside
the file. A refusing line here is one a run would stop on. A line that says a
check did not run is a warning. Correct the reason it names and validate again.

A run
-----

.. code-block:: bash

    packaging-flow run $EX/system.chiplet --tier full --view-store "$ADK_DIE_VIEWS"

The run makes a new folder, ``runs/<UTC time>/`` beside the file, prints
``run folder: <path>`` before its first stage, and writes its stages into
``run/`` inside it. A run never reuses a folder, and no command runs one chosen
stage again in the same run: the way on is a new run. The one exception is a board whose wires
you edited, which ``check-board`` takes into the same run (`Editing the wires of
a run`_).

``--tier`` is ``hermetic``, ``smoke`` or ``full`` (the default). The examples
run ``full``; the shorter tiers are for testing the flow itself.
``--view-store`` names the store of die views the co-simulation check reads
(chiplet-cosim's ``select`` and the ``sim`` check kind), pinned with its tree
digest. Dies are admitted from their contracts, not from this store. For a
``system.chiplet`` it defaults to ``$ADK_DIE_VIEWS`` when that is set, and
otherwise to an empty store under the verification root. ``--admitted-by`` names
the role that admits a die built elsewhere, never a person's name. ``--skip
CHECK`` leaves a check out, for iteration only: ``verify`` then exits 17 and
the run is not green.

``--route-rounds N`` (1 to 64) sets how many times the detailed router may go
over the design to remove its rule violations. Without it the router uses its
own number, 5. A dense design can need more, and takes longer. The run records
the number and ``resume`` uses it again. Only a technology that routes on two or
more layers takes this option.

``--no-review`` passes the four gates without stopping. It exits 25 when every
check held and 26 when some did not or a step was not run.
Such a run is signed by nobody: it cannot be signed later, verified or sent to
the fab. To review the design, run it again without ``--no-review``. It does not
go together with ``--skip``.

The run is a fixed list of stages. The ones you see in ``status`` include
``spec``, ``elaborate``, ``links-check`` (when the file names the links of your
simulation, :ref:`cosim_links_from_rtl`), ``power-statements`` (when a rail states
``ir_drop_limit_percent``), ``terminals``, ``admit:<instance>`` (or ``build`` and
``emit`` for a die built in the run), ``cosim-select``, ``place-check``,
``bumps``, ``route``, ``power-check`` (when a rail states
``ir_drop_limit_percent``), ``routed-geometry``, ``net-pins``, ``export``,
``report``, ``schematic``, ``connection-sheet``, ``signoff-check``, ``gds``,
``interposer-drc``, ``drc``, ``terminal-map``, ``assembly-lvs``,
``package-drc`` and ``verdict``, in this order, with a
``halt:<gate>`` row at each checkpoint. A design finding before a checkpoint
does not stop the run: it is recorded on its row, and the run is not green.
Some failures do stop it at their row, among them: links that differ from those of
your simulation, a placement or a bump that is refused, a route that leaves a net open or two nets closer than the layer's
spacing rule (:doc:`/tools/11_interposer_pnr`), a supply rail over its drop
limit, with too much current in a wire or via, or with no result, a seal ring with something too close to it, and a
metal fill that cannot meet the density rules (see `The layout`_).

Placement works to the registry's ``ASM_b`` and ``ASM_g``, so a run that
dispatches the assembly DRC deck refuses an interposer adapter that overrides
either to a different value (:ref:`placement and adapter overrides
<adk_placement_overrides>`).

The layout
----------

The ``routed-geometry`` row has interposer-pnr write every net's wires and
vias as the flow routed them, with the placed dies and the carrier's metal
stack, into ``pnr/routed-geometry.json``, and the I/O pads beside it into
``pnr/routed-io-pads.json``. The ``gds`` row composes the interposer and
assembly GDS from that document when the signoff check reads the board as
drawn (``as_drawn``). When a person edited the board after the flow sent it
(``edited_as_sent``), the row composes from the board instead. Any other word,
or a signoff-check record that is missing or does not read, refuses the row
before it draws anything (``CompositionRefused``). The row records which of the
two it used in its ``composition`` fact. The run no longer writes or checks a
HyperLynx ``.hyp`` file: when the layout is composed from an edited board, the
exporter can still leave one beside the draft ``.chiplet``, and the run does
not record it. Within one run
``resume`` checks and draws the board once: it does not take a board edited
after ``gds`` has run. ``check-board`` does (`Editing the wires of a run`_).

The flow draws the seal ring and the metal fill only on a design that names the
profile of its wire-bond pads: in the ``external`` block of a
``system.chiplet``, or as ``io_profile`` in a ``spec.py``. Pads without a profile
are not enough. Without a profile the run can still end with every check held,
but its interposer is not finished for fabrication: it has no seal ring and no
metal fill, and the density rules were not checked. For an interposer in
IntM4TM2, add the ``external`` block with a profile and the pins and rails on
each edge. In a ``spec.py``, name the profile in ``io_profile``, and give the
interposer its ``io_pads`` if it has none yet.

On a design whose ``external`` block names a profile, the ``gds`` row also
fills the carrier's metals and reads the fill's density report. When the fill
cannot meet a metal's density rule, the row fails and the run stops at that
row (exit 1). It prints
one line per metal, for example ``gds: the metal fill could not meet the
density rules on Metal4: <n> % is covered, below the allowed <lo> to <hi> %``,
then what usually causes it: dies covering too much of one area, or wires
drawn too densely in one area. No signature waives it. For too little metal it
says what you can do. If the design states ``fill_keepout``, set smaller widths
there and run again. They leave more room for fill, but bring it closer to the
wires, which adds capacitance to them. Otherwise move a die. That also moves the
wires, so it can help or make it worse. ``verify`` refuses such a run with the same text. A report the row
cannot read is recorded as a tooling failure, not as a statement about the
design.

Checkpoints and signatures
--------------------------

A run halts at four gates in turn: ``die:<instance>`` (one per die), then
``interposer``, ``assembly`` and, for a system with an external interface,
``external``. ``verify`` reports them as
``checkpoint 1`` (chiplet) to ``checkpoint 4`` (external). At each halt the run exits 2
with a ``GatePending`` line that names the gate and the command that signs it.
A halt is not a failure. A later run of the same design reuses a gate's
signature while what it signed is unchanged: ``map`` names each gate it reused
and the run that signed it, and the run halts at the first gate whose signature
no longer holds. The external gate keys the terminal map by its content, not
its raw bytes, so a run in another folder keeps that gate's key.

What you sign at each checkpoint:

#. **Dies.** You sign that these are the dies you meant to use, on the supplies
   you expect.
#. **Interposer.** You sign the part that gets fabricated: where the dies sit on
   it and how its metal is routed. If the design names the profile of its
   wire-bond pads, the pads, the seal ring and the metal fill are already drawn
   here.
   At this release the checklist here also asks whether each die's thickness is
   correct.
#. **Assembly.** You sign the whole: each die mounted as you meant, and every
   pin joined to the pin you meant.
#. **External interface.** You sign how the interposer connects to the outside:
   which signal each bond pad carries, on which edge, and whether the pads suit
   whoever will bond them.

In a new run, a change to the connections that moves no wire and renames no net
keeps the interposer's signature; the assembly has to be signed again. If the
change moves a wire or renames a net, both have to be signed again. These lines
also ask for both signatures again, even when no wire moves: the position,
thickness and attachment of a die; the interposer, its technology registry and
its devices; the settings for the route and for the fill; and the width or
current stated for a supply.

.. code-block:: bash

    packaging-flow map $RUN
    packaging-flow verify-run $RUN --gate die:U1
    packaging-flow verify-sign $RUN --gate die:U1
    packaging-flow resume $RUN

``map`` shows where the run stands and what each gate waits on.
``verify-run`` runs the gate's checks that have no valid result yet, keeps the
other results, and ends with the gate's sheet. ``verify-sign`` prints the gate's
sheet and, at a terminal, asks each checklist item, then for the gate's key,
your role and your name; a ``no`` signs nothing. A failing check of a kind that
allows it may be waived there, with a reason. The waiver holds for that check
only. When the check runs again on other inputs, rules or tools and fails, the
gate asks to be signed again. ``resume`` continues the run once every gate the
halt waits on is signed, and halts at the next one.

Before it looks at the gate, ``verify-sign`` reads every signature record filed
under the signatures folder. A record that does not read is refused first,
whatever gate you name, and the message says to restore it as it was filed or
move it out of ``signatures/`` and sign its gate again. When a die gate the run
recorded as signed has no record filed at its path under its key, every gate of
the run is refused, not only that die's: either the signatures folder is not
the one the run was signed in (check ``--root``), or the record or the run's
``manifest.json`` changed after signing. Nothing is signed in either case.

Every new run signs at signing version 2. A gate signed only at a lower
signing version than its run's is asked again: ``map`` gives it the reason
"Signed before the review changed.", and its halt leads with that reason
before asking you to sign it again. This packaging-flow cannot check a
signature filed at a newer signing version: every gate of such a run reads as
having no key, and the message says to use the packaging-flow that signed it,
or a newer one.

Away from a terminal, ``sign-request --gate <gate> --answers <file>`` writes
the gate's request, ``$RUN/requests/<gate>.json``, from the run's map and your
answers file, and ``verify-sign --answers <request>`` signs from it. Nothing is
waived away from a terminal, and a request whose channel is a script is
recorded as signed by a script, not reviewed. The channel is what the request
states: the record does not prove who signed.
``verify-accept`` signs a die gate whose die needs a person's acceptance.

Before the interposer signature, look at the layout. At that halt the run
names the interposer's layout, and ``verify-open`` opens it in KLayout:

.. code-block:: bash

    packaging-flow verify-open $RUN layout interposer.layout

The layout is drawn from the routed geometry, or from the board when you
edited it (``edited_as_sent``). In that case the halt says so. It also says
that the route report, which the review's routing item opens with the layout,
was written before your edit: the routing you accept is the one in the layout.

When the layout is drawn from the routed geometry, the interposer signature
covers the layout and those wires, not the board file. If someone changed the
board after the run checked it, the change is not in the layout.
``verify-sign`` says so before its first question, and how to use the change or
go on without it. If you sign without it, the run stops at the assembly until
the board it checked is back.

A run signed at version 1 is reviewed on the board: at that halt the run copies
it under ``$RUN/review/board/``, and ``verify-open $RUN board
interposer.board`` opens it in KiCad. Close KiCad without saving. The
signature binds the board's bytes under ``run/pnr/``, and a save changes only
the copy, which ``verify-open`` then refuses as moved. ``review-copy <board>
<folder>`` makes another copy wherever you name. To change the board on
purpose, see `Changing the design`_.

At the assembly review, ``verify-open`` opens the assembled system in Chiplet
Studio. For a run of a ``system.chiplet`` it opens view only, since the file it
shows is written from yours: make changes in the ``system.chiplet``.

.. code-block:: bash

    packaging-flow verify-open $RUN studio assembly.chiplet

The run also draws the system's connection sheet, in its ``connection-sheet``
row right after the system schematic: the dies with their pins, the wires to
the net labels, the no-connect marks and the carrier pads, as on the KiCad
sheet, with the assembly name and the digest of its ``.chiplet`` in the title.
It is one SVG picture, ``pnr/<name>.draft.connection-sheet.svg`` under
``run/``. ``verify-open`` prints its path and opens nothing:

.. code-block:: bash

    packaging-flow verify-open $RUN connection_sheet assembly.connection_sheet

Open the file in a web browser, or in any program that shows SVG pictures.
The assembly review opens it (checklist item 3.1), and the assembly signature
binds it. A run signed at version 1 binds the review schematic instead. A name
the picture cannot hold stops the run at that row (``refused (undrawable_text)``) and says what
to rename. A sheet larger than 8 MiB is still written, with a warning.

.. _packaging_flow_verify_status:

Reading what the checks say
---------------------------

``verify-status`` prints a sheet with every check the run needs and what each
one reads now. It runs no check and writes nothing, so you can use it at any
time:

.. code-block:: bash

    packaging-flow verify-status $RUN

On a run of ``two_die_echo_shifted_gf180`` that has reached its verdict it
prints:

.. code-block:: text

    Run r3-20261225-120828-full: the checks it needs before it can be signed, and
    what each one reads now.
    Ready to sign: every check passes.

      result        check, and where its result comes from

    Die U1 (top cell CF_DRIVER_LS, layout 2bd69dec084d)
      PASS          DRC, measured by the flow; the die's build record agrees
      PASS          LVS, declared by the die's build record
    Die U2 (top cell CF_ECHO_CX_BONDPAD, layout 29e259762bba)
      PASS          DRC, declared by the die's build record
      PASS          LVS, declared by the die's build record
    Interposer
      PASS          DRC, measured by the flow
    Assembly
      PASS          DRC, measured by the flow
      PASS          LVS, measured by the flow
    System
      PASS          seal ring and density DRC, measured by the flow
      PASS          terminal map, measured by the flow

    Die gates: U1 and U2 are done.
    Final signature: none yet; it comes after the last checks.
    For what each check covers, its attempts and its records: add --verbose.

The second line says whether the checks allow a signature and, if not, why.
Each row then gives the result, the check, and where the result comes from.
"Measured by the flow" means that the check ran in this flow. "Declared by the
die's build record" means that the flow did not run it: the result is what the
die's supplier wrote down.

The sheet of a run signed gate by gate closes with the gates that are signed, the
ones that have to be signed again, and the ones not signed yet, for example
``Signatures: U1 is signed; Interposer has to be signed again; Assembly is not
signed yet.`` ``map`` shows the signature of each gate too.

A row that is not a ``PASS`` has lines under it that say why and what to do
next, with the command to use:

- ``MISSING``: the check has not run yet on this design.
- ``STALE``: the result is from an older design, from other tools or from a run
  that needed other checks, so it no longer counts.
- ``FAIL``: the check found problems. Fix the design and run the flow again,
  or waive each problem when you sign, where the check allows it. A ``FAIL``
  that the die's build record declares cannot be waived: it needs a new die
  build, or a person who accepts the die with it, where that is allowed.
- ``NOT_DECLARED``: the die's build record has no result the flow can count. A
  person has to accept the die without it. For a die from a partner's package,
  the sheet repeats what the owner states about DRC and LVS. The flow does not
  check that statement.
- ``INCONCLUSIVE``, ``ERROR`` and ``UNRESOLVED``: the check gave no result. A
  gate with one of them cannot be signed.
- ``SKIPPED``: the run's plan leaves the check out. A gate with a skipped
  check cannot be signed.

``verify-status`` exits 0 when every check passes, and otherwise with a code
from 12 to 17 (`Exit codes and messages`_). It exits 1 without a sheet when it
cannot read the run. ``--verbose`` adds what each check covers and does not
cover, its attempts and its records. ``--json`` prints the status as one JSON
document. In place of a run folder, ``latest`` names the newest finished run in
``./runs``.

Reuse steps of an earlier run
-----------------------------

A run can take steps from an earlier run instead of running them again. Name
the earlier run's folder, or a saved state (:ref:`tools/10_packaging_flow:Sharing a saved state`),
with ``--reuse-from``:

.. code-block:: bash

    packaging-flow run system.chiplet --reuse-from "$PWD/runs/<stamp>"

Give the folder as an absolute path, as here. With a relative path this version
runs every step again and does not say so. The name of a saved state is not a
path and needs nothing in front of it.

In this version a run can take two kinds of step: the bump step, and each
die's build. A step is taken when its inputs, tools and settings are the same
as in the earlier run; a die's build is taken when nothing the build reads has
changed. A taken step's results are copied, each checked against the earlier
run's, and the run records where they came from. Every other step runs.

A run that took a die's build does not claim it built every die: ``verify``
exits 35 and says which die was taken and from which run. This is not a
failure.

A step runs again when anything it reads has changed, or when ``--rerun
<step>`` names it (repeat the option for more steps). A build that cannot be
reused runs again. Its row in the run's record says why, for example when a
tool it names is not in the image's tool table; ``reuse-report`` prints the
same reason. An earlier run of the same project at another path
gives nothing to take. ``packaging-flow reuse-report $RUN --from <earlier
run>`` reads the two runs and says, step by step, how their records compare.

When a run took steps, the sheet of every gate it asks you to sign carries one
line that says so. From an earlier run folder it reads:

.. code-block:: text

    Some steps of this run were not run again: {n} taken from run {run_id}, written by packaging-flow {version} with tool table {table_hash}. Their results are that run's. Sign only if you trust where they came from.

From a saved state:

.. code-block:: text

    Some steps of this run were not run again: {n} taken from saved state {label} (hash {state_hash}), saved from run {run_id}, written by packaging-flow {version} with tool table {table_hash}. Their results are that run's. Sign only if you trust where they came from.

To stop a run after a step and continue it later, name the step with
``--stop-after``:

.. code-block:: bash

    packaging-flow run system.chiplet --stop-after <step>
    packaging-flow resume $RUN

The run stops once that step has finished, exits 30, and prints "the run
stopped after <step>, as asked; resume continues it." ``resume`` continues
from the next step, as from any halt. A step the run does not have is refused
with the run's steps in order, and the last step cannot be named, since
stopping there is finishing. A resumed run finds the earlier run it took steps
from again; if that run is no longer under the project's runs folder, name it
with ``resume --reuse-from``.

A project's review texts
------------------------

The sentences a person reads at review and signing are packaging-flow's own by
default. A project can replace some of them with its own words, for example to
use its team's terms or its own language, by naming one review texts file in its
``system.chiplet``:

.. code-block:: yaml

    flow:
      packaging_flow:
        checks:
          template: workshop
          texts: review/our_texts.json

The path is relative to the folder of the ``.chiplet`` file and may not be
absolute. It may point outside the project with ``..``, so several projects can
share one file.

The file is JSON:

.. code-block:: json

    {
      "format": "packaging_flow.review_texts",
      "version": 1,
      "name": "our-team",
      "texts": [
        {"id": "3.1", "rev": 2,
         "text": "Every net joins the pins in our netlist, no wire swapped."},
        {"id": "why.2.2", "rev": 3,
         "text": "Our team signs timing and supply drop off separately."},
        {"id": "halt.routed", "rev": 1,
         "text": "the routed interposer waits: {open_command}, then {sign_command}."}
      ]
    }

``name`` is the short name a run shows for your texts: lower-case letters,
digits and hyphens, starting with a letter or a digit, at most 48 characters,
and not ``base``, which names the flow's own. Each entry replaces one text. A
text the file does not list keeps the flow's words. An entry whose text is the
flow's own is still checked, but changes nothing.

``packaging-flow review-texts --list`` prints every text a file may replace,
one per line: its id, its rev and the flow's text, separated by tabs
(``--json`` prints the same as one document). The ids are of three kinds: a
checklist item (``3.1``); an acknowledge line (``a3.1``), a consequence the
signer confirms before signing; and a sentence that is only shown, such as why
an item is asked (``why.2.2``), what a halt says (``halt.routed``), why a
review is asked again (``earlier.*``), why a signature no longer holds
(``dropped.*``) and how to open the connection sheet (``open.sheet_seen``).

The rev says which wording of the flow's text your entry was written against.
When packaging-flow changes the wording of one of its texts, it raises that
text's rev. A file that still gives the old rev is refused, with the new text
and rev in the message, until you reread the new text and write your entry
against it. A run never starts on the flow's words in place of an entry it
refused.

Some texts hold placeholders, a name in braces such as ``{open_command}`` that
the flow fills where it prints the sentence. Your text must carry the same
placeholders as the flow's, each written as a bare name in braces, and no
others.

An item is at most 15 words and 200 characters, with no braces; words are
counted between spaces. Any other text is at most 400 characters. Every text is
one line of visible characters, with no space at either end. Zero-width
characters, joiners included, are refused, so a script that needs them cannot
be used yet.

A file that breaks any of these rules, names an id the flow does not have, or
names one twice is refused with one line that names the file and, where one is
at fault, the entry. ``packaging-flow validate`` reads the file as a run would,
so the mistake shows before any run, and a run that meets it stops before it
makes its run folder.

When a run starts, it reads the file, records its digest with the run's other
inputs and keeps a copy beside its manifest, ``run/review_texts.json`` in the
run folder. Every view of the run reads that copy, so editing the file
afterwards does not change what the run shows. ``verify`` reports a hand edit
of the copy as it does for any other file the run recorded. If the copy is
edited, removed or no longer reads, the views show the flow's own words, no
gate of that run can be signed, and the views say why. When the file changes at
least one text, the status sheet names it in the line after the tool table.

An item or an acknowledge line is part of what a reviewer signs, so your
wording of it, and the file's ``name`` beside it, are bound into that gate's
signature: changing either asks for that review again. A shown sentence is
signed nowhere and moves no signature. At a gate that shows your items or
lines, ``sign-request`` takes answers under ``form`` only at version 2, which
carry the gate key the form showed; answers under ``script`` sign the gate key
the map shows.

Editing the texts file ends an unfinished run: ``resume`` refuses it, since its
inputs are no longer the ones it started with, so start a new run. If several
projects share the file, this holds for each of them.

``resume`` also refuses a run, with exit 4, when the technology package of the
interposer changed since the run began: its ``technology.json``, or the KLayout
layer sheet that file names. The message names the file. Start a new run.

The verdict
-----------

After the last signature, ``resume`` writes the verdict. Then:

.. code-block:: bash

    packaging-flow status $RUN
    packaging-flow verify $WD/manifest.json
    packaging-flow review-levels $WD $RUN/review

``status`` prints one row per stage. ``verify`` recomputes the manifest from
the files and prints its verdict, the tier, the dies built and admitted, then
one line per checkpoint. ``verify --json`` carries the verdict as one word, in
``verdict``. The verdicts are:

- ``OK``: every check that ``verify`` makes held, and every die was built in this
  run. It is not a fabrication qualification.
- ``not every die was built in this run`` (the word
  ``NOT_ALL_DIES_BUILT_IN_RUN`` in ``--json``): every check that ``verify`` makes
  and that applies held, but the run placed dies it did not build, so the
  all-dies-built verdict does not apply. It exits 35 and is not a failed run. It
  is what a run of ready dies
  expects: ``mixed_gf180`` expects ``verify: not every die was built in this
  run (tier full; built none; admitted U1, U2)``.
- ``FAILED``: at least one check did not hold on the files; each reason
  names one. It exits 1.
- ``NOT EVALUATED``, in ``--json`` only: ``verify`` did not complete, and the
  document says nothing about the run. Text ``verify`` prints no verdict then,
  only its one error line on stderr. It exits with the code of the refusal, 7
  for an internal error.

``verify-status`` shows each check whose findings a person accepted at a
checkpoint.

``review-levels`` fills ``$RUN/review/`` by checkpoint, ``1-chiplet/<die>/``,
``2-interposer/``, ``3-assembly/`` and ``4-external/``, with ``levels.txt``
naming each file and its digest. ``views`` draws one picture per gate whose
layout the run holds, into ``$RUN/views/``, with KLayout; it needs no
``kicad-cli``. A picture binds and signs nothing.

``net-pins $RUN`` prints, as JSON, each net of the run's ``design.chiplet``
with the die pins it connects and whether the metal routing drew it, with the
SHA-256 of ``design.chiplet`` and ``pnr/routed-geometry.json``. It writes
nothing unless ``--write`` is given, which also writes the JSON, or the
refusal, to ``$RUN/views/net-pins.json``. A refusal is one line on stderr and
exits 1.

``fab-file`` writes the carrier GDS that would be sent to the fab, from a
completed run whose ``interposer-drc``, ``drc`` and ``package-drc`` rows
passed: it removes layers outside the technology's set, checks the top cell,
grid and database unit, and runs the carrier and package decks again on the
result. Anything else is refused. A failed DRC row is refused even when a
person waived it at its gate. The run's check plan must also require every DRC
check the flow has, the die DRC among them: one the run's checks section
removed or replaced, or one that was skipped or informative, is refused as
``FabDrcNotInPlan``, which names each one. A run whose interposer was not
compared with the netlist is refused too, as ``FabInterposerNotCompared``. Every
shipped template keeps all DRC checks. ``fab-file`` is not a fabrication approval.

``summary $RUN`` prints what the run folder records: the run, its gates, files,
pictures and steps. The run writes the same text to ``summary.md`` in its
folder. ``--check`` says whether that file still matches the files it was
written from (exit 27 or 28 when it does not), ``--write`` writes it again, and
``--diff <run>`` says what differs from another run. Nothing reads
``summary.md`` back.

Each check is read as one status word: ``PASS``, ``FAIL``, ``INCONCLUSIVE``,
``ERROR``, ``UNRESOLVED``, ``NOT_DECLARED``, ``NOT_AVAILABLE``, ``MISSING``,
``STALE``, ``SKIPPED``, ``CURRENT`` or ``WAIVED``. Only a ``FAIL`` of a kind
that allows it can be waived.

Assembly LVS in a run
---------------------

The ``assembly-lvs`` row derives the resolved input from the run's own records,
writes it to ``out/assembly-lvs/resolved.json``, runs ``assembly-lvs`` on it
and keeps its report at ``out/reports/assembly_lvs.json``.
:ref:`The flow-run mapping <assembly_lvs_flow_run>` on
:doc:`/tools/09_assembly_lvs` says how the nine assembly-lvs states read as the
four flow words, what a match does not claim, and how ``lvs-bundle`` and
``lvs-verify`` repeat the check on a completed run's copies.

.. _packaging_flow_black_box:

Dies of a technology the flow has no tables for
-----------------------------------------------

A die of a process the flow has no layer sheet, pad-layer row or design-rule
deck for can still be placed. It enters as a ready die (its four files:
layout, pin list, build record, die contract), built elsewhere, under an
admission: a small JSON file beside the system file with three keys,
``reason``, ``scope`` and ``not_verified``, named on the die's row as
``admission:`` (format 1.4 of the system file), and a run started with
``--admitted-by <role>``. The role is kept in the run's manifest, never in the
file; give a role, not a person. A die from a partner's package
(:doc:`/formats/09_partner_die_package`) enters this way.

Its technology is the id its contract states, and the system file declares
nothing else of it. The attachment method on the die's row must list that id
among the die processes it attaches; the shipped registry lists ``sg13g2`` and
``sg13cmos5l``, so a die of another technology needs a registry row that names
it (the ``registry:`` key of the system file points the run at a registry
folder of your own). A method that does not list the die's technology refuses
at the first stage, before anything is built.

The die's own layout is never composed into the assembly: its layer numbers
would land on the carrier's layers of the same number and every deck would
read them. The admit stage writes an abstract instead, from the contract and
the pin list alone: the outline, and each pad opening with its name, shifted
into a layer window of the run's own (one window per such
technology, from layer 3000 upwards, recorded on the admit row). It draws
rectangular and octagonal openings. Placement,
routing, the exported board and the assembly LVS read that abstract; the
layout stays an input of the admission and of the run identity only. The
assembly LVS maps the die on the one pad pair its openings name.

The admit row records the contract's facts, the build status its record
states (``partner-declared`` for a die from a partner package, not qualified)
and that the die's internals are not claimed. The run itself completes, but
``verify`` never reads it as verified, because a placed die was not built by
this run: it prints ``die <instance> internals: unverified; admitted`` and
ends with "not every die was built in this run", reason (g).
The die gate is accepted by a person (``verify-accept <run> --gate
die:<instance>``), whatever its checks read; a checks template that drops a
die check never lets ``verify-sign`` sign it instead.

The refusals you will meet:

- A die row without an admission, or a run without ``--admitted-by``, refuses
  at the admit stage (``ReadyDieRefused``).
- A contract that states no ``process.technology`` refuses when the system
  file is read.
- A method that does not list the technology refuses before any build
  (``DieProcessRefused``).
- A contract with a round pad opening refuses at the admit stage. The message
  names the pad and the shapes the run draws.
- A run can hold at most 29 such technologies, one layer window each.

``verify-open <run> layout die.layout:<instance>`` opens the admitted die's
layout in KLayout with the pad sheet, the layer sheet of the shared pad
vocabulary, since the die's own process has no sheet here.
``verify-open <run> abstract_over_layout ...`` shows the abstract over the
layout. The repository's test fixtures hold a frozen partner die, a package of
a fictional ``fx-pdk`` process and the four files the writer wrote from it, as
a complete worked input.

Editing the wires of a run
--------------------------

You can move wires by hand in the board of a run and have the layout and its
checks made again from it, without a new run:

.. code-block:: bash

    packaging-flow check-board $RUN

Edit the board file in the run, ``run/pnr/<name>.draft.kicad_pcb``, not the copy
in the review folder. Before you start, set KiCad's grid to the carrier's
manufacturing grid, 0.005 um on IntM4TM2. Wires can move within their own layer.
You cannot change the layers or vias of a net, move a die or a pad, or change a
net name, the board's outline or the supply mesh.

The command first checks the board. It refuses a net that is cut, a wire off the
grid and a wire narrower than its net needs, and a refused board changes nothing
in the run. This check does not find two wires that touch, which are found when
the layout is drawn, or two wires too close together, which the DRC after it
finds.

When the board passes, the run keeps the steps before it, makes the layout and
its checks again and stops at the first review that waits. The dies' signatures
stay valid. The interposer, the assembly and the external gate need a new
signature: the earlier ones are kept, but do not count for this board. What
showed the earlier board is renamed, not deleted, for example ``views/`` to
``views.draft-1/``; ``views $RUN`` draws the pictures again. ``net-pins``,
``power-check`` and the route report still describe the wires the router drew.

The wires you moved are in this run only. The ``system.chiplet`` holds no wires,
so a new run routes them again. ``check-board`` works on a run of a
``system.chiplet`` that this version made. It does not work on a run with a fill
keep-out, which is made from the wires the flow routed. Nor does it work on a
run with devices on the interposer (:ref:`release_known_issues`).

To edit the board before it is checked for the first time, stop the run there
with ``run --stop-after export``, edit it and ``resume``.
In a run given a KiCad sheet, use ``--stop-after sheet-review`` instead: after
``export``, such a run refuses an edited board.

Changing the design
-------------------

A run never rewrites its own records, and a hand edit under ``run/`` is
refused on resume (exit 3). Changes to the design go through commands that
record them:

- ``edit $RUN --board <copy>`` takes an edited copy of the run's board, and
  ``edit $RUN --sheet <file.kicad_sch>`` a saved system schematic, and writes
  the change into the ``system.chiplet`` the run read. The next run starts
  from it. A saved schematic is exported with ``kicad-cli``, the default, or
  one you name with ``--kicad-cli``. ``--native`` reads it with
  ``gds_to_kicad``'s own netlister instead, so no ``kicad-cli`` is needed;
  it goes with ``--sheet`` only, and not with ``--kicad-cli``.
- ``edit <file.chiplet> --sheet <file.kicad_sch> --list`` lists what the sheet
  would write into the file, writes nothing and exits 33. To write exactly that,
  run the command again without ``--list`` and with ``--base-sha256`` set to the
  hash the listing shows. A sheet drawn from an earlier state of the file is
  refused (exit 31). ``--take-sheet`` takes the sheet as the new design: without
  ``--list``, the first call shows the changes and the second one, with
  ``--base-sha256``, writes them. :doc:`/edit_connections` goes through this step by step, for
  KiCad, Xschem and Qucs-S.
- ``edit <file.chiplet> --table <pins.csv>`` sets the nets between dies from a
  table with the header ``die,pin,net``, one row per die pin. Rails, external
  pins and carrier nets stay as the file has them.
- ``edit`` with ``--sheet`` or ``--table`` on a path where no file exists makes
  the ``.chiplet``. ``--die ID=FOLDER`` names each die's folder, and
  ``packaging-flow edit --help`` lists the options for the technology, the
  external profile and the names.
- ``edit <file.chiplet> --param ID.NAME=VALUE`` sets a parameter of a device on
  the carrier, in the unit the device states. The value is checked against the
  device's ranges and the technology package's own check before anything is
  written.
- ``edit <file.chiplet> --move ID=X,Y[,ROT]`` sets a placed die's position, in
  um in the carrier frame the file states, and optionally its rotation (0, 90,
  180 or 270). Repeat ``--move`` for several dies:
  every move is checked together, as ``place`` checks a file, before anything
  is written. On a carrier with no size the dies are shifted together to the
  margins, so their positions relative to each other are the ones you asked
  for. It prints the reasons and the diff, writes the file, keeps its working
  files under ``edits/<UTC time>/`` beside it, and ends with ``wrote <file>
  (sha256 ...); start a new run of it``. A die without a position yet is
  refused: run ``place`` first. A placement the placer refuses exits 22, and
  nothing is written.
- ``place <file.chiplet>`` asks interposer-pnr to place the dies the file
  leaves without a position, size the carrier when the file gives no size, and
  put each unplaced external pin on an edge. It writes the result into the
  file, prints why each number is what it is and the diff, and keeps its
  decisions under ``edits/<UTC time>/`` beside the file. ``--again`` places
  every die again. When the file names no external profile, ``place`` may turn
  a die. With a profile, a die that has a place keeps its ``rotation``, and an
  open die gets 0 degrees or the turn of such a die; ``--again`` places every die
  at 0 degrees. To turn a die yourself, use ``edit --move ID=X,Y,R``. Placement is
  a proof of concept (see :doc:`/tools/11_interposer_pnr`).
- ``compare-nets <file> <reference>`` compares the nets of two files; it exits
  0 when they agree and 21 when they differ. ``--connections-only`` leaves out
  where things are placed and how the dies are attached: use it when a file's
  dies are not placed yet. ``--links-only`` compares only which die pads are
  joined to each other, for a reference read from your simulation
  (:ref:`cosim_links_from_rtl`).
- ``gds-xor <a.gds> <b.gds>`` says whether two layouts draw the same geometry,
  for example a layout before and after a change. It compares every layer
  either file holds, flattened through the hierarchy, by the XOR of its
  shapes; a layer in one file only differs as a whole. ``--tolerance-dbu N``
  (an even number, default 0) drops a difference up to N database units wide,
  ``--cell`` names the cell when a file has more than one top cell, and
  ``--json`` prints the answer as a document. Texts are not compared. It prints
  each layer that differs with its area and box, then whether the digests of the
  two files' canonical forms are equal, which it does not grade. It exits 0 when every layer
  holds and 24 when one does not. It reads the two files only, not a run.

After a placement, ``place`` and ``edit --move`` also draw it as a picture,
``placement-view.svg`` in the same ``edits/<UTC time>/`` folder, and end with
``Placement picture: <path>. Open it in a web browser, or in any program that
shows SVG pictures.`` The picture shows the carrier with its size, each die
with its id, size and turn, and the external pads by edge, before any routing.
It binds and signs nothing. When it cannot be drawn, the last line says why,
and that the placement was written, or that it is unchanged.

In VS Code, the design's map (open the design's item in the Runs
view) shows the newest placement picture, with its path under it, while it
matches the design's ``.chiplet`` as it is now. Once the ``.chiplet``
changes by hand or by an edit that draws no picture, it shows none until
``place`` or ``edit --move`` draws a new one. When it cannot show it, it says so in the picture's place: "<file>
is the newest placement picture, but it cannot be shown here. Open it in a web
browser. If a new place gives the same, report it." For a picture larger than
8 MiB it says "<file> is larger than 8 MiB, the most this view shows. Open it
in a web browser."

A system can also start from its handout. Its ``.chiplet`` leaves the
die-to-die links out, and ``packaging-flow sheet <file.chiplet>`` writes a
handout folder beside it, named by its stem (``--out-dir`` picks another folder).
It never replaces another sheet. The
folder holds the die and system symbol libraries and a KiCad project whose
sheet already draws what the file states: the dies placed, the rails and the
external pads wired, and the pins of the links left free. Draw the links in a
copy of the file's folder, since KiCad writes its own files beside the sheet;
``edit <file.chiplet> --sheet <saved .kicad_sch>`` then writes them into the
file with no run.

Reading a system file without a run
-----------------------------------

Four commands answer from a ``.chiplet`` alone. The editor views use them, and
with ``--json`` each prints one JSON document:

- ``die-abstract <file> --die ID`` shows the outline and pins the die flow wrote
  into a ready die's folder, and where the file places the die.
- ``floorplan-data <file>`` gives the carrier's size and, for each die, its box,
  position and abstract, or a note that says why it cannot be drawn.
- ``device-facts <file>`` gives the values, units, defaults and ranges of the
  devices on the carrier, and what the technology package derives from them.
- ``device-geometry <file>`` draws those devices with the package's own cells.
  ``--cells-out`` keeps the drawn cells as a GDS file.

The two device commands run code of the technology package the file names. Use
only a package from someone you trust. ``device-facts --package-only`` names the
package and runs none of its code.

From an editor
--------------

``tasks`` prints the verbs the VS Code tasks of the image run, each with its
command and when it applies. ``tasks --vscode --out <folder>`` writes them as
``.vscode/tasks.json`` under that folder, and refuses to overwrite a different
one. Output from version 0.2.0:

.. code-block:: text

    run: packaging-flow run {system} (always, on the system file)
    continue: packaging-flow resume {run} (every gate the halt waits on is signed, or a hand step)
    check-results: packaging-flow verify-run {run} --gate {gate} (a dropped gate whose checks do not sign as they read, or a check asked for again)
    sign: packaging-flow verify-sign {run} --gate {gate} --answers {request} (a checked gate, its signature dropped or not)
    accept: packaging-flow verify-accept {run} --gate {gate} --answers {request} (a gate that needs acceptance)
    open: packaging-flow verify-open {run} {instrument} {subject} (a result row)
    open-row: packaging-flow verify-open {run} {instrument} {subject} --row {row} --as {verb} (each verb a sheet row's open names)
    validate: packaging-flow validate {system} (always, on the system file)
    views: packaging-flow views {run} (a gate whose layout the run holds and has no picture of yet)
    net-pins: packaging-flow net-pins {run} --write (the external pads preview's Show the die pins button)
    move: packaging-flow edit {system} --move-list {moves} --base-sha256 {base} --json-out {record} (the floorplan's Write changes)
    floorplan-data: packaging-flow floorplan-data {system} --json-out {record} (the floorplan, as it opens and after the file changes)
    device-geometry: packaging-flow device-geometry {system} --json-out {record} (the floorplan's carrier devices and its grid)
    show: chiplet-system-description show {system} --json --json-out {record} (the source as the views read it, with its hash)

Each VS Code task is labelled ``Flow: <verb>`` and runs the command on its
line. A task has no terminal, so ``Flow: sign`` signs only from a request file.

Sharing a saved state
---------------------

``packaging-flow state`` saves a run as a state, and lists, shows, checks or
deletes the saved states. Two of its commands take a saved state from one
workspace to another: ``state export`` writes it out of a workspace's store,
and ``state import`` adds it to another workspace's store. Each
command has two forms, one for a file you send to another person and one for a
folder your team shares. The table quotes each command's help, with its two
forms side by side and an example of each.

.. include:: /tools/_state_share.inc

The arguments of both commands:

.. csv-table::
    :file: tables/state_share_arguments.csv
    :header: "Argument", "Command", "What it gives"
    :widths: 16 18 66

Exit codes and messages
-----------------------

A refusal prints ``ClassName: message`` on standard error. Each message has an
id, ``PFL-`` and four digits, and the catalog ``messages/catalog.json`` in the
package lists them all: ``PFL-00xx`` for refusals, ``PFL-01xx`` for the
``verify`` family and ``compare-nets``, ``PFL-02xx`` for notes, warnings and
the refusals of ``fab-file`` and ``edit --sheet``.

Exit codes are never renumbered:

.. list-table::
    :header-rows: 1
    :widths: 12 88

    * - Code
      - Meaning
    * - 0
      - Success.
    * - 1
      - A typed refusal, or a definite assembly LVS finding.
    * - 2
      - A halt at a gate, an invalid LVS input or tool, or an input the run
        cannot derive.
    * - 3
      - A hand edit inside the run, or an ambiguous LVS result.
    * - 4
      - The run's identity does not match its records.
    * - 5
      - ``resume`` found no recorded halt.
    * - 6
      - A die build could not be bound to one result folder.
    * - 7
      - Internal error.
    * - 8, 9
      - The source of an engine cannot be resolved, or is refused.
    * - 10, 11
      - A ready die is refused, or cannot be read.
    * - 12
      - A check is ``STALE`` or ``MISSING``.
    * - 13
      - A ``FAIL`` or ``NOT_DECLARED`` that nothing covers.
    * - 14
      - An ``ERROR`` or ``UNRESOLVED``, or a torn or empty check set.
    * - 15
      - An ``INCONCLUSIVE`` check.
    * - 16
      - Every finding is covered by a waiver or an acceptance.
    * - 17
      - A check was ``SKIPPED``.
    * - 18
      - An edit is stale against the run it names.
    * - 19
      - An edit of the system file is refused.
    * - 20
      - ``kicad-cli`` is missing.
    * - 21
      - ``compare-nets``: the nets differ.
    * - 22
      - The placer refused.
    * - 23
      - A source has no placement.
    * - 24
      - ``gds-xor``: the two layouts do not draw the same geometry.
    * - 25
      - ``run --no-review`` finished, and every check held. Nothing is signed.
    * - 26
      - ``run --no-review`` finished, and some checks did not hold or a step was
        not run.
    * - 27
      - ``summary --check``: ``summary.md`` is missing, was written by an
        earlier version, or a file it was written from has changed.
    * - 28
      - ``summary --check``: ``summary.md`` was edited, or another version of
        packaging-flow wrote it.
    * - 29
      - A saved state is not whole.
    * - 30
      - The run stopped after the step ``--stop-after`` named.
    * - 31
      - ``edit --sheet``: the ``.chiplet`` has changed since the sheet was
        drawn.
    * - 32
      - ``edit --sheet``: the sheet was never imported into the ``.chiplet``
        and would change or remove what the file states.
    * - 33
      - ``edit``: what the sheet would write is listed, and nothing was
        written.
    * - 34
      - The carrier devices could not be drawn.
    * - 35
      - ``verify``: every check it makes and that applies held, but the run
        placed dies it did not build.
    * - 130
      - Interrupted.

Codes 12 to 17 come from the ``verify`` commands. When several apply, the first
of 14, 12, 15, 13, 16 and 17 wins.
