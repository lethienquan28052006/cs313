"""Deterministic non-geographic layout for the crypto narrative radar."""
from __future__ import annotations

from .datasets import DatasetSpec


def network_layout(spec: DatasetSpec, loc_groups: list[dict]) -> dict:
    """Place fixed narrative columns separately from learned Wloc membership."""
    narratives = []
    for location in spec.locations:
        label = location[4]
        if label not in narratives:
            narratives.append(label)
    x_of = {label: i for i, label in enumerate(narratives)}
    rows = {label: 0 for label in narratives}
    counts = {label: sum(location[4] == label for location in spec.locations) for label in narratives}

    nodes = []
    for index, location in enumerate(spec.locations):
        narrative = location[4]
        row = rows[narrative]
        rows[narrative] += 1
        nodes.append({
            "x": float(x_of[narrative]),
            "y": (counts[narrative] - 1) / 2 - row,
            "loc": index,
            "id": location[0],
            "name": location[1],
            "narrative": narrative,
        })

    hubs = []
    for group in loc_groups:
        members = [index for index in group["members"] if 0 <= index < len(nodes)]
        hubs.append({
            "x": sum(nodes[index]["x"] for index in members) / len(members) if members else None,
            "y": sum(nodes[index]["y"] for index in members) / len(members) if members else None,
        })
    return {
        "nodes": nodes,
        "hubs": hubs,
        "narratives": [{"id": i, "label": label, "x": float(i)} for i, label in enumerate(narratives)],
    }
