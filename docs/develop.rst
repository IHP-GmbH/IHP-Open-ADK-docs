Developing the ADK
==================

These pages are for the people who build, extend and maintain the tools: how
the tools fit together, the contracts between them, and how the image is built
and tested. To use the tools, start at :doc:`/quickstart`. To bring a
technology of your own, see :doc:`/technology`.

.. toctree::
    :name: develop-architecture-toc
    :caption: Architecture and contracts
    :maxdepth: 2

    The ecosystem <intro/03_ecosystem>
    Architecture <adk/01_architecture>
    Where shared data lives <formats/00_shared_data>
    Registries and schemas <adk/09_registries>
    Assembly admission <adk/10_assembly_admission>
    Resolved v2 entry <adk/11_resolved_v2_entry>
    OpenROAD 3Dblox export <adk/07_chiplet2dbx>

.. toctree::
    :name: develop-build-toc
    :caption: Building, installing and testing
    :maxdepth: 2

    How ADK-Tools is built and pinned <tools/07_adk_tools_image>
    Installing on the host <install/02_host>
    Environment and path discovery <install/03_environment>
    Reference design <flow/08_reference_design>
