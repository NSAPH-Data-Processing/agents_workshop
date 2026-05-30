"""smolagents tools exposed to the agent.

There are exactly two tools, on purpose (see ../03_guardrails_tools.md
§2.3 — narrow tool inventory is itself a by-construction guardrail):

    write_snakefile(content) -> str
    validate()               -> str

The agent reads the result of validate() and decides whether to call
write_snakefile again with a corrected Snakefile.
"""
from __future__ import annotations

from pathlib import Path

from smolagents import tool

from plan import expected_output_set
from validate import compare, run_dry_run

ROOT = Path(__file__).resolve().parent
SNAKEFILE = ROOT / "Snakefile"


# The entry point is set once by agent.py before agent.run() is invoked.
# Tools read from this module-level binding so they don't need it passed
# in on every call (smolagents tools have fixed signatures the LLM sees).
_ENTRY_POINT: str | None = None


def set_entry_point(entry_point: str) -> None:
    global _ENTRY_POINT
    _ENTRY_POINT = entry_point


@tool
def write_snakefile(content: str) -> str:
    """Write the given content to the Snakefile in the project root.

    Overwrites any existing Snakefile. Returns a short confirmation string.

    Args:
        content: The complete Snakefile content as a single string. Should
            include a `rule all` listing all expected outputs as `input:`
            entries, and one rule per aggregation step using `shell:` to
            invoke the appropriate script from scripts/.
    """
    SNAKEFILE.write_text(content)
    n_lines = content.count("\n") + 1
    return f"Wrote Snakefile ({len(content)} bytes, {n_lines} lines)."


@tool
def validate() -> str:
    """Run `snakemake --cores 1 --dry-run` against the current Snakefile and
    check that its planned outputs match the expected set for the entry
    point.

    Returns a structured report:
      - "OK." prefix if the dry-run succeeded AND the planned outputs
        exactly match the expected set.
      - "FAIL." prefix otherwise, followed by missing/extra outputs and the
        raw dry-run log so you can diagnose syntax errors or DAG issues.

    Call this after every write_snakefile to know whether you are done.
    """
    if _ENTRY_POINT is None:
        return "FAIL. Internal error: entry_point not set."

    expected = expected_output_set(_ENTRY_POINT)
    result = run_dry_run(cwd=ROOT)

    if not result.ok:
        return (
            "FAIL. snakemake --dry-run exited with code "
            f"{result.returncode}. Likely a syntax or DAG error.\n"
            f"{result.combined_log}"
        )

    missing, extra = compare(expected, result.planned_outputs)
    if not missing and not extra:
        return (
            "OK. snakemake --dry-run succeeded and the planned outputs "
            f"exactly match the expected set: {sorted(expected)}."
        )

    parts = ["FAIL. snakemake --dry-run succeeded but outputs do not match."]
    if missing:
        parts.append(f"Missing (expected, not planned): {sorted(missing)}")
    if extra:
        parts.append(f"Extra (planned, not expected): {sorted(extra)}")
    parts.append(f"Expected set: {sorted(expected)}")
    parts.append(f"Planned set:  {sorted(result.planned_outputs)}")
    parts.append(result.combined_log)
    return "\n".join(parts)
