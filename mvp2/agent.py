"""Main entry point for MVP2 — the loosened-guardrail variant.

Same task as the mvp (author a Snakefile that aggregates one entry-point
product into the rest), but the agent is NOT told the expected output set. It
must DERIVE the reachable products and edges from the pattern in prompts.py.
dag.py survives only as a hidden validation oracle.

Usage:
    python agent.py --entry_point county_daily
    python agent.py --entry_point county_daily --no-oracle     # drop enforcement too
    python agent.py --entry_point state_monthly --model ollama/llama3.1
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import pandas as pd
from smolagents import CodeAgent, LiteLLMModel

import tools
from dag import PRODUCTS, compute_dag
from prompts import build_task_prompt
from validate import compare, run_dry_run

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


def _operator_check(entry_point: str) -> None:
    """Post-run sanity check FOR THE OPERATOR ONLY (never shown to the agent).

    Compares whatever the agent actually produced against the true DAG. The
    point of `--no-oracle` is that the *system* never did this — so the agent
    could have stopped on a valid-but-wrong Snakefile and nothing would have
    caught it. This print lets a human see whether that happened.
    """
    expected = set(compute_dag(entry_point).expected_outputs)
    result = run_dry_run(cwd=ROOT)
    if not result.ok:
        print("[operator] agent's Snakefile does NOT resolve.")
        return
    missing, extra = compare(expected, result.planned_outputs)
    if not missing and not extra:
        print("[operator] agent's output matches the true DAG. (Got lucky / got it right.)")
    else:
        print("[operator] agent's output does NOT match the true DAG — and nothing enforced it:")
        if missing:
            print(f"[operator]   missing: {sorted(missing)}")
        if extra:
            print(f"[operator]   extra:   {sorted(extra)}")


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
    parser.add_argument(
        "--no-oracle",
        action="store_true",
        help="Drop the by-enforcement check: validate() only confirms the "
        "Snakefile resolves, not that its output set is correct.",
    )
    args = parser.parse_args()

    # The harness still computes the true DAG, but ONLY for operator logging
    # and (unless --no-oracle) for the validate() oracle. It is never put in
    # the prompt — the agent must derive the set itself.
    dag = compute_dag(args.entry_point)
    print(f"[harness] entry_point          = {dag.entry_point}")
    print(f"[harness] oracle enforcement   = {'OFF (--no-oracle)' if args.no_oracle else 'ON'}")
    print(f"[operator] true expected set   = {dag.expected_outputs}")
    print(f"[operator]   (ground truth — NOT shown to the agent)")

    # Short-circuit: nothing to produce.
    if not dag.expected_outputs:
        print(
            f"[harness] {dag.entry_point} is at the top of the lattice; "
            "no downstream products are reachable. Nothing for the agent to do."
        )
        return 0

    seeded = _seed_entry_input(dag.entry_point)
    print(f"[harness] seeded entry input   = {seeded}")

    tools.set_entry_point(dag.entry_point)
    tools.set_oracle(not args.no_oracle)
    task = build_task_prompt(dag.entry_point)  # entry point only — no expected set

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
        _operator_check(dag.entry_point)

    return 0


if __name__ == "__main__":
    sys.exit(main())
