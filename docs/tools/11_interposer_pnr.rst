interposer-pnr
==============

.. include:: /common.inc
.. include:: /tools/_staged_engines.inc

``interposer-pnr`` places the dies of a 2.5D assembly on the interposer, puts
a bump on every die pad, routes the nets between them with OpenROAD and writes
the metal routing as a draft on a KiCad board. It also writes the routing as a
routed-geometry document, which packaging-flow composes the layout from. A
person then reviews and signs the layout, or in a run signed at version 1 the
board.
Each step is one subcommand that reads files and writes one, so
:doc:`/tools/10_packaging_flow` runs the steps in turn and stops at the first
refusal. You can also run them by hand.

Version |interposer-pnr-version| ships in the ADK-Tools image as the ``interposer-pnr`` command.
A version with a ``.dev0`` suffix is a development version, not a release:
between two releases the engine reports the next minor with that suffix, and
reports that name the engine carry the same value.
It is licensed GPL-3.0-or-later. The shipped routing descriptors, the vendored
``.chiplet`` reader and the schema of the record ``signoff --check`` writes are
Apache-2.0.

.. warning::
   Automated 2.5D place and route in the ADK is a proof of concept, at alpha
   maturity. What interposer-pnr writes is a geometric draft: it is not checked
   against a foundry DRC deck, not LVS-checked, and not ready for fabrication.
   Its own checks are pre-filters that catch a class of mistakes early. The
   assembly DRC deck, :doc:`/tools/09_assembly_lvs` and a person's review of
   the layout remain the authority. Read `What it does not verify`_ before relying
   on a result.

This page covers ``place-check``, ``place``, ``bumps``, ``route``,
``routed-geometry``, ``export``, ``report``, ``signoff``, ``check-requirements``, ``io-pads`` and
``board-revision``. The commands for power delivery are not covered here.
``interposer-pnr <command> --help`` lists every option of a command.

The steps
---------

- ``place-check`` checks the placement a ``.chiplet`` states: overlap, the
  spacing between dies, minimum area, and that each die sits inside the
  interposer. It writes the placement report.
- ``place`` decides the dies a source leaves without a position. It seeds the
  dies on a square grid, each near the die it shares the most lanes with, turns
  each by a multiple of 90 degrees so its link bumps face that partner, then
  legalizes overlap and spacing with the other dies fixed. It writes an
  ``interposer_pnr.placement`` 1.0 document, or the refusals ``not_legal`` and
  ``kept_overlap`` in place of the dies. It reads only the provisional source
  that ``packaging-flow place`` writes, so you call it through that command.
  For a source whose ``external`` block names a profile, that command allows
  only 0 degrees and the turns of the dies that already have a place
  (``--rotations``), and refuses a placement with another turn.
- ``bumps`` puts one bump on each die pad, from each die's pin list, and
  binds pads to nets by name and by position. It lists the pads no net claims,
  so "every net routed" is never read as "every pad accounted for".
- ``route`` routes the nets with OpenROAD. With one routing layer it uses
  ``rdl_route``; with two or more it uses global and detailed routing. It
  refuses (exit 3) a die whose interconnect method does not land on the
  attachment surface the technology declares. A partial route is reported,
  not raised; ``--require-complete`` stops on any unrouted link. On two or more
  layers, when OpenROAD's own ``check_drc`` names a place, the detailed router
  goes over its route once more. ``--rounds N`` sets how many times the detailed
  router may go over the design to remove its rule violations, 5 if you do not
  give it and at most 64. A dense design can need more rounds. On two or
  more route layers the time limit grows with them, from 1800 s for up to 5 rounds
  to 23040 s for 64; on one layer it is 600 s. ``--timeout`` sets another one. Each new
  try of a refused route has this time again. With one routing layer the option is refused. A
  packaging-flow run always uses the default. After the route, the engine's own
  spacing check
  measures the gap between every pair of nets on each layer, on both backends,
  and the gaps within a net where ``check_drc`` named one. A gap below the
  layer's spacing rule
  fails the route (exit 3): the message names how many gaps it found, says the
  interposer DRC would fail the layout, and points at
  ``<work-dir>/<design>.spacing_check.json``, which lists every one. Moving a
  die or changing the carrier size gives the router other routes.
- ``routed-geometry`` writes the routed wires and vias, the placed dies and the
  carrier's metal stack as one ``routed-geometry`` 1.0 document (``--out``),
  and the projected I/O pads beside it (``--io-pads-out``). It reads the route's
  wires and bumps, the ``.chiplet``, the routing technology and each die's
  pin list and layout, and needs no KiCad board. It prints nothing on success,
  and writes both files or neither. It refuses (exit 3, ``routed-geometry:
  refused: <cause>``) a via with only a placeholder size, a via rule with cuts
  that are not square, an interposer with no die placed on it, and an outline
  whose lower-left corner is not at (0, 0). packaging-flow composes the layout
  from this document (:doc:`/tools/10_packaging_flow`).
- ``export`` writes the routed wires and vias onto a copy of your board, never
  rewriting the board itself. Without ``--board`` it synthesizes a minimal
  board from the routing technology, with the interposer's stackup and its
  KiCad rule files. A technology package with no KiCad view (no
  ``kicad_template``, or a routing layer with no ``kicad_copper_layer``) still
  routes, but ``export`` refuses to write a board for it (exit 5) and names the
  key that is missing.
- ``report`` collects the step reports into one run manifest.
- ``signoff`` is the manual gate. It exits 4 until a person has signed that
  exact board; see `Signing`_.

Three more commands support the steps. ``check-requirements`` refuses net
width requirements a routing technology cannot honour, before any route.
``io-pads`` writes the expected ``io_pads.json`` of a ``.chiplet``.
The router joins an I/O pad only on the descriptor's landing layer, TopMetal2 on
IntM4TM2, and refuses a pad that the ``.chiplet`` states on another layer.
``board-revision`` reads the observations of an exported board and of your
edited copy, and writes a new intent proposal from the difference;
packaging-flow's ``edit --board`` drives it.

By hand, on a run
-----------------

The steps chain as below. The files are those of a completed run of
``two_die_echo_shifted_gf180`` (:doc:`/examples`), with ``EX`` and ``WD`` set
as on :doc:`/tools/10_packaging_flow`; each output goes to a scratch folder,
so the run's records stay as they are. Use one shell for all of them. The run itself records the exact
command line of every step in its manifest, which is the one to read when a
result differs.

Make the folder and name the pin lists:

.. code-block:: bash

    mkdir -p /tmp/pnr
    PINS="--pins U1=$EX/inputs/dies/CF_DRIVER_LS/pins.json
          --pins U2=$EX/inputs/dies/CF_ECHO_CX_BONDPAD/pins.json"

Check the placement:

.. code-block:: bash

    interposer-pnr place-check --chiplet $WD/design.chiplet $PINS \
        --out /tmp/pnr/placement.json

Write the bumps:

.. code-block:: bash

    interposer-pnr bumps --chiplet $WD/design.chiplet $PINS \
        --out /tmp/pnr/bumps.json

Route:

.. code-block:: bash

    interposer-pnr route --chiplet $WD/design.chiplet \
        --tech ihp_sg13g2_intm4tm2_rdl2 --bumps /tmp/pnr/bumps.json \
        --work-dir /tmp/pnr/work --out /tmp/pnr/traces.json \
        --report /tmp/pnr/route.json

Export the routed board:

.. code-block:: bash

    interposer-pnr export --traces /tmp/pnr/traces.json \
        --tech ihp_sg13g2_intm4tm2_rdl2 \
        --out /tmp/pnr/design.draft.kicad_pcb --report /tmp/pnr/export.json

Join the four reports into one:

.. code-block:: bash

    interposer-pnr report --placement /tmp/pnr/placement.json \
        --bumps /tmp/pnr/bumps.json --route /tmp/pnr/route.json \
        --export /tmp/pnr/export.json --out /tmp/pnr/run.json

Give ``route`` and ``export`` the routing technology of the interposer your
design names. Neither command compares the two: the layers, widths and distances
of the wires are those of the technology you give.

``PINS`` is left unquoted on purpose, so the shell splits it into its four
words. A ready die's pin list is the ``pins.json`` its die contract binds
(:doc:`/tools/12_chiplet_flow`); it also states the die's box. The nets come
from the ``.chiplet``, and ``--netlist`` adds them from a YAML file whose
top-level ``netlist:`` block is merged into the assembly. ``route`` needs an
``openroad`` binary, from ``$OPENROAD`` or ``PATH``; the image ships one. A
missing binary exits 2. In the run, the ``route`` step may also take
the net width requirements the source states, so a route by hand without them
can differ from the run's.

The routing technology
----------------------

interposer-pnr reads no PDK kit files. An interposer enters as a
routing-technology descriptor, a small JSON file checked against a schema.
``--tech`` takes the carrier package's manifest,
``<root>/libs.tech/adk/technology.json``, and reads the descriptor that
manifest names: its default variant, or the one after ``#``
(``--tech <manifest>#rdl2``). The descriptor's bytes must match the sha256 the
manifest states. ``--tech`` also still takes a descriptor path or the name of a
shipped one. A descriptor given that way must belong to the interposer package that
``INTERPOSER_PDK_ROOT`` or ``--interposer-pdk-root`` names: the same file, or the
same technology in another version. Otherwise a step that needs the package's layer
heights, current limits or KiCad rules stops and names both. The descriptor is the
one place the engine couples to a process, and the engine's ``PDK_CONTRACT``
document says how to write one for a new interposer. The engine ships four:

.. list-table::
    :header-rows: 1
    :widths: 38 62

    * - Descriptor
      - What it is
    * - ``ihp_sg13g2_intm4tm2``
      - The IHP IntM4TM2 interposer, one routing layer.
    * - ``ihp_sg13g2_intm4tm2_rdl2``
      - The same interposer, routed on TopMetal1 and TopMetal2. The examples
        use it.
    * - ``ihp_sg13g2_intm4tm2_rdl2_sbump``
      - The same interposer on TopMetal1 and TopMetal2, for dies attached by
        solder bumps.
    * - ``lambdapdk_interposer_5ml_0800``
      - A synthetic interposer with no fab behind it. It exists to show that
        the descriptor schema is not shaped around one PDK.

Where the numbers come from
---------------------------

Four inputs that interposer-pnr does not own feed the steps: the ADK's
``config/rule_params.json`` (the assembly rules), the interconnect PDK's
``manifest/interconnect_methods.json`` (bump body, landing and pitch per
method), the interposer PDK's ``libs.tech/intm4tm2_stack.json`` and KiCad rule
files (a synthesized board's stackup and rules), and the descriptor. The
engine finds them through ``--adk-root``, ``--interconnect-pdk-root`` and
``--interposer-pdk-root``, or ``ADK_ROOT``, ``INTERCONNECT_PDK_ROOT`` and
``INTERPOSER_PDK_ROOT``, which the image sets.

When a source cannot be found, the step stops with exit 5 and names every
place it looked. A ``rule_params.json`` that is found but states no ``ASM_b``
or no ``ASM_e`` also stops with exit 5; it is never completed from defaults.
``--allow-builtin-rules`` runs on the engine's own constants instead, and
every file it writes then records ``rules_source: builtin``. packaging-flow
never passes it.

``place``, ``place-check`` and ``escape-capacity`` read the assembly rules from the
ADK's ``rule_params.json`` only, also when an interposer package states distances of
its own. An ADK
interposer adapter may override a rule for its own deck, and this engine does
not see that override.

Signing
-------

``signoff --sign`` writes an acknowledgment of a board or of a layout. For a
board it records the SHA-256 of that board. For a layout, named by
``--layout-canon <digest>``, it records the layout's canonical digest, and with
``--board`` also the board the layout was drawn from. When a person reviewed
it, it records the signer's name. With ``--reviewed`` (the same as
``--channel terminal``), the record says the signer, at a terminal, opened the
board in KiCad, or opened the layout. With ``--channel form``, it says the
signer reviewed through a review request, which it names by digest. With
neither, it says nobody reviewed the routing.

A layout drawn from the routed geometry is signed with no ``--board``.
``--routed-geometry <file>`` and ``--routed-geometry-sha256 <digest>``, given
together, name the routed geometry file and the digest the run recorded for
it; a file with another digest is refused (exit 3) and nothing is signed.
Without them the record says the routing is ``unchecked``. ``--layout-name``
sets the name printed for the layout; it is not recorded. With neither
``--board`` nor ``--layout-canon`` there is nothing to sign, and the command
says so.

``signoff --check --report <export report> --record <file>`` judges the board
against what was sent and signs nothing: it writes ``as_drawn``,
``edited_as_sent`` or ``refused`` with reasons. Every acknowledgment says it
is not fabrication sign-off.

In a run you do not call ``signoff`` yourself: packaging-flow's
``verify-sign --gate interposer`` has the run's own interposer-pnr sign the
layout, or in a run signed at version 1 the board.

What it does not verify
-----------------------

The engine states these limits in its own documentation, except the one on
the image's verify stage, which ADK-Tools sets:

- Routed wires are idealized centrelines. ``rdl_route`` has no DRC of its
  own, and on one layer a design can stay partly open: on the ADK-Tools
  reference assembly one layer routes 53 of 57 links. It also leaves a few
  terminal stubs narrower than the layer's minimum width (13 of 434 segments
  there), which must be fixed before real DRC passes.
- The multi-layer backend reports OpenROAD's detailed-route DRC, which is
  geometric and is not fabrication DRC. On a net widened by a requirement,
  ``detailed_route`` can report 0 violations while leaving two nets closer
  than the technology allows, with or without a widened net. A place that only
  ``check_drc`` names after the second pass is kept with a note. At a straight wire
  that the router laid itself, such a place makes it route the design again without
  such wires. Metal that
  becomes wide where two wires join, and so needs more space, is judged only by
  the interposer DRC: run it on the finished layout. A complete packaging-flow
  run does this for you. The engine's own
  spacing check fails such a route (exit 3), as it does every gap below the
  rule (see ``route`` above). The refusal also quotes drt's own ``check_drc``,
  run in the same OpenROAD session right after the route, and when a widened
  net is in a gap it suggests carrying a declared power or ground rail as a
  mesh instead of a widened wire.
- The router does not aim at an impedance. The routing files of the IHP
  interposer give the resistance of the metals and vias, taken from SG13G2 and
  not confirmed by IHP for the interposer. They give no capacitance. A
  TopMetal1 wire 1.64 um wide and 1 mm long has about 11 ohm. For a supply net,
  run ``interposer-pnr power-check``. For a signal wire, the resistance is the
  length divided by the width, times the layer's resistance per square. Compute
  its capacitance with an outside electromagnetic field solver
  (:doc:`/tools/05_openintm4tm2`).
- ``place`` seeds on a grid as wide as the largest die plus ASM_b, so dies of
  very different sizes sit further apart than they need to, and a carrier the
  dies fit by hand can still be refused. It never flips a die and does not
  read the carrier's pad rows. Minimum area is detected, never fixed.
- The image's verify stage runs some of the engine's live tests on the image's
  OpenROAD: routes on one layer, and on two layers widened nets, straight wires
  and the supply drop of a routed supply. ``ci/ipnr-route-tests.txt`` in ADK-Tools
  names them. The engine's other live tests do not run there.
- An acknowledgment of a board binds its bytes; it does not read the die
  layouts the footprints name again. An acknowledgment of a layout binds its
  canonical digest.

Exit codes
----------

Codes 0 to 4 are never renumbered. A command that stops says why on the error
stream, sometimes in several lines. ``power-check`` is different: when it has run
and found a fault, it says so on standard output and in its report. ``--debug``
adds the traceback.

.. list-table::
    :header-rows: 1
    :widths: 12 88

    * - Code
      - Meaning
    * - 0
      - The step did what it says.
    * - 1
      - A usage error, or a file it was asked to read is missing or does not
        parse. A usage error is 1, not 2, because 2 means a tool is missing.
    * - 2
      - A required external tool, such as OpenROAD, is absent or cannot run
        the step.
    * - 3
      - A design finding that must stop the run.
    * - 4
      - A human gate is not satisfied.
    * - 5
      - A source of rules or geometry is unreachable, or the built-in rules
        were asked for without ``--allow-builtin-rules``.
    * - 6
      - A source declares a major version this engine cannot read.
    * - 7
      - An unexpected exception: a bug in the engine, not in the design.
    * - 130
      - Interrupted.

Further reference
-----------------

The ADK-Tools image holds the engine's own notes in
``/opt/adk-tools/staging/interposer-pnr/docs/``: ``usage.md`` for the commands
and their inputs, ``cli-reference.md`` for every option, and ``limits.md`` for
what the engine does not do. A team that brings an interposer technology to
the engine writes its routing descriptor, as :doc:`/technology` describes.
