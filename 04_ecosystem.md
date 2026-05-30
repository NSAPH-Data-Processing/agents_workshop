# 04 — The AI Ecosystem: Pretraining, Post-training, Harnesses, Scaffolding

This document maps the **layers of the agent stack** and **who builds what**
at each layer. It continues from [`02_key_concepts.md`](02_key_concepts.md)
(which defined harness and scaffolding) and
[`03_guardrails_tools.md`](03_guardrails_tools.md) (which placed tools and
guardrails inside those layers).

The motivating question: *if I'm building an agentic data flow, where does
each part come from, and which players in the AI ecosystem do I depend on?*

---

## 1. The four layers, top to bottom

| Layer | What it produces | Who pays | Time horizon |
|---|---|---|---|
| **Pretraining** | A base model with broad world knowledge and language ability | Frontier labs (hundreds of millions to billions of dollars per training run) | Months per generation; major release every 6–12 months |
| **Post-training** | A model that is helpful, harmless, instruction-following, and good at tool use | Same labs; specialised fine-tuning houses; some end users | Weeks to months |
| **Harness** | A runtime that turns a model into an agent (loop, memory, tools, security, observability, evals) | Framework developers and platform vendors; agent product teams | Active engineering; iterates weekly |
| **Scaffolding** | The prompts, tool descriptions, context, and skills that adapt the agent to a specific task / domain | App developers, domain experts, prompt engineers | Days to weeks; changes with every feature |

The layers are **nested**: scaffolding wraps the harness, which wraps the
post-trained model, which is a fine-tune of the pretrained model. Each
layer constrains the one above it. A great scaffold cannot rescue a bad
model; a great model is useless without a harness; a great harness without
scaffolding does nothing in particular.

---

## 2. Pretraining

### What it is

Pretraining is *building the base model*. A massive transformer is trained
from random weights on a curated corpus measured in trillions of tokens
(web text, books, code, scientific papers, multilingual data, synthetic
data). The result is a base model that can predict the next token given a
context, with broad world knowledge baked in.

This is the most expensive and most concentrated step in the stack.

### Who plays here

Realistically, the universe of organisations doing serious pretraining
fits on one slide:

- **US frontier labs:** Anthropic (Claude), OpenAI (GPT), Google DeepMind
  (Gemini), Meta (Llama, open weights), xAI (Grok).
- **Chinese labs:** Alibaba (Qwen, open weights), DeepSeek (V3/R1, open
  weights), Moonshot (Kimi), Zhipu (GLM), 01.AI.
- **European labs:** Mistral (open + commercial), Aleph Alpha.
- **Specialty / academic:** Allen AI (OLMo, fully open including data),
  EleutherAI, smaller research efforts.

Pretraining requires roughly: tens of thousands of high-end GPUs/TPUs, a
team of dozens to hundreds of researchers, and a data pipeline most
organisations cannot replicate. **If you are building an agentic data flow,
you are almost certainly *not* pretraining a model.** You are picking one.

### What pretraining determines

The base model's **ceiling capabilities** — reasoning depth, multilingual
coverage, code competence, factual recall on long-tail knowledge, context
window size. No amount of post-training or scaffolding can lift the ceiling.
You can only get closer to it.

---

## 3. Post-training

### What it is

Post-training is everything done to the base model *after* the big
pretraining run to make it useful and safe:

- **Supervised fine-tuning (SFT):** train on curated instruction/response
  pairs to make the model follow instructions.
- **Preference learning:** RLHF (reinforcement learning from human
  feedback), RLAIF (from AI feedback), DPO (direct preference
  optimisation), and successors. The model learns which of two responses
  humans (or AI judges) prefer.
- **Constitutional AI / safety training:** train the model to follow a set
  of stated principles and to refuse certain requests. Anthropic's
  signature method.
- **Tool-use / function-calling training:** train the model to emit
  structured tool calls reliably (Gemma 4's six dedicated function-calling
  tokens are a recent concrete example).
- **Domain or task fine-tuning:** further fine-tune for code, medicine,
  legal, customer support, agentic behaviour benchmarks (GAIA, SWE-bench,
  etc.).

### Who plays here

- **The same labs** that did the pretraining (most post-training is done
  in-house).
- **Specialised fine-tuning providers:** Together AI, Fireworks AI,
  OctoML, Lamini, Predibase. They offer LoRA/QLoRA fine-tuning on open
  models, often with managed inference.
- **Domain fine-tuners:** Cohere (enterprise retrieval), Adept (computer
  use), Cursor (coding), Glean (enterprise search). They take open or
  licensed bases and post-train heavily for a vertical.
- **You, the end user**, *only if* you have a meaningful dataset and a
  reason that scaffolding alone is not enough. In 2026, this is rare —
  context engineering and skills usually beat fine-tuning for most
  use-cases.

### What post-training determines

The model's **default behaviour**: tone, refusal patterns, instruction
adherence, tool-call format reliability, alignment with provider policy.
It is also where most of the *safety* properties are installed at the
weights level (as opposed to in the harness via guardrails).

---

## 4. Harness

### What it is

The runtime layer that turns a post-trained model into an agent. From
[`02_key_concepts.md`](02_key_concepts.md): the six components are
**orchestration & tool use, state & persistence, memory, security &
governance, observability, evals.**

### Who plays here

This layer is the most crowded and the most rapidly changing.

- **Open-source agent frameworks:**
  - LangChain / **LangGraph** (most ubiquitous; graph-based orchestration)
  - **LlamaIndex** (originally retrieval-focused; now full agent stack)
  - **Pydantic AI** (typed, production-oriented, Python-first)
  - **smolagents** (HuggingFace; minimal; code-as-action agents)
  - **CrewAI** (role-based multi-agent)
  - **AutoGen** (Microsoft Research; multi-agent conversations)
  - **DSPy** (programmatic prompting, optimisation-oriented)
  - **Mastra**, **Letta**, **Haystack**, **Google ADK**, **OpenAI Agents SDK** (open-source)
- **Commercial / managed harnesses:**
  - **Anthropic Managed Agents** (Claude-native)
  - **OpenAI Assistants / Agent Platform**
  - **AWS Bedrock Agents**
  - **Google Vertex AI Agent Builder**
  - **Microsoft Copilot Studio / Azure AI Foundry**
- **Specialised coding-agent harnesses:** Claude Code, Cursor, Aider,
  Codex CLI, Windsurf, Continue.
- **Infrastructure adjacent:** vector DBs (Qdrant, Weaviate, Pinecone,
  pgvector), MCP server ecosystem, observability tooling (LangSmith,
  Langfuse, Phoenix/Arize, Pydantic Logfire, Helicone), evals
  (Braintrust, DeepEval, Promptfoo, Ragas), guardrails (Guardrails AI,
  NeMo Guardrails, Llama Guard).

This is the layer where **most enterprise AI engineering jobs in 2026
actually live.** "AI engineer" usually means harness engineer.

### What the harness determines

Whether the agent can be **operated** in production: reliability under
failure, auditability, latency, cost, security, debuggability. The model
sets the ceiling on intelligence; the harness sets the ceiling on
deployability.

---

## 5. Scaffolding

### What it is

The prompts, tool descriptions, context, and skills that **adapt a general
agent to a specific task or domain**. The behaviour-shaping layer from
[`02_key_concepts.md`](02_key_concepts.md), now including Skills.

### Who plays here

Effectively *everyone shipping an agent feature*: product engineers,
domain experts, prompt engineers, librarians and analysts curating
context, operations staff writing skills for institutional workflows.

The tooling on this layer is comparatively light:

- **Prompt & skill authoring:** plain Markdown, increasingly through
  IDE-style helpers (Claude Code, Cursor).
- **Skill registries:** `agentskills.io` (open standard), Anthropic's
  managed skill store, internal skill libraries.
- **Eval and iteration tools:** Braintrust, PromptLayer, Logfire, LangSmith,
  Phoenix — overlap with the harness layer.
- **Context engineering platforms:** MCP servers, semantic layers (Cube,
  dbt Semantic Layer), retrieval pipelines.

This layer is where **institutional knowledge enters the system.** A
hospital, a university, a tax authority cannot pretrain a model; they may
not fine-tune one; but they absolutely write the skills, prompts, and
tool descriptions that make a generic agent into *their* agent.

### What scaffolding determines

Whether the agent does the **right thing for this task in this
organisation**: does it understand our data, our policies, our jargon, our
edge cases? Scaffolding is where domain knowledge is encoded and where
most product differentiation happens.

---

## 6. Where are the lines, really?

The boundaries are real but porous:

- **Pretraining ↔ post-training:** in practice, "continued pretraining"
  on domain corpora blurs the line. The lab decides where pretraining
  stops and post-training begins.
- **Post-training ↔ scaffolding:** fine-tuning on your own data is a form
  of post-training, but it competes with scaffolding (skills, retrieval,
  better prompts). In 2026, the consensus is *try scaffolding first*; only
  fine-tune when you have a clear evidence that scaffolding has hit a
  wall.
- **Harness ↔ scaffolding:** tool descriptions live in the scaffold; tool
  execution lives in the harness. A skill bundles both. In practice the
  same engineer often writes both.
- **Harness ↔ infrastructure:** the harness depends on infra (vector DBs,
  inference servers, sandboxes). Where the harness "stops" and "infra"
  starts is a matter of project structure.

A useful diagram:

```
          ▲  scaffolding   ←  app teams, domain experts
          │                   (days–weeks; changes per feature)
          │
          │  harness        ←  agent framework / platform teams
          │                   (weeks; iterates constantly)
          │
          │  post-training  ←  frontier labs + fine-tuning specialists
   layers │                   (months; matters when model updates)
          │
          │  pretraining    ←  frontier labs only
          │                   (months–years; you pick one)
          │
          ▼  silicon, data centres, energy
```

---

## 7. Implications for *agentic data flows*

For a presentation on agentic data flows aimed at a Harvard IT Summit
audience, this layering is useful in a few specific ways:

1. **"Where is the model coming from?" is the wrong first question.**
   Almost all decisions a university IT department makes about agentic
   systems live in the harness and scaffolding layers. The model is a
   procurement choice, not an engineering one.
2. **Most of the team's effort lives in the top two layers.** Harness
   selection (build vs. buy vs. open-source assembly) and scaffolding /
   skill authoring is where institutional time and money go.
3. **Open vs. closed varies by layer.** Open base models (Llama, Qwen,
   DeepSeek, Mistral) are competitive with closed at many tasks; open
   harnesses (LangGraph, Pydantic AI, smolagents) are competitive with
   closed at the framework level; open guardrails and evals exist. *You
   can build an entirely open agentic data flow.* (Step 6 picks this up.)
4. **Vendor lock-in concentrates at specific layers.** Pretraining and
   managed harness layers are where you most easily get locked in;
   scaffolding (especially via skills and MCP) is more portable. Choose
   accordingly.

A slide-ready framing:

> The model is the engine. Post-training is the tuning. The harness is
> the car around the engine. The scaffolding is the route, the cargo, and
> the rules of the road. **Different players own different layers, and
> your team's job is almost certainly the top two.**

---

## Sources

- [Building Effective Agents — Anthropic](https://www.anthropic.com/engineering/building-effective-agents)
- [Harness, Scaffold, and the AI Agent Terms Worth Getting Right — Hugging Face](https://huggingface.co/blog/agent-glossary)
- [The Agent Harness — MongoDB](https://www.mongodb.com/company/blog/technical/agent-harness-why-llm-is-smallest-part-of-your-agent-system)
- [Pydantic AI — Pydantic Docs](https://ai.pydantic.dev/)
- [smolagents — Hugging Face Docs](https://huggingface.co/docs/smolagents/index)
- [The best open source frameworks for building AI agents in 2026 — Firecrawl](https://www.firecrawl.dev/blog/best-open-source-agent-frameworks)
- [Open-Source vs Commercial LLMs: The Complete Guide (2026) — SitePoint](https://www.sitepoint.com/opensource-vs-commercial-llms-the-complete-guide-2026/)
- [The 2026 Data Engineering Roadmap — Medium](https://medium.com/@sanjeebmeister/the-2026-data-engineering-roadmap-building-data-systems-for-the-agentic-ai-era-8e7064c2cf55)
