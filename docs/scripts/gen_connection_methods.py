#!/usr/bin/env python3
# Copyright 2026 IHP Open ADK Authors
# SPDX-License-Identifier: Apache-2.0
"""Generate the connection method tables from the interconnect PDK's registry.

One row per method and per fab anchor of ``manifest/interconnect_methods.json``,
in its order, so what is added to the registry is on the page without a change
here.
"""

import os

from _common import (
    DOCS_DIR,
    INTERCONNECT,
    fail,
    format_number as fmt,
    read_json,
    require_submodule,
    write_csv,
)

REGISTRY = os.path.join("manifest", "interconnect_methods.json")


def value(name, entry, *keys):
    """The value at keys in an entry, or a failure that names what is missing."""
    found = entry
    for key in keys:
        if not isinstance(found, dict) or key not in found:
            fail("{}: {} has no {}".format(REGISTRY, name, ".".join(keys)))
        found = found[key]
    return found


def stack_text(method_id, method):
    """The bodies of a method's connection stack, bottom to top."""
    layers = value(method_id, method, "connection_stack", "layers")
    if not layers:
        fail("{}: the connection stack of {} is empty".format(REGISTRY, method_id))
    return ", then ".join(
        "{} {} x {}".format(
            value(method_id, layer, "material"),
            fmt(value(method_id, layer, "height")),
            fmt(value(method_id, layer, "diameter")),
        )
        for layer in layers
    )


def bodies_text(registry, method_id, method):
    """The 3D bodies of a method, each with its layer and datatype."""
    parts = []
    for body in value(method_id, method, "layers_3d"):
        layer = value("the layer registry", registry, "layer_registry", body)
        parts.append("``{}`` {}/{}".format(
            body, value(body, layer, "gds_layer"), value(body, layer, "gds_datatype")))
    return ", ".join(parts)


def in_library(registry, method_id):
    """Whether a method is in the default library, and is the default itself."""
    if method_id not in value("the registry", registry, "default_connection_library"):
        return "no"
    default = value("the registry", registry, "default_method")
    return "yes (default)" if method_id == default else "yes"


def main():
    require_submodule(INTERCONNECT, "src/IHP-Interconnect-IntM4TM2")
    registry = read_json(os.path.join(INTERCONNECT, REGISTRY))
    methods = value("the registry", registry, "methods")
    if not methods:
        fail("{} lists no method".format(REGISTRY))

    shipped, stacks, rules = [], [], []
    for method_id, method in methods.items():
        name = "``{}``".format(method_id)
        # A method may state no die process, and the page says so.
        processes = method.get("die_processes")
        shipped.append([
            name,
            bodies_text(registry, method_id, method),
            fmt(value(method_id, method, "body_diameter_um")),
            in_library(registry, method_id),
            ", ".join("``{}``".format(p) for p in processes) if processes else "none stated",
        ])
        stacks.append([
            name,
            stack_text(method_id, method),
            fmt(value(method_id, method, "fab_params", "passivation_opening_um")),
            fmt(value(method_id, method, "fab_params", "pad_metal_enclosure_um")),
        ])
        rules.append([
            name,
            fmt(value(method_id, method, "pitch_rules", "IXN_spacing")),
            fmt(value(method_id, method, "pitch_rules", "IXN_pitch")),
            "``{}``".format(value(method_id, method, "adapter")),
        ])
    anchors = [
        [
            "``{}``".format(anchor_id),
            "``{}``".format(value(anchor_id, anchor, "adk_attachment_adapter")),
            ", ".join("``{}`` {}".format(*layer)
                      for layer in value(anchor_id, anchor, "layers").items()),
        ]
        for anchor_id, anchor in value("the registry", registry, "fab_anchors").items()
    ]
    tables = os.path.join(DOCS_DIR, "tools", "tables")
    write_csv(os.path.join(tables, "connection_methods.csv"), shipped)
    write_csv(os.path.join(tables, "connection_fab_anchors.csv"), anchors)
    write_csv(os.path.join(tables, "connection_method_stacks.csv"), stacks)
    write_csv(os.path.join(tables, "connection_method_rules.csv"), rules)


if __name__ == "__main__":
    main()
