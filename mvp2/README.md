# MVP2 — Loosen the Guardrail (let the LLM derive the DAG)

Same task as [`../mvp/`](../mvp/README.md): given one of six dataset products
as an entry point, the agent authors a `Snakefile` that aggregates it into the
rest and validates it with `snakemake --dry-run`. The difference is **how much
the agent is allowed to decide**.

| | `mvp/` | `mvp2/` (this) |
|---|---|---|
| Who decides *what* to produce | `dag.py`, deterministically | **the LLM**, from a described pattern |
| Expected output set in the prompt | yes (exact list) | **no** (only the lattice + rules) |
| Role of `dag.py` | scaffold (model reads its output) | **hidden oracle** (model never sees it) |
| Guardrails | by construction **+** by enforcement | by enforcement only (and `--no-oracle` removes that too) |

This is the **D4 — "how much leeway do I give the agent?"** contrast from the
talk. MVP1 pins the *what* by construction; MVP2 hands the *what* to the model
and keeps only the *rules*, demonstrating one notch up the agentic spectrum.

## The role flip (why this is interesting)

`dag.py` is essentially unchanged from the mvp — but its **role flipped because
its consumer changed**. In the mvp, `compute_dag()`'s output went into the
prompt, so it was *scaffold*. Here it is given **only** to `validate()` and is
never shown to the model, so the same module is now pure **by-enforcement
harness**. Nothing about the file changed; what reads it did.

## Quick start

```bash
# from this directory
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

export ANTHROPIC_API_KEY=sk-ant-...   # or set up another LiteLLM provider

# Option A — guardrail by construction removed, enforcement kept:
.venv/bin/python agent.py --entry_point county_daily

# Option B — enforcement removed too (the cautionary tale):
.venv/bin/python agent.py --entry_point county_daily --no-oracle
```

Default model is `anthropic/claude-haiku-4-5` via LiteLLM; pass `--model`
(e.g. `ollama/llama3.1`) for anything LiteLLM supports.

## What `--no-oracle` demonstrates

Turn it on and `validate()` can only confirm the Snakefile **resolves** into a
DAG — it no longer checks the output *set*. The agent will happily stop on a
valid-but-wrong pipeline and the system will report `OK`. The harness still runs
an `[operator]` check after the fact (using `dag.py`) so a **human** can see
whether the agent was actually right — making the point that *with no
enforcement, correctness becomes unverifiable by the system itself.*

The two flags trace the D4 dial one notch at a time:
`mvp` (construction + enforcement) → `mvp2` (enforcement only) →
`mvp2 --no-oracle` (neither).

## Files

| File | Role | vs. `mvp/` |
|---|---|---|
| `agent.py` | Harness: loop, `--no-oracle` flag, operator-only ground-truth check. | passes only the entry point to the prompt |
| `dag.py` | Hidden validation oracle (expected DAG). | **same code, now harness not scaffold** |
| `prompts.py` | Scaffold: describes the *pattern*, asks the LLM to derive the set. | drops the exact expected-outputs block |
| `tools.py` | `write_snakefile`, `validate` (with oracle on/off). | `validate()` gains `--no-oracle` mode |
| `validate.py` | Runs `snakemake --dry-run`, parses outputs. | unchanged |
| `scripts/` | The three `agg_*.py` aggregation scripts. | unchanged |

## Notes / limitations

- Deriving the DAG is genuinely harder than authoring syntax for a known set,
  so expect **more loop iterations** than the mvp, and occasional wrong answers
  that the enforcement loop then corrects (or, under `--no-oracle`, doesn't).
- `data/{entry_point}.csv` is auto-seeded with a tiny schema-correct fixture if
  missing, same as the mvp.
