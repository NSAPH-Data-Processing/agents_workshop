"""Aggregate a *_monthly CSV to *_yearly.

Required input columns: year, month, value, plus any spatial id columns.
Output groups by (spatial keys, year) and sums value.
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
    for col in ("year", "month"):
        if col not in df.columns:
            raise SystemExit(f"input is missing required column: {col}")

    group_cols = [c for c in df.columns if c.endswith("_id")] + ["year"]
    out = df.groupby(group_cols, as_index=False)["value"].sum()
    out.to_csv(args.output, index=False)


if __name__ == "__main__":
    main()
