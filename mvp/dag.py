"""Predetermined spec — the expected aggregation DAG — for the six-product
lattice. This is scaffold, NOT the agent's action plan.

(Naming: the agent's *action plan* is read-DAG -> write-Snakefile -> validate,
and lives in the harness. This module is just the fixed DAG it reads, so it is
`dag.py`, not `plan.py`.)


The set of products and edges reachable from any entry point is computed
once, deterministically, in pure Python. There is NO planning loop: the
agent never *decides* what to produce, only *how* to wire it. Because the
result is fixed, model-facing setup (handed to the agent via prompts.py),
this is part of the scaffold; as a constraint it is a guardrail *by
construction* (see ../03_guardrails_tools.md §3.4).

Contrast validate.py, which runs every iteration of the *validation loop*
(write -> check -> rewrite): that is the harness, a guardrail *by
enforcement*. The expected set computed here is the static reference that
loop checks against.

Lattice:
            daily           monthly         yearly
   county   county_daily    county_monthly  county_yearly
   state    state_daily     state_monthly   state_yearly

Allowed edges:
   - temporal:  daily -> monthly -> yearly (within same spatial grain)
   - spatial:   county -> state            (within same temporal grain)

Constraint: temporal aggregation runs first, then spatial. So
state_monthly is built as county_daily -> county_monthly -> state_monthly,
not as county_daily -> state_daily -> state_monthly.
"""
from __future__ import annotations

from dataclasses import dataclass

SPATIAL_ORDER = ["county", "state"]
TEMPORAL_ORDER = ["daily", "monthly", "yearly"]

PRODUCTS = [f"{s}_{t}" for s in SPATIAL_ORDER for t in TEMPORAL_ORDER]


@dataclass(frozen=True)
class Edge:
    source: str
    target: str
    script: str


@dataclass(frozen=True)
class Dag:
    entry_point: str
    products: list[str]
    edges: list[Edge]

    @property
    def expected_outputs(self) -> list[str]:
        """CSV paths the Snakefile must produce (excluding the entry input)."""
        return [f"data/{p}.csv" for p in self.products if p != self.entry_point]

    @property
    def entry_input(self) -> str:
        return f"data/{self.entry_point}.csv"


def _split(product: str) -> tuple[str, str]:
    spatial, temporal = product.split("_", 1)
    return spatial, temporal


def _join(spatial: str, temporal: str) -> str:
    return f"{spatial}_{temporal}"


def compute_dag(entry_point: str) -> Dag:
    if entry_point not in PRODUCTS:
        raise ValueError(
            f"Unknown entry_point {entry_point!r}; must be one of {PRODUCTS}"
        )

    e_spatial, e_temporal = _split(entry_point)
    e_s_idx = SPATIAL_ORDER.index(e_spatial)
    e_t_idx = TEMPORAL_ORDER.index(e_temporal)

    edges: list[Edge] = []
    products: list[str] = [entry_point]

    # 1) temporal chain at the source spatial grain
    temporal_chain: list[str] = []
    for t_idx in range(e_t_idx, len(TEMPORAL_ORDER) - 1):
        src = _join(e_spatial, TEMPORAL_ORDER[t_idx])
        tgt = _join(e_spatial, TEMPORAL_ORDER[t_idx + 1])
        script = f"scripts/agg_{TEMPORAL_ORDER[t_idx]}2{TEMPORAL_ORDER[t_idx + 1]}.py"
        edges.append(Edge(src, tgt, script))
        temporal_chain.append(tgt)
        products.append(tgt)

    # 2) one spatial aggregation per node already at the source spatial grain
    if e_s_idx < len(SPATIAL_ORDER) - 1:
        next_spatial = SPATIAL_ORDER[e_s_idx + 1]
        script = f"scripts/agg_{e_spatial}2{next_spatial}.py"
        for source_at_e_spatial in [entry_point, *temporal_chain]:
            _, temporal = _split(source_at_e_spatial)
            tgt = _join(next_spatial, temporal)
            edges.append(Edge(source_at_e_spatial, tgt, script))
            products.append(tgt)

    return Dag(entry_point=entry_point, products=products, edges=edges)


def expected_output_set(entry_point: str) -> set[str]:
    return set(compute_dag(entry_point).expected_outputs)


if __name__ == "__main__":
    # Quick smoke print for all six entry points.
    for ep in PRODUCTS:
        dag = compute_dag(ep)
        print(f"\n=== entry_point={ep} ===")
        print(f"expected outputs: {dag.expected_outputs}")
        for e in dag.edges:
            print(f"  {e.source} --[{e.script}]--> {e.target}")
