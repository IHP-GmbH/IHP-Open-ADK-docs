Adding a technology
===================

These pages are for a team that brings its own technology to the kit: an
interposer process, or a way to connect dies to it. The kit reaches each
technology through an adapter, and :doc:`/adk/02_adapter_contract` states what
an adapter provides.

The technology packages this release ships, :doc:`/tools/05_openintm4tm2` and
:doc:`/tools/06_interconnect_pdk`, show what such a package holds.

To route on your interposer, :doc:`/tools/11_interposer_pnr` reads one
routing descriptor per technology, which maps the engine's layer and via names
to your process. The ADK-Tools image holds its contract in
``/opt/adk-tools/staging/interposer-pnr/docs/PDK_CONTRACT.md``.

.. toctree::
    :name: technology-toc
    :caption: Adding a technology
    :maxdepth: 2

    Adapter contract <adk/02_adapter_contract>
