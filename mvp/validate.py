"""Run `snakemake --cores 1 --dry-run` and compare its planned outputs
against the expected set computed by plan.compute_plan.

The agent uses this to decide whether to stop or keep iterating.
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

DRY_RUN_CMD = ["snakemake", "--cores", "1", "--dry-run"]


@dataclass
class DryRunResult:
    ok: bool
    returncode: int
    stdout: str
    stderr: str
    planned_outputs: set[str] = field(default_factory=set)

    @property
    def combined_log(self) -> str:
        return f"--- stdout ---\n{self.stdout}\n--- stderr ---\n{self.stderr}"


_OUTPUT_RE = re.compile(r"^\s*output:\s*(.+?)\s*$", re.MULTILINE)


def parse_planned_outputs(text: str) -> set[str]:
    """Extract the `output:` paths Snakemake lists in its dry-run log."""
    outputs: set[str] = set()
    for match in _OUTPUT_RE.finditer(text):
        # Snakemake may list multiple comma-separated paths on one line.
        for path in match.group(1).split(","):
            path = path.strip()
            if path:
                outputs.add(path)
    return outputs


def run_dry_run(cwd: Path | str = ".") -> DryRunResult:
    proc = subprocess.run(
        DRY_RUN_CMD,
        cwd=str(cwd),
        capture_output=True,
        text=True,
    )
    combined = proc.stdout + "\n" + proc.stderr
    planned = parse_planned_outputs(combined)
    return DryRunResult(
        ok=(proc.returncode == 0),
        returncode=proc.returncode,
        stdout=proc.stdout,
        stderr=proc.stderr,
        planned_outputs=planned,
    )


def compare(expected: set[str], planned: set[str]) -> tuple[set[str], set[str]]:
    """Return (missing, extra) — outputs that should but don't appear,
    and outputs that appear but shouldn't."""
    missing = expected - planned
    extra = planned - expected
    return missing, extra
