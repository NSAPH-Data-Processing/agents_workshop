# 01 — Agentic Data Flows: Getting the Terms Right

Before we can present on *agentic data flows*, we need to be precise about the
vocabulary. The phrase sits at the intersection of two established communities
— **data engineering** (which owns "data flow") and **AI / LLM systems**
(which owns "agentic workflow"). Each community uses these words in slightly
different ways, and the new phrase "agentic data flows" is still settling.

This document defines each term in the way it is most commonly used in 2026,
shows where the meanings overlap, and proposes a working definition for the
presentation.

---

## 1. "Data flow" — the data-engineering meaning

In data engineering and software architecture, **a data flow is the movement
of data from a source to a destination, usually through one or more
transformations.** The emphasis is on *data in motion*: where it comes from,
what is done to it, and where it ends up.

Common ways the term appears:

| Usage | What it means |
|---|---|
| **Data Flow Diagram (DFD)** | A modelling notation that shows processes, data stores, external entities, and the arrows of data between them. Used in systems analysis since the 1970s. |
| **Dataflow programming** | A programming paradigm where the program is modelled as a directed graph of operations; data "flows" along the edges. |
| **Data pipeline / ETL / ELT** | A concrete implementation of a data flow: ingest → transform → load. Tools like Airflow, dbt, Dagster, Prefect, and Spark live here. |
| **Streaming data flow** | Continuous, low-latency movement of events (Kafka, Flink, Google Cloud Dataflow, Apache Beam). |

Key properties traditional data flows are expected to have:

- **Deterministic**: the same input produces the same output.
- **Pre-defined topology**: the DAG (directed acyclic graph) is authored by a
  human and changes via code review.
- **Idempotent and observable**: every step has metrics, logs, and lineage.
- **Schema-driven**: data has known structure at each stage.

In short, a data flow is a *plan that data follows*. The intelligence lives
in the engineers who designed the pipeline, not in the pipeline itself.

---

## 2. "Agentic workflow" — the AI / LLM meaning

In the LLM community, an **agentic workflow is a process in which one or more
AI agents (typically LLM-driven) decide what to do next at runtime** — they
reason about a goal, choose tools, observe results, and adjust their plan.

A widely cited framing comes from Anthropic's *Building Effective Agents*
(2024), which separates two architectures that are often lumped together:

- **Workflows** — "LLMs and tools are orchestrated through predefined code
  paths." The control flow is written by a human; the LLM fills in the
  reasoning at known steps. Common patterns: prompt chaining, routing,
  parallelization, orchestrator-workers, evaluator-optimizer.
- **Agents** — "LLMs dynamically direct their own processes and tool usage."
  The LLM itself decides the sequence of steps, often in a loop of *plan →
  act → observe → revise*, until a goal is met or it asks a human for help.

In practice, the umbrella term **"agentic workflow"** is used loosely to cover
both — any workflow where an LLM is doing non-trivial decision-making, tool
use, or planning, rather than just being called as a function inside a fixed
pipeline. Vendors (IBM, ServiceNow, Dataiku, Automation Anywhere) use it this
way.

Key properties of agentic workflows:

- **Non-deterministic**: the same input can produce different action
  sequences.
- **Goal-driven, not step-driven**: the system is told *what* to achieve, not
  *how*.
- **Tool-using**: the agent calls APIs, queries databases, runs code,
  searches the web.
- **Adaptive**: the plan can change based on intermediate results, errors, or
  new information.

In short, an agentic workflow is *a goal that an LLM figures out how to
reach*. The intelligence lives at runtime, inside the agent.

---

## 3. Side-by-side

| Dimension | Data flow | Agentic workflow |
|---|---|---|
| **Primary object in motion** | Data (rows, events, files) | Decisions and tool calls (data moves as a side-effect) |
| **Who decides the next step?** | The author of the DAG, at design time | The LLM agent, at runtime |
| **Control flow** | Static, declarative | Dynamic, emergent |
| **Determinism** | Expected | Not expected; managed via evals and guardrails |
| **Failure mode** | Job fails loudly, retries on a schedule | Agent loops, hallucinates, or asks for help |
| **Observability primitive** | Lineage, metrics, schemas | Traces of prompts, tool calls, and reasoning steps |
| **Maturity** | ~50 years of practice | ~3 years of practice at scale |

The two are *not* opposites — they sit on a spectrum from fully
pre-determined orchestration to fully autonomous agents. Most production
systems in 2026 are hybrids.

---

## 4. "Agentic data flows" — the emerging phrase

"Agentic data flows" is not yet a term with a single, canonical definition.
In current usage (industry blogs, conference talks, vendor marketing through
2026) it tends to mean one of three things, and presentations should be
explicit about which:

1. **Data flows that contain agents as steps.**
   A mostly traditional pipeline (Airflow, dbt, Dagster) where one or more
   nodes are LLM agents that perform a task the engineer can't express
   declaratively — e.g., classify free-text tickets, reconcile fuzzy entity
   matches, decide whether a record needs human review.
   *The pipeline is still in charge; the agent is a smart transformer.*

2. **Agents that drive data flows.**
   An agent is given a goal ("produce the weekly revenue report",
   "investigate this anomaly") and chooses which data sources to pull, which
   transformations to apply, and which artefacts to produce. The DAG is
   constructed at runtime by the agent.
   *The agent is in charge; the pipeline is whatever the agent assembles.*

3. **Data infrastructure built for agents to consume.**
   The "agentic" adjective describes the *consumer*, not the flow itself: data
   products, semantic layers, MCP servers, and context stores designed so
   that agents can find, understand, and use data reliably. This is the
   sense in which 2026 data-engineering roadmaps talk about "context
   engineering" as the new core skill.
   *The flow is traditional; it's optimised for an agentic downstream.*

These three readings have very different implications for architecture,
governance, and team skills, so a presentation on the topic should pick one
(or explicitly cover the spectrum).

---

## 5. Proposed working definition for the presentation

> **An *agentic data flow* is a data pipeline in which one or more LLM-driven
> agents make runtime decisions about how data is routed, transformed, or
> acted upon — replacing or augmenting the static DAG that a traditional
> data flow relies on.**

This definition:

- Keeps "data flow" anchored in its data-engineering meaning (movement +
  transformation of data).
- Adds "agentic" as a modifier that specifically denotes *runtime
  decision-making by an LLM agent*, in the Anthropic sense.
- Is broad enough to cover all three readings above, but narrow enough to
  exclude "we put a chatbot next to our warehouse" and "we used ChatGPT to
  write some SQL".

---

## 6. Open questions to resolve before Step 2

These are worth pinning down before we go further:

1. **Which of the three readings is the presentation's primary frame?**
   (Agents-as-steps, agents-as-orchestrators, or data-for-agents.)
2. **Audience assumption** — Harvard IT Summit attendees: do we assume they
   know what an LLM agent is, or do we need a 2-minute primer?
3. **Scope of examples** — research / academic data flows (grants, IRB,
   library, learning analytics) vs. generic enterprise examples?
4. **Stance on hype** — do we present agentic data flows as a current
   production reality, an emerging pattern, or a research direction? Each
   framing changes the evidence we need.

---

## Sources

- [What are Agentic Workflows? — IBM](https://www.ibm.com/think/topics/agentic-workflows)
- [Building Effective Agents — Anthropic](https://www.anthropic.com/engineering/building-effective-agents)
- [Agentic Workflows in 2026: The ultimate guide — Vellum](https://www.vellum.ai/blog/agentic-workflows-emerging-architectures-and-design-patterns)
- [What are Agentic Workflows? — ServiceNow](https://www.servicenow.com/platform/what-are-agentic-workflows.html)
- [Agentic workflows guide — Dataiku](https://www.dataiku.com/stories/blog/agentic-workflows)
- [AI Workflows vs. AI Agents — Prompt Engineering Guide](https://www.promptingguide.ai/agents/ai-workflows-vs-ai-agents)
- [Agentic Workflows vs Non-Agentic AI — Galileo](https://galileo.ai/blog/agentic-vs-non-agentic-ai-guide)
- [The 2026 Data Engineering Roadmap: Building Data Systems for the Agentic AI Era — Medium](https://medium.com/@sanjeebmeister/the-2026-data-engineering-roadmap-building-data-systems-for-the-agentic-ai-era-8e7064c2cf55)
