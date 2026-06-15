"""smolagents tools exposed to the agent — MVP2.

Same two tools as the mvp:

    write_snakefile(content) -> str
    validate()               -> str

The difference is in validate(): it now has an *oracle mode* (set by
agent.py). With the oracle ON (default) it behaves like the mvp — it compares
the Snakefile's planned outputs against the true expected set from dag.py. With
the oracle OFF (`--no-oracle`) it can only confirm that `snakemake --dry-run`
*resolves*; it does NOT know the correct output set, so a valid-but-wrong DAG
passes. That is the point of mvp2: it shows what "all leeway, no enforcement"
actually buys you.
"""
from __future__ import annotations

from pathlib import Path

from smolagents import tool

from dag import expected_output_set
from validate import compare, run_dry_run

ROOT = Path(__file__).resolve().parent
SNAKEFILE = ROOT / "Snakefile"


# Set once by agent.py before agent.run(). Tools read these module-level
# bindings so they don't need them passed in on every call (smolagents tools
# have fixed signatures the LLM sees).
_ENTRY_POINT: str | None = None
_USE_ORACLE: bool = True


def set_entry_point(entry_point: str) -> None:
    global _ENTRY_POINT
    _ENTRY_POINT = entry_point


def set_oracle(enabled: bool) -> None:
    """Enable/disable the by-enforcement correctness check. When disabled,
    validate() only checks that the dry-run resolves."""
    global _USE_ORACLE
    _USE_ORACLE = enabled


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
    report whether it is acceptable.

    Returns a structured report starting with "OK." or "FAIL.". Call this
    after every write_snakefile to know whether you are done.
    """
    if _ENTRY_POINT is None:
        return "FAIL. Internal error: entry_point not set."

    result = run_dry_run(cwd=ROOT)

    if not result.ok:
        return (
            "FAIL. snakemake --dry-run exited with code "
            f"{result.returncode}. Likely a syntax or DAG error.\n"
            f"{result.combined_log}"
        )

    # Oracle OFF: we only know the Snakefile *resolves* into a valid DAG.
    # We do NOT know whether its output set is the correct one.
    if not _USE_ORACLE:
        return (
            "OK. snakemake --dry-run resolved into a valid DAG.\n"
            "(No oracle: the correctness of the output SET is not checked — "
            "only that snakemake can build a DAG.)\n"
            f"Planned outputs: {sorted(result.planned_outputs)}"
        )

    # Oracle ON: compare against the true expected set (the mvp behaviour).
    expected = expected_output_set(_ENTRY_POINT)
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
