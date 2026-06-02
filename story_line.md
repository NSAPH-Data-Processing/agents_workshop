# Configuring AI Agents for Data Workflows: A Live Demo From Spec → Validated Pipeline

## Outline

* Understanding Data Flows and Agentic Workflows
* Stripping apart an Agent’s components
* LLMs: Pre-training and Post-training
* LLM serving and Inference
* Agent = LLM + Harness
* Scaffolding and Guardrails
* Demo Agentic Data Flow

## Understanding Data Flows and Agentic Workflows

![Data Flows vs. Agentic Workflows](agentic_data_flows.png)

**The phrase "agentic data flows" sits where two communities meet.** "Data
flow" belongs to data engineering; "agentic workflow" belongs to AI/LLM
engineering. To use the phrase precisely, we need both halves.

**A *data flow*** is the movement of data from a source to a destination
through one or more transformations. The intelligence lives in the engineers
who designed it: the pipeline is **deterministic** (same input → same output),
its topology is a **pre-defined DAG** authored by humans and changed through
code review, and it is **schema-driven** — data has known structure at every
stage. In short, a data flow is *a plan that data follows.*

**An *agentic workflow*** is a process in which one or more LLM-driven agents
decide what to do next *at runtime* — reason about a goal, choose tools,
observe results, and adjust. It is **non-deterministic**, **adaptive**, and
**goal-driven**: you tell it *what* to achieve, not *how*. The intelligence
lives at runtime, inside the agent. In short, an agentic workflow is *a goal
that an LLM figures out how to reach.*

These are not opposites — they're two ends of a spectrum, and most production
systems in 2026 are hybrids. Read the table left to right and you can watch one
turn into the other: data engineering → AI/LLM engineering, fixed
transformations → runtime decisions, deterministic → non-deterministic,
pre-defined DAG → adaptive, schema-driven → goal-driven.

**Our working definition — and the frame for this talk:**

> An *agentic data flow* is a data pipeline in which one or more LLM-driven
> agents make runtime decisions about how data is routed, transformed, or
> acted upon — replacing or augmenting the static DAG a traditional data flow
> relies on.

Specifically, today we take the strong reading shown in the callout: **the
agent is in charge.** It decides which data assets to pull, which
transformations to apply, and which artefacts to produce — *the DAG is
constructed at runtime by the agent, and the pipeline is whatever the agent
assembles.* That's what we'll build, live, by the end of the session.