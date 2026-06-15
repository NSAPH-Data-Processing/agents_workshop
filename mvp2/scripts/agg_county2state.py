"""Aggregate a county_* CSV to state_*.

Required input columns: county_id, state_id, value, plus the temporal
columns appropriate to the grain (date / year+month / year).
Output groups by (state_id, <temporal keys>) and sums value.
"""
from __future__ import annotations

import argparse

import pandas as pd


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    args = p.parse_args()

    df = pd.read_csv(args.input)
    for col in ("county_id", "state_id", "value"):
        if col not in df.columns:
            raise SystemExit(f"input is missing required column: {col}")

    temporal_cols = [c for c in ("date", "year", "month") if c in df.columns]
    group_cols = ["state_id"] + temporal_cols
    out = df.groupby(group_cols, as_index=False)["value"].sum()
    out.to_csv(args.output, index=False)


if __name__ == "__main__":
    main()
