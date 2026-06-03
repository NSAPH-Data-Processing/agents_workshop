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

![Data Flows vs. Agentic Workflows](slides/agentic_data_flows.png)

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

## Stripping apart an Agent's components

![An Agent's components, layer by layer](slides/key_components.png)

**An agent is not one thing — it's a stack of nested layers.** Read the
diagram from the inside out.

At the centre is the **LLM — the base model.** By itself it's just a *text
completion function*: stateless, no loop, no memory between calls, no way to
read a file or call an API on its own. Powerful, but inert. It can't *do*
anything in the world.

Wrap it in a **harness — the execution layer** (the red boundary) and it
comes alive. The harness is "every piece of code, configuration, and
execution logic that isn't the model itself": the loop that drives *plan →
act → observe → revise*, plus state and persistence, memory, security and
governance, observability, and evals. This is the line the slide draws in
red and the equation on the right: **Agent = LLM + harness.** Everything
inside that red circle is the agent proper. Notably, the model is the
*smallest* part — most of the engineering lives in the harness, not the
weights.

Around that sits the **scaffolding — the domain layer:** what the model
*sees* on each turn (system prompt, tool descriptions, context, examples).
This is where your specific task and domain knowledge enter.

And reaching across the layers are **tools** (the agent's hands — how it acts
on the world) and **skills** (modular, pluggable capability packages the
harness loads on demand). They're drawn straddling the boundaries because
they're consumed by the harness but described in the scaffold.

The takeaway for the rest of the talk: when we say "configure an agent," we
are mostly *not* changing the model. We're choosing a harness and writing
scaffolding around a model someone else trained.

## LLMs: Pre-training and Post-training

![How an LLM is built and stored](slides/llm.png)

So where does that base model come from? Two stages, both of which write to
the weights — and which you, building a data flow, almost never perform
yourself.

**Pre-training** builds the *base model*. A massive transformer is trained
from random weights on **trillions of tokens** (web text, books, code,
papers). The result is a model that can do exactly one thing: **predict the
next token given a context.** This step sets the model's *ceiling* —
reasoning depth, coverage, code competence — and it's the most expensive,
most concentrated step in the whole stack (frontier labs, tens of thousands
of GPUs). You don't pre-train a model; you *pick* one.

**Post-training** is the fine-tuning performed *on top of* the base model to
make it useful and to install its **default behaviour at the weights level**:

- **Instruction / response training** (SFT) — so it follows instructions
  instead of just continuing text.
- **Alignment** — RLHF / DPO / Constitutional AI: making it helpful and
  harmless, teaching it what to refuse.
- **Reasoning** — training it to think before answering.

Crucial framing for later: post-training changes *how the model behaves by
default*, baked into the weights — as opposed to the harness and scaffold,
which shape behaviour *at runtime, from the outside.*

**How is an LLM stored?** The artefact both stages produce is just a folder
of files — and, importantly, **the format doesn't reveal whether a model is
pre- or post-trained; only the weight *values* differ:**

| file | holds |
|---|---|
| `model.safetensors` | the weights |
| `config.json` | architecture + hyperparameters |
| `tokenizer.json` | vocabulary / how text becomes tokens |

That folder is exactly what the inference layer loads — which is where we go
next.

## LLM Serving and Inference

![LLM inference, serving, and who calls the endpoint](slides/serving_inference.png)

Two words that get used interchangeably but name different things. Start at
the **heart of the diagram**.

**Inference** is the *act*: a **GPU + the model**, **tokens in → tokens out**.
One forward pass. That's the whole of what the model does — everything else on
this slide is plumbing around it. (Recall it's autoregressive: the model emits
one token at a time, which is why long answers cost more than long prompts.)

**Serving** is the *infrastructure* that wraps that engine and makes it
callable. Its defining feature is the **API endpoint** — the single door
every caller knocks on. The serving layer loads the weights onto the GPU and
keeps them resident, batches many requests into one forward pass, manages the
KV cache, and exposes that endpoint (very often an OpenAI-compatible one). If
inference is the engine firing, serving is the engine mounted in a car with an
ignition and a throttle.

**The same engine can be served from three places** — and from the caller's
side they look identical, just a different URL behind the same API:

- **Cloud LLM serving** — a frontier API (Anthropic, OpenAI, Gemini). Highest
  capability, zero ops, per-token pricing.
- **On-prem / on-device serving** — open weights on your own GPUs (vLLM, TGI)
  or a laptop (Ollama, llama.cpp). Data stays local; you run the stack.
- **Cloud agent serving (LLM + harness)** — a *managed runtime* where the
  vendor hosts not just the model but the harness too. The endpoint hands you
  a whole agent, not just a forward pass.

**Now the right side: who calls that endpoint?** Two very different consumers,
and the distinction is the spine of this whole talk:

- **Single-turn calls** — the **LLM-as-a-function** baseline. One prompt, one
  answer, no loop. This is where most LLM-in-data-science lives today:
  *text classification, summarization, entity resolution, labeling,* and the
  close cousin *embeddings / RAG*. No agent required.
- **A harness** — code that calls the endpoint *in a loop*, with tools and
  memory, turning the stateless model into an agent.

Notice both the harness and the single-turn caller are drawn **on-prem /
on-device**: they run *your* side of the API, calling *out* to whichever
serving location you chose. That decoupling sets up the question the slide
ends on — **where are an agent's LLM and harness hosted?** — which is exactly
what the next section answers.

## Agent = LLM + Harness

> *[Slide sketch — the same `Agent = LLM + harness` boxes drawn twice: ChatGPT
> on the left (everything inside the vendor's cloud), your data flow on the
> right (harness pulled back into your environment). To be rendered as a
> proper slide.]*

```
        CHATGPT (fully managed)                YOUR DATA FLOW (you own the harness)

  ┌─ your device ─┐                       ┌──── your environment ─────────────┐
  │  thin UI      │                       │  HARNESS  (your code: loop,        │
  │  (text box)   │                       │  tools, memory, data, creds,       │
  └───────┬───────┘                       │  audit logs)                       │
          │ HTTPS                          └───────────────┬───────────────────┘
  ┌─ OpenAI cloud ─────────────┐                           │ inference call
  │  HARNESS (loop, tools,      │                           ▼
  │  memory, scaffolding)       │                  ┌─ cloud / your GPUs ─┐
  │        │                    │                  │  MODEL SERVING       │
  │        ▼                    │                  │  (forward pass)      │
  │  MODEL SERVING (forward pass)│                 └──────────────────────┘
  └─────────────────────────────┘
   You control: the prompt.              You control: the harness (+ the data).
```

**The same equation, two very different deployments.** An agent is always
`LLM + harness` — but *who hosts the harness* is the decision that defines
the architecture.

In **ChatGPT**, everything is the vendor's. The browser or app is just a thin
client — **it is not the harness.** The loop, the tools (browsing, the code
sandbox, memory), the scaffolding (OpenAI's hidden system prompt), and the
model serving all run server-side on OpenAI's cloud. You bring exactly one
thing: the prompt.

In **your data flow**, you pull the harness back into your own environment.
The harness and the model serving are **decoupled** — the harness runs
wherever your code runs (a laptop, your server) and simply makes an
*inference call out* to a serving endpoint. That endpoint can be a frontier
API in the cloud, open weights on your own GPUs, or even a local model.

**Why this is the crux of the talk:** because the two halves separate, the
sensitive data, the tool credentials, and the audit logs can stay *inside the
harness, inside your environment* — while only the inference call leaves. The
model can be remote; the data stays local. That sovereignty is the whole
reason to build your own harness instead of just using ChatGPT — and it's
what our MVP demonstrates: a `smolagents` harness running locally, calling
out only for inference.