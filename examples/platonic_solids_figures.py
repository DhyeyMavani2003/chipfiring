#!/usr/bin/env python3
"""Render static figures for the five Platonic solid graphs.

Four solids (tetrahedron, cube, dodecahedron, icosahedron) are drawn with
networkx's Kamada-Kawai layout, which spaces these highly symmetric graphs
out into a recognizable wireframe on its own. The octahedron is the
exception: Kamada-Kawai draws it as a dense, hard-to-read tangle, so it gets
a hand-placed square-bipyramid layout instead (see
``_octahedron_bipyramid_pos``).

Run from the repository root:

    python examples/platonic_solids_figures.py

Writes one PNG per solid to docs/_static/platonic_solids/, used by
docs/api/platonic_solids.rst.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx

from chipfiring.CFGraph import CFGraph
from chipfiring.CFPlatonicSolids import (
    cube,
    dodecahedron,
    icosahedron,
    octahedron,
    tetrahedron,
)

OUTPUT_DIR = (
    Path(__file__).resolve().parent.parent / "docs" / "_static" / "platonic_solids"
)


def _to_networkx(graph: CFGraph) -> nx.Graph:
    """Convert a CFGraph's adjacency data to a plain networkx.Graph for drawing."""
    nx_graph = nx.Graph()
    nx_graph.add_nodes_from(v.name for v in graph.vertices)
    for v1, neighbors in graph.graph.items():
        for v2, valence in neighbors.items():
            for _ in range(valence):
                nx_graph.add_edge(v1.name, v2.name)
    return nx_graph


def _octahedron_bipyramid_pos() -> dict[str, tuple[float, float]]:
    """Hand-placed square-bipyramid layout, matching octahedron()'s v0-v5 naming.

    octahedron() builds K_{2,2,2} from antipodal (non-adjacent) pairs
    (v0, v1), (v2, v3), (v4, v5) -- see its docstring. Picking one pair as
    the two poles and the rest as an equator square (interleaving the other
    two pairs so each is split across opposite corners) reproduces the
    familiar bipyramid drawing of the octahedron instead of a generic
    force-directed layout, which draws this particular graph as a dense,
    unrecognizable tangle (every square-layout alternative was tried and
    looked worse; the other four solids read clearly with a generic layout).
    """
    return {
        "v4": (0.0, 1.2),
        "v5": (0.0, -1.2),
        "v0": (-1.0, 0.0),
        "v2": (0.0, 0.55),
        "v1": (1.0, 0.0),
        "v3": (0.0, -0.55),
    }


def render(name: str, graph: CFGraph, node_size: int) -> Path:
    nx_graph = _to_networkx(graph)
    if name == "Octahedron":
        pos = _octahedron_bipyramid_pos()
    else:
        pos = nx.kamada_kawai_layout(nx_graph)

    fig, ax = plt.subplots(figsize=(4, 4))
    nx.draw(
        nx_graph,
        pos,
        ax=ax,
        with_labels=False,
        node_color="#2b6cb0",
        edge_color="#718096",
        node_size=node_size,
        width=1.4,
    )
    ax.set_title(
        f"{name} ({nx_graph.number_of_nodes()} vertices, {nx_graph.number_of_edges()} edges)"
    )
    fig.tight_layout()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / f"{name.lower()}.png"
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def main() -> None:
    solids = [
        ("Tetrahedron", tetrahedron(), 220),
        ("Cube", cube(), 160),
        ("Octahedron", octahedron(), 200),
        ("Dodecahedron", dodecahedron(), 90),
        ("Icosahedron", icosahedron(), 130),
    ]
    for name, graph, node_size in solids:
        out_path = render(name, graph, node_size)
        print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
