# 05 — Traditional Tools in Agentic Workflows

So far we've talked about agent-specific machinery: harnesses, scaffolds,
skills, MCP, guardrails. But agents do not work in a vacuum. They run
inside ecosystems that already have **decades of accumulated tooling**:
config files, naming conventions, schemas, folder layouts, workflow
languages, package managers, CLIs.

This document argues a deceptively simple point:

> **Agents become useful in proportion to how legible their environment is.
> Traditional tooling — boring, conventional, well-typed, well-named —
> *is what makes that environment legible.* Most of the value in an
> agentic data flow comes from existing tools used well, not from new
> agent-specific tooling.**

It continues from [`04_ecosystem.md`](04_ecosystem.md) and sits next to
[`03_guardrails_tools.md`](03_guardrails_tools.md), which defined what
"tools" mean from the agent's perspective. Here we look at the other side
of the same coin: the *traditional* tools and conventions that surround
the agent.

---

## 1. Two kinds of "tool"

It's worth being explicit about a vocabulary collision:

- **Tool, in the agent sense** (from
  [`03_guardrails_tools.md`](03_guardrails_tools.md)): a function the
  model can call. `search_web`, `read_file`, `run_sql`.
- **Tool, in the traditional software-engineering sense:** a piece of
  software the developer uses. `make`, `dbt`, `git`, `airflow`, a Python
  library, a CLI binary.

The interesting question is how the second kind shows up *inside* the
first kind. An agent's `run_sql` tool is usually a thin wrapper around a
traditional database driver. Its `transform_data` tool is often a wrapper
around a dbt model. Its `deploy` tool is often a wrapper around a
Terraform / GitHub Actions pipeline.

**Agentic data flows do not replace traditional tooling. They sit on top
of it, and they work much better when that tooling is well-organised.**

---

## 2. Why "legibility" matters for agents

LLMs work by reading text and producing text. Anything in your system that
has consistent, descriptive, machine-readable structure is *cheap* for the
agent to use correctly. Anything that's idiosyncratic, undocumented, or
inconsistent is *expensive* — it consumes context, increases the chance
of hallucination, and makes guardrails harder to write.

Concretely, agents perform better when:

- File and function names describe what they do (`load_q1_revenue.py` >
  `script3.py`).
- Schemas are explicit (`pydantic` models, JSON Schema, OpenAPI specs)
  rather than implicit (untyped dicts).
- Config is in standard formats at standard paths (`pyproject.toml`,
  `.env`, `dbt_project.yml`) rather than ad-hoc.
- Workflows are described in declarative languages (Airflow DAGs, dbt
  models, Snakemake rules) rather than buried in shell scripts.
- CLIs follow POSIX conventions: a useful `--help`, consistent flags,
  non-zero exit codes on failure, structured output (`--json`).

None of this is new advice. It's just that **conventions that used to be
nice-to-have for human readers are now load-bearing for AI consumers.**
The data-engineering community has started calling this "context
engineering" or, in the 2026 roadmap literature, "designing data systems
that embed rich, machine-readable context alongside the data itself."

---

## 3. Categories of traditional tooling, and how they show up

### 3.1 Configuration

| Traditional artefact | Role in an agentic data flow |
|---|---|
| `.env` files, environment variables | Where the agent finds credentials and endpoints. Stable, conventional locations let one harness work across projects. |
| `pyproject.toml`, `package.json` | The agent reads these to understand what a project *is* and what it depends on. |
| `dbt_project.yml`, `airflow.cfg`, `dagster.yaml` | Declares pipelines the agent can introspect, run, and reason about. |
| YAML / TOML / JSON config | Easily parsed and modified by both humans and agents. *Avoid bespoke INI dialects or hand-rolled formats.* |

### 3.2 Naming conventions

- **Files and modules:** consistent snake_case / kebab-case so the agent
  can predict where things live.
- **Functions and tools:** verb-noun (`get_user`, `validate_schema`).
  Agents call tools partly on the basis of name alone.
- **Datasets / tables:** prefixed by domain and grain (`fact_sales_daily`
  vs `tbl1`). dbt's conventions are a good baseline.
- **Folders:** standard layouts (`src/`, `tests/`, `data/`, `notebooks/`,
  `migrations/`). When a layout is conventional, the agent doesn't need
  the project-specific tour.

### 3.3 Schemas

This is the highest-leverage category.

| Schema technology | Where it helps the agent |
|---|---|
| **Pydantic models** | Tool inputs/outputs become type-checked at the harness boundary. The model gets type hints in the tool description. |
| **JSON Schema** | The lingua franca of tool definitions (and MCP). |
| **OpenAPI / Swagger** | Existing REST APIs become directly callable by an agent without bespoke wrappers. |
| **Avro / Protobuf** | Stream and event payloads get explicit shape; agents inspecting Kafka topics don't have to guess. |
| **dbt model contracts, table schemas, INFORMATION_SCHEMA** | The data warehouse's own metadata is the best context source for a data agent. |

**Well-typed code dramatically reduces hallucination.** If a function's
signature says `def get_user(user_id: int) -> User`, the agent can't
imagine an extra parameter into existence as easily as it can with
untyped code.

### 3.4 Folder structure

Conventional layouts let an agent *navigate* a codebase without a map:

- Python: `src/<package>/`, `tests/`, `docs/`, `pyproject.toml`.
- JS/TS: `src/`, `app/`, `package.json`.
- Go: standard `cmd/`, `internal/`, `pkg/`.
- Data: `models/`, `seeds/`, `snapshots/`, `tests/` (dbt); `dags/`,
  `plugins/` (Airflow); `assets/`, `jobs/` (Dagster).

A `README.md` and a `CONTRIBUTING.md` in the right place are arguably the
cheapest agent-onboarding documents you can write. `CLAUDE.md` (and
equivalents) extend this idea explicitly: a file *written for the agent*
that explains conventions and pointers, in the same place a human would
look.

### 3.5 Workflow languages

This is where traditional and agentic worlds meet most directly.

| Workflow tool | Role next to agents |
|---|---|
| **Airflow / Dagster / Prefect** | Provide the *deterministic backbone* of a pipeline. Agents fill in the soft parts (classification, summarisation, fuzzy reconciliation) as steps inside an otherwise-deterministic DAG. |
| **dbt** | The agent can read the project graph, run models, run tests, and reason about lineage — without re-implementing any of it. |
| **Snakemake / Nextflow / CWL / WDL** | In research computing, give the agent a deterministic, declarative description of the analysis it's helping run. |
| **GitHub Actions / GitLab CI** | Agents driving release / deploy workflows lean heavily on the existing CI config. |
| **Make / Just** | A `Makefile` is, surprisingly often, the simplest interface to give an agent. `make test`, `make deploy`. |

The recurring pattern: **declarative workflow languages act as
*guardrails by construction* (see
[`03_guardrails_tools.md`](03_guardrails_tools.md) §3.4): they bound what
the agent can do by being the only shape a workflow can take. The agent
provides intelligence at specific decision points *inside* that skeleton,
not outside it.** This is also a clean answer to the "agentic data flows"
framing in [`01_agentic_data_flows.md`](01_agentic_data_flows.md),
reading #1 (agents-as-steps).

### 3.6 Packages and CLIs

- **Python packages** (pandas, polars, duckdb, scikit-learn, requests,
  pydantic, sqlalchemy, transformers) — the agent uses them by writing
  Python in a sandbox. *The whole PyPI ecosystem is available* in a
  smolagents- or Claude-Code-style code agent. The model knows these
  libraries cold from pretraining; it does not need them re-explained.
- **CLI binaries** (`git`, `gh`, `jq`, `yq`, `curl`, `aws`, `gcloud`,
  `kubectl`, `terraform`) — wrapped as tools, or invoked through a
  generic `bash` tool. POSIX conventions make these uniformly easy for
  agents.
- **Domain packages** (`dbt`, `mlflow`, `wandb`, `dvc`, `Ray`, `Dask`) —
  same story. The agent reasons about them by name and standard
  invocation, not by being taught from scratch.

### 3.7 Reproducibility practices

Reproducibility is older than agents. It was invented to protect humans
from their own mistakes — environment drift, lost dependencies, "works on
my machine," results no one can rerun. In an agentic data flow it does
double duty: every practice that makes a system reproducible also acts as
a *by-construction guardrail* (see
[`03_guardrails_tools.md`](03_guardrails_tools.md) §3.4) by bounding the
environment the agent can touch.

| Practice | What it constrains the agent from doing |
|---|---|
| **Pinned versions / lockfiles** (`requirements.txt`, `poetry.lock`, `uv.lock`, `package-lock.json`) | Silently upgrading a dependency to "fix" something |
| **Containers / images** (Docker, Singularity, Nix) | Drifting into a different OS / Python / CUDA / set of system tools |
| **Data versioning** (DVC, LakeFS, snapshotted warehouse tables, Iceberg time travel) | Acting on "whatever was in the bucket today" instead of a known state |
| **Declarative pipelines** (Snakemake, Nextflow, dbt, Make) | Constructing workflow shapes the team hasn't reviewed |
| **Pinned model versions + seeds** (where supported) | Quietly switching the reasoning component itself |
| **Provenance logs** (run IDs, input hashes, output hashes, OpenLineage) | Producing artifacts no one can trace back |
| **Idempotent transformations** | Producing different results on re-run |

There are three distinct ways these practices function as guardrails:

1. **Directly, by construction.** A pinned dependency *can't* be upgraded
   by the agent without changing the lockfile, which is a reviewable
   diff. A container can't be escaped without explicit privilege. A data
   snapshot can't be redated.
2. **As substrate for enforcement guardrails.** Evals only work if runs
   are comparable. Rollback only works if a previous state is
   recoverable. Audit logs are only meaningful if inputs and outputs are
   deterministic enough to compare. Without reproducibility, the
   *enforcement* guardrails from
   [`03_guardrails_tools.md`](03_guardrails_tools.md) §3.1 lose much of
   their meaning.
3. **By localising non-determinism.** An LLM step is inherently
   non-deterministic — different output on retry, even at low
   temperature. If everything *around* it is reproducible, you've
   isolated the non-determinism to one place. That isolation is what
   makes agent behaviour debuggable, eval-able, and gateable at all.

The honest caveat: reproducibility doesn't prevent
*harmful-but-reproducible* actions. A reproducibly-executed `DROP TABLE`
is still a disaster. Reproducibility is **necessary, not sufficient** —
it bounds what the agent step can touch and reproduce, not what it
decides.

A slide-ready framing:

> Reproducibility practices were invented to protect us from our own
> mistakes. In an agentic world they do double duty: they're also the
> bounded environment inside which the agent operates. **A reproducible
> pipeline is an agent's seatbelt — and the only kind of evals worth
> running happen inside one.**

---

## 4. Where traditional tools fit in the harness / scaffold / skill model

This connects back to [`02_key_concepts.md`](02_key_concepts.md) and
[`03_guardrails_tools.md`](03_guardrails_tools.md):

| Layer | How traditional tooling shows up |
|---|---|
| **Pretraining** | The model already knows pandas, SQL, git, bash, dbt, Airflow, etc. from training data. This is the *single biggest reason* not to invent new abstractions: the model is already fluent in the old ones. |
| **Harness** | Harness components are themselves built on traditional tooling: sandboxes (Docker, Pyodide, E2B), state stores (Postgres, Redis), queues (SQS, Kafka, Temporal), observability (OpenTelemetry, Prometheus, OTel). |
| **Scaffold** | Tool descriptions wrap existing CLIs / SDKs / libraries. Context is pulled from existing schemas, READMEs, dbt manifests. |
| **Skill** | A skill is typically a Markdown file plus a few Python scripts plus references to existing tools. The "skill" is the *recipe*; the *ingredients* are entirely traditional. |

Notice that this table covers tools and skills but not guardrails — and
yet most of what's in it acts as a guardrail anyway. That's deliberate:
in the by-construction sense from
[`03_guardrails_tools.md`](03_guardrails_tools.md) §3.4, **well-organised
traditional tooling *is itself* a guardrail.** The typed schema is a
guardrail. The declarative DAG is a guardrail. The scoped credential is a
guardrail. The `Makefile` that exposes `make test` and `make deploy` —
and not `make rm-prod-db` — is a guardrail. Every row above doubles as a
quiet source of constraint, even though we listed them under "tools." The
tools/guardrails split in §4 of `03` was about *goals*, not disjoint
components; this is where that distinction starts to pay off.

So the slogan for this layer is:

> **Agents do not need new abstractions. They need the old ones to be
> well-organised.**

---

## 5. What changes vs. what stays the same

What stays the same:

- The need for clear schemas, conventional layouts, declarative
  workflows, and decent docs. Everything that was a best practice for
  human collaborators is now also a requirement for AI collaborators.
- The deterministic backbone of pipelines. Airflow, dbt, Snakemake,
  Dagster do not go away.
- Software engineering hygiene: version control, tests, CI, code review,
  observability.

What changes:

- **Documentation is now load-bearing.** Stale README files used to be a
  productivity tax; they are now an *active source of agent error*. The
  same applies to outdated type hints, misleading function names, and
  dead config keys.
- **Conventions matter more.** Idiosyncratic project layouts that "the
  team knows" are now actively costly because the agent doesn't know.
- **APIs eat scripts.** Code that exposes a clean function / CLI / HTTP
  interface is much more useful to an agent than the same code embedded
  inside a notebook.
- **Schemas eat strings.** Untyped pandas DataFrames are agent-hostile;
  typed Pydantic models are agent-friendly.
- **A `CLAUDE.md`/`AGENTS.md`-style file becomes a real artefact.** Not a
  curiosity — a piece of project documentation that gets reviewed and
  maintained.

---

## 6. Implications for *agentic data flows*

For the presentation, the cleanest summary of this whole layer is:

> An agentic data flow is mostly a *traditional* data flow with **smart
> hands** added at specific decision points. The boring parts —
> orchestration, schemas, config, naming, packaging — do not go away.
> They become *more* important, not less, because the agent reads them
> too.

Three practical recommendations that fall out of this for a university IT
audience:

1. **Audit how legible your environment already is.** If your data
   warehouse has consistent naming, dbt models with tests, a documented
   semantic layer — you are 80% of the way to a usable agentic data
   flow. If it doesn't, fix that *before* adding agents; agents amplify
   both the strengths and the weaknesses of the underlying system.
2. **Prefer wrapping existing tools to inventing new ones.** Almost every
   institutional capability is already a CLI, an API, or a dbt project.
   Wrapping these as MCP tools is faster, cheaper, and safer than asking
   the agent to reinvent them.
3. **Treat agent-facing docs (READMEs, `CLAUDE.md`, MCP descriptions) as
   product surface area.** They are the prompt the agent will actually
   see at runtime. Iterate on them like UX copy, not like
   afterthoughts.
4. **Boring, well-organised tooling is your cheapest guardrail.** Per
   [`03_guardrails_tools.md`](03_guardrails_tools.md) §3.4, guardrails
   come in two flavours: by *enforcement* (explicit runtime checks) and
   by *construction* (structural properties that make bad actions
   impossible). Traditional engineering hygiene — types, schemas, scoped
   credentials, declarative DAGs, narrow CLIs — *is* the by-construction
   layer. You can't get it from runtime checks; you can only stack
   runtime checks on top of it.

---

## Sources

- [Building Effective Agents — Anthropic](https://www.anthropic.com/engineering/building-effective-agents)
- [Agent Skills — Claude API Docs](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview)
- [MCP Tool Descriptions Are Smelly! (arXiv preprint)](https://arxiv.org/html/2602.14878v1)
- [The 2026 Data Engineering Roadmap — Medium](https://medium.com/@sanjeebmeister/the-2026-data-engineering-roadmap-building-data-systems-for-the-agentic-ai-era-8e7064c2cf55)
- [Harness, Scaffold, and the AI Agent Terms Worth Getting Right — Hugging Face](https://huggingface.co/blog/agent-glossary)
- [smolagents — Hugging Face Docs](https://huggingface.co/docs/smolagents/index)
- [Pydantic AI — Pydantic Docs](https://ai.pydantic.dev/)
