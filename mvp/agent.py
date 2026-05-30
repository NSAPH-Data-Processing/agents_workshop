"""Main entry point for the MVP.

Usage:
    python agent.py --entry_point county_daily
    python agent.py --entry_point state_monthly --model anthropic/claude-haiku-4-5
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import pandas as pd
from smolagents import CodeAgent, LiteLLMModel

import tools
from plan import PRODUCTS, compute_plan
from prompts import build_task_prompt

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"


def _seed_entry_input(entry_point: str) -> Path:
    """Make sure data/{entry_point}.csv exists so dry-run can plan against it.

    snakemake --dry-run still verifies that the *input file at the entry
    point* exists (it just doesn't run any commands). For the demo we
    create a tiny but schema-correct CSV if the user hasn't placed one.
    """
    DATA.mkdir(exist_ok=True)
    path = DATA / f"{entry_point}.csv"
    if path.exists():
        return path

    spatial, temporal = entry_point.split("_", 1)
    rows: list[dict] = []
    if spatial == "county":
        ids = [("001", "01"), ("002", "01"), ("003", "02")]
        spatial_cols = lambda cid, sid: {"county_id": cid, "state_id": sid}
    else:
        ids = [("01",), ("02",)]
        spatial_cols = lambda sid: {"state_id": sid}

    if temporal == "daily":
        time_rows = [{"date": "2026-01-01"}, {"date": "2026-01-02"}]
    elif temporal == "monthly":
        time_rows = [{"year": 2026, "month": 1}, {"year": 2026, "month": 2}]
    else:  # yearly
        time_rows = [{"year": 2026}]

    value = 0
    for id_tuple in ids:
        for tr in time_rows:
            value += 1
            rows.append({**spatial_cols(*id_tuple), **tr, "value": value})

    pd.DataFrame(rows).to_csv(path, index=False)
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--entry_point",
        required=True,
        choices=PRODUCTS,
        help="One of the six dataset products to use as the pipeline input.",
    )
    parser.add_argument(
        "--model",
        default=os.environ.get("MVP_MODEL", "anthropic/claude-haiku-4-5"),
        help="LiteLLM model id (default: env MVP_MODEL or anthropic/claude-haiku-4-5).",
    )
    parser.add_argument(
        "--max_steps",
        type=int,
        default=8,
        help="Maximum agent loop iterations.",
    )
    args = parser.parse_args()

    plan = compute_plan(args.entry_point)
    print(f"[harness] entry_point        = {plan.entry_point}")
    print(f"[harness] expected outputs   = {plan.expected_outputs}")
    print(f"[harness] expected edges     :")
    for e in plan.edges:
        print(f"[harness]   {e.source} --[{e.script}]--> {e.target}")

    # Short-circuit: nothing to produce.
    if not plan.expected_outputs:
        print(
            f"[harness] {plan.entry_point} is at the top of the lattice; "
            "no downstream products are reachable. Nothing for the agent to do."
        )
        return 0

    seeded = _seed_entry_input(plan.entry_point)
    print(f"[harness] seeded entry input = {seeded}")

    tools.set_entry_point(plan.entry_point)
    task = build_task_prompt(plan)

    model = LiteLLMModel(model_id=args.model)
    agent = CodeAgent(
        tools=[tools.write_snakefile, tools.validate],
        model=model,
        max_steps=args.max_steps,
    )

    print(f"[harness] handing off to agent (model={args.model})...\n")
    result = agent.run(task)
    print("\n[harness] agent finished. Final report:")
    print(result)

    snakefile = ROOT / "Snakefile"
    if snakefile.exists():
        print(f"\n[harness] Snakefile written to {snakefile}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
