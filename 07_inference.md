# 07 — Inference: What Actually Happens When You Call a Model

So far we've talked about agents, harnesses, scaffolds, tools, guardrails,
and how the open ecosystem fits together. We've treated *the model* as a
black box: text in, text out. This document opens that box.

**"Inference"** is what the model is *doing* every time the harness calls
it. It is the largest single contributor to the cost, latency, and
operational footprint of an agentic data flow, and it is the part of the
stack most often misunderstood (or skipped) in introductions.

This document defines inference, walks through what actually happens
during a model call, explains the two phases that dominate cost (prefill
and decode), names the parameters you can control, surveys where
inference runs in 2026, and connects all of it back to the agentic data
flow framing from the earlier documents.

---

## 1. The one-line summary

> **Inference is *using* a trained model: feeding it tokens and getting
> tokens back. Training builds the weights once; inference is what
> happens billions of times per day afterwards. In an agentic data flow,
> almost every cost, latency, and capacity question is an inference
> question.**

### 1.1 Serving vs. inference

Two words that get used interchangeably but name different things:

> **Inference** is the *act* — one forward pass, tokens in → tokens out
> (§3). **Serving** is the *infrastructure* that takes the stored model
> (the `model.safetensors` folder from §2.1) and makes it callable as a
> service, so many clients can run inference against it concurrently and
> reliably.

If inference is "the engine firing," serving is "the engine mounted in a
car with an ignition, a throttle, and a fuel system." On top of the raw
forward pass, a serving layer:

- **Loads the weights onto accelerators** and keeps them resident in
  GPU/TPU memory (re-loading 140 GB per request would be fatal).
- **Exposes an API endpoint** — usually HTTP/gRPC, very often an
  *OpenAI-compatible* `/v1/chat/completions` interface so clients are
  portable across backends.
- **Batches requests** — combines many users' tokens into one forward pass
  to keep the GPU busy (continuous / in-flight batching is the big
  throughput win).
- **Manages the KV cache** (§4.3) across requests — which is what makes
  prompt caching (§7.1) possible.
- **Schedules, queues, rate-limits, autoscales, and emits metrics**
  (tokens/sec, TTFT, utilisation).

The common serving engines: **vLLM, TGI, SGLang, TensorRT-LLM, Triton**
for self-hosting; **Ollama / llama.cpp** for local (these reappear in §6).
When you call the Claude or OpenAI API you're hitting *their* serving
layer — you never touch the weights, just the endpoint.

---

## 2. What inference is — and what it isn't

| Concept | What it is | When it happens |
|---|---|---|
| **Pretraining** | Updating the model's weights from random initialisation on web-scale data. Builds capability. | Once, by a frontier lab. Costs hundreds of millions of dollars. |
| **Post-training / fine-tuning** | Further weight updates on smaller, curated data. Adjusts behaviour. | Occasionally, by labs or specialised teams. Costs thousands to millions. |
| **Inference** | Running the model *forward* — no weight updates. The weights are read-only. | Every time you call the model. Costs fractions of a cent to dollars per call. |
| **In-context learning** | The model adapts its behaviour based on examples in the prompt — *without weight updates*. This is still inference. | Every call where the prompt contains demonstrations or instructions. |

A useful slogan: **training writes the brain, inference reads it.** When
you call the Claude API, hit a chatbot, or run an agent step, you are
doing inference. The weights are not changing.

**In-context learning is the simplest, most common use of inference.** A
single call with instructions or examples in the prompt — no loop, no tools,
no weight updates — is the **LLM-as-a-function** baseline: the workhorse of
LLM-in-data-science (classification, extraction, summarization, entity
matching, synthetic labels). It is *not* agentic; it is one forward pass.
See [`02_key_concepts.md`](02_key_concepts.md) §2.1 for the names this goes
by and the tasks it serves, and [`01_agentic_data_flows.md`](01_agentic_data_flows.md)
§4 for where it sits on the autonomy spectrum.

### 2.1 How trained models are stored on disk

A natural question once you separate *training* from *inference*: **what
is the artefact that training produces and inference loads?** The key
point for the presentation:

> **The storage format does *not* distinguish a pre-trained model from a
> post-trained one.** Both are just neural-network weights plus config and
> tokeniser. Post-training (SFT, RLHF/DPO) changes the *values* of the
> weights, not the container. A checkpoint is a checkpoint; the difference
> is provenance, not format.

A typical checkpoint (e.g. a Hugging Face model repo) is a folder:

| File | Holds |
|---|---|
| `model.safetensors` (or sharded `model-00001-of-0000N.safetensors` + an `…index.json`) | the weights (tensors) |
| `config.json` | architecture + hyperparameters (layers, hidden size, vocab size) |
| `tokenizer.json` / `tokenizer_config.json` / vocab files | how text ↔ token IDs |
| `generation_config.json` | default decoding params (temperature, top-p) |

The **weight container formats** you'll encounter:

| Format | Ecosystem / use |
|---|---|
| **safetensors** | The de facto standard. Raw tensors + small JSON header; no arbitrary-code execution (unlike pickle), fast zero-copy/mmap loading. |
| **PyTorch `.pt` / `.pth` / `.bin`** | Older default, pickle-based — the security risk safetensors was designed to fix. |
| **GGUF** | llama.cpp / local / edge. One self-contained file bundling weights + metadata + tokeniser; built for CPU inference and quantization (e.g. `Q4_K_M`). Successor to GGML. |
| **ONNX** | Cross-framework interchange. |
| **TF SavedModel / `.h5`** | TensorFlow / Keras. |

Orthogonal to the format is **precision / dtype** — fp32, fp16, bf16, or
quantized (int8, int4; AWQ, GPTQ, GGUF Q-variants). This is what makes one
copy of the *same* model 140 GB and another 4 GB (see §7.3).

**The one place post-training leaves a distinctive artefact:**
parameter-efficient fine-tuning (**LoRA / PEFT**) doesn't rewrite the base
weights — it ships tiny separate **adapters** (`adapter_model.safetensors`
+ `adapter_config.json`) applied *on top of* the frozen base model at load
time. So "a post-trained model" is either a full new weight set (same
format as the base) **or** a small adapter you stack on the pre-trained
one.

---

## 3. The mechanics — what one inference call actually does

The model only sees integers, not text. A single inference call has four
internal steps:

```
   text in        ──►  TOKENISATION   ──►   [9023, 412, 18, 7, ...]
   ([0,1,2,…] token IDs)                       │
                                               ▼
                                          FORWARD PASS
                                          (transformer layers,
                                           attention, FFN)
                                               │
                                               ▼
                                          SAMPLING
                                          (pick next token from
                                           a probability distribution)
                                               │
                                               ▼
                                          DETOKENISATION
                                               │
                                               ▼
                                          text out
```

Three things to internalise:

1. **Generation is autoregressive.** The model produces *one token at a
   time*. Each new token is appended to the running sequence, and the
   model runs again to predict the next one. The visible "streaming"
   effect in chat UIs is literally one forward pass per token.
2. **Tokens are not words.** A token is a chunk of bytes from a
   tokeniser's vocabulary — typically a sub-word fragment.
   `"Reproducibility"` might be 3 tokens; `"hi"` is 1. As a rough rule of
   thumb in English: 1 token ≈ 0.75 words ≈ 4 characters. All pricing,
   context limits, and latency calculations are denominated in tokens.
3. **Sampling is configurable.** The model emits a probability
   distribution over the entire vocabulary at each step. Inference
   parameters (next section) decide how a single token is *chosen* from
   that distribution.

---

## 4. The two phases: prefill and decode

This is the single most important thing to understand about LLM
inference. Every call has two internally distinct phases with very
different cost profiles.

### 4.1 Prefill (prompt processing)

The model ingests **the entire prompt in parallel**, computing
intermediate values (the "KV cache" — see below) for every prompt token
at once.

- **Compute-bound**: GPU is doing matrix multiplications at scale.
- Determines **time-to-first-token (TTFT)** — how long until the user
  sees the first character of the response.
- On a current generation accelerator, prefill for a 10,000-token prompt
  is roughly **200–400 ms**.

### 4.2 Decode (token generation)

The model generates **one output token at a time**, conditioned on the
prompt plus everything generated so far.

- **Memory-bandwidth-bound**: each new token requires reading the
  growing KV cache from GPU memory.
- Determines **inter-token latency** — how fast tokens stream after the
  first one.
- Typical throughput: **30–150 tokens/second** per request, depending on
  model and hardware.

### 4.3 The KV cache

To avoid recomputing the entire history at every decode step, the model
stores intermediate "key" and "value" activations for every token seen
so far. This is the **KV cache**. It is built up during prefill and
extended by one entry per decode step.

The KV cache is also the reason **prompt caching** (§7.1) is the largest
cost lever in 2026: a *cached prefix* means the provider already has a
KV cache for that prefix, so prefill is skipped entirely.

A useful mental model:

| Phase | What's slow | What it costs | What you pay for |
|---|---|---|---|
| **Prefill** | Compute | Input tokens | Length of the prompt |
| **Decode** | Memory bandwidth | Output tokens | Length of the response |

This is why providers price **input tokens cheaper than output tokens**
(typically 3–5× cheaper) and why long responses are disproportionately
expensive.

---

## 5. Inference parameters you can control

A small, important vocabulary:

| Parameter | What it does | Typical defaults |
|---|---|---|
| **Temperature** | Scales the probability distribution before sampling. 0 = deterministic (greedy); higher = more variety. | 0.0 for tool-using agents; 0.7 for creative tasks |
| **Top-p (nucleus sampling)** | Only sample from the smallest set of tokens whose cumulative probability is ≥ p. | 0.9–1.0 |
| **Top-k** | Only sample from the top k most-likely tokens. | 40–50, or off |
| **Max tokens** | Hard cap on output length. | Set per task; agent steps usually 1k–8k |
| **Stop sequences** | Strings that, when generated, end the response. | Task-specific |
| **Seed** | If set and supported, makes sampling reproducible for the same inputs. | Usually unset; set in evals |
| **Logit bias** | Manually nudge specific tokens up or down. | Rare outside specialised use cases |
| **Tool / function calling** | Switch the model into a mode where output is constrained to valid tool calls. | On for agents |
| **Reasoning / "thinking" budget** | (Claude extended thinking, OpenAI o-series, DeepSeek R1) Allocates extra inference budget for hidden reasoning tokens before the visible answer. | Off by default; expensive when on |

In an agentic data flow, **temperature ≈ 0 with structured tool calling**
is the typical default. Variability comes from the agent loop choosing
*which* tools to call, not from sampling noise.

---

## 6. Where inference runs

Inference can happen in four broad places, each with different
trade-offs:

| Where | Examples | Strengths | Trade-offs |
|---|---|---|---|
| **Frontier APIs (managed, closed weights)** | Anthropic, OpenAI, Google Gemini, xAI | Highest capability ceiling; zero ops; latest features (caching, batch, thinking) | Per-token pricing; data leaves your environment; vendor lock-in |
| **Hosted open-weight inference** | Together AI, Fireworks AI, Groq (LPU), AWS Bedrock, Vertex, Azure AI Foundry, Replicate | Open models without running GPUs; competitive pricing; some specialised hardware (Groq for latency) | Still per-token; still external |
| **Self-hosted on your GPUs** | vLLM, TGI, SGLang, Triton + open weights on your own H100/H200/B200 cluster | Data stays local; fixed cost; full control | Capex / opex; you operate the inference stack |
| **Local / on-device** | Ollama, llama.cpp, MLX, browser (Pyodide+WebLLM) on a laptop / Mac / edge device | Private; offline; free per call | Smaller models; lower throughput |

For a university IT environment, the realistic options are usually
**frontier API + hosted open-weight inference for most workloads, with
self-hosted for sensitive data**. Pure on-device is mostly for
prototyping and developer ergonomics.

### 6.1 Serving location ≠ harness location

This table is about where the *model is served* — not where the **harness**
(the agent's code; [`02_key_concepts.md`](02_key_concepts.md) §4) runs. The
two are **decoupled.** The harness runs wherever you run your code — most
often a laptop or your own server — and makes inference calls *out* to the
serving endpoint, which is usually a cloud API. So the everyday picture is a
**local (or on-prem) harness calling a remote serving endpoint.** Only in
managed runtimes (Anthropic Managed Agents, OpenAI Assistants, Bedrock
Agents) and consumer products like ChatGPT is the harness *also* hosted by
the vendor.

This is the lever for **data sovereignty**: keep the harness — and therefore
the sensitive data, tool credentials, and audit logs it touches — inside your
own environment, while still calling a frontier model's serving endpoint in
the cloud. The data stays local even when the model is remote.

---

## 7. The 2026 cost and latency levers

The headline price of a model (per million input/output tokens) is the
sticker price. The price you actually pay depends heavily on which of
these levers you pull.

### 7.1 Prompt caching

If a chunk of your prompt is *stable* across calls — system prompt, tool
descriptions, retrieved documents — providers can keep its KV cache warm
and skip prefill on subsequent calls. In 2026 this is the single largest
cost lever:

| Provider | Discount on cached input | Mechanics |
|---|---|---|
| **Anthropic Claude** | ~90% (cache reads at 0.1×; writes at 1.25× for 5-min TTL or 2.0× for 1-hour TTL) | Explicit cache markers in the API; controllable TTL |
| **OpenAI** | ~50% | Automatic above ~1,024-token stable prefix |
| **Google Gemini** | Up to ~90% | Explicit context caching, charged per-hour for storage |
| **DeepSeek** | ~90% | Automatic on stable prefixes |

Practical consequence: **the order of content in your prompt matters
enormously.** Put stable content (system prompt, tool specs, long
reference docs) *first*; volatile content (the user's current question)
*last*. The same prompt rearranged can be 5–10× cheaper.

### 7.2 Batch APIs

If a workload is not latency-sensitive (overnight reports, eval runs,
bulk document processing), providers offer **batch inference** at
typically **50% off**. The trade-off is wall-clock: results return
within a window (often 24h) rather than seconds.

### 7.3 Quantization

In self-hosted inference, reducing weight precision (FP16 → INT8 → INT4)
shrinks memory footprint, increases throughput, and lets you run bigger
models on smaller hardware — at some quality cost. Modern 4-bit
quantization (AWQ, GPTQ, GGUF formats) typically loses very little
quality on instruction-tuned models.

### 7.4 Speculative decoding

A small "draft" model proposes several tokens at once; the big "target"
model verifies them in a single forward pass, accepting whichever
prefix matches. Typical speedup: **2–3×** with no quality loss. Built
into vLLM, TGI, and most hosted APIs.

### 7.5 Reasoning / thinking modes

A separate cost class. Models like Claude with extended thinking, OpenAI's
o-series, and DeepSeek R1 can be allocated a *reasoning budget* — extra
inference work the user never sees, used to produce a better final
answer. This typically **multiplies** the inference cost of a call,
sometimes by 10× or more. Worth it for hard tasks; wasteful otherwise.

### 7.6 Streaming vs non-streaming

Streaming returns tokens as they're decoded; non-streaming waits for the
full response. Same total cost, but streaming dramatically improves
perceived latency in user-facing systems. For pipeline agents nobody is
watching, non-streaming is fine.

---

## 8. Why inference matters extra for agents

Single-shot LLM use ("summarise this document") involves *one* inference
call. An agent involves *many*, and the cost structure compounds in
ways that surprise people new to the territory:

- **Every loop iteration is an inference call.** Plan → tool → observe →
  re-plan = at least one inference per cycle, often more.
- **Traces grow over a run.** Each iteration adds prior reasoning and
  tool results to the context. By turn 20, the agent may be processing
  a 50k-token context every step.
- **Tool descriptions are paid for on every call.** If the agent has 30
  tools advertised, their JSON schemas are in the prompt every turn.
- **Reasoning modes multiply per call.** A 10-step agent each calling a
  reasoning model with a generous thinking budget can easily produce a
  $5 task.

Concrete implications:

1. **Prompt caching is non-optional for agents.** The system prompt and
   tool specs are stable; cache them. Otherwise you re-prefill them
   every turn.
2. **Tool inventories should be lean.** Every tool description is a
   per-call tax.
3. **Context management is an inference optimisation, not a polish
   step.** Trimming, summarising, or offloading old turns directly cuts
   cost.
4. **Eval and observability must report tokens.** "Tokens per task" is
   the right metric, not "API calls."

---

## 9. How inference connects back to the rest of the stack

Tying this to the earlier documents:

- **`02 Key concepts`:** the *harness* is what issues the inference
  call. The *scaffold* is what fills the prompt sent on each call.
  Skills load progressively (their bundled files only enter the prompt
  when triggered) precisely to keep inference cost down.
- **`03 Guardrails & tools`:** every tool description is part of the
  inference cost; every input/output guardrail adds its own inference
  cost (model-based) or compute (deterministic). Guardrails *by
  construction* are free at inference time; that's part of why they're
  the cheapest layer.
- **`04 Ecosystem`:** pretraining and post-training are *write*
  operations on the model; inference is the *read* operation. Frontier
  labs own pretraining; the inference layer is the most contested part
  of the stack — many vendors, many price points.
- **`05 Traditional tools`:** reproducibility practices localise
  non-determinism to the inference step. With a pinned model + low
  temperature + (optionally) a seed, you can make even inference
  approximately reproducible.
- **`06 Open data flows`:** the inference serving layer (vLLM, Ollama,
  TGI) is the open counterpart to the managed API. The model you run
  there is the same kind of artefact; the cost shape just shifts from
  per-token to per-GPU-hour.

---

## 10. Implications for *agentic data flows*

For the presentation, the right slide-ready takeaways are:

1. **Inference is what you actually pay for.** Choosing a model is
   choosing a per-token price; designing an agent is choosing how many
   tokens you will spend per task.
2. **The two phases (prefill / decode) explain almost all of the cost
   and latency intuition.** Long prompts are expensive at prefill; long
   answers are expensive at decode; prompt caching attacks prefill;
   max-tokens limits attack decode.
3. **Prompt caching is the lever to pull first.** Put stable content at
   the top of the prompt and enable caching. Many agent workloads see
   5–10× cost reductions for nothing more.
4. **Where you run inference is a sovereignty and cost decision, not a
   capability one.** Open-weight inference at a hosted provider (or on
   your own GPUs) is competitive with frontier APIs for most agent
   workloads; the trade-offs are about *control*, not *intelligence*.
5. **Agents amplify inference cost.** Every loop iteration is a fresh
   call; the smart-hands part of an agentic data flow is also the most
   expensive part. Plan accordingly: budget tokens per task, cap loop
   depth, and instrument tokens as a first-class metric alongside
   latency.

A useful framing for the audience:

> Inference is the engine running every time the agent thinks.
> Pretraining built it; post-training tuned it; the harness drives it;
> the scaffold tells it what to look at. **Everything else in the
> presentation is design decisions *around* inference. Inference itself
> is what's running.**

---

## Sources

- [LLM Inference: Prefill, Decode, KV Cache & Cost Guide — Morph](https://www.morphllm.com/llm-inference)
- [Inside LLM Inference: KV Cache, Prefill, and the Decode Bottleneck — Towards AI](https://pub.towardsai.net/inside-llm-inference-kv-cache-prefill-and-the-decode-bottleneck-1ea12d883123)
- [From Prompt to Prediction: Understanding Prefill, Decode, and the KV Cache — Machine Learning Mastery](https://machinelearningmastery.com/from-prompt-to-prediction-understanding-prefill-decode-and-the-kv-cache-in-llms/)
- [Prefill vs Decode: LLM Inference Phases Explained — Redis](https://redis.io/blog/prefill-vs-decode/)
- [KV Cache Explained — Morph](https://www.morphllm.com/kv-cache-explained)
- [Disaggregated LLM Inference — Medium](https://medium.com/@thillaic/disaggregated-llm-inference-how-splitting-prefill-and-decode-changes-everything-7404d09d5ec2)
- [Anthropic API Pricing 2026: Models, Caching, Batch & Optimization — Finout](https://www.finout.io/blog/anthropic-api-pricing)
- [Prompt Caching with OpenAI, Anthropic, and Google Models — PromptHub](https://www.prompthub.us/blog/prompt-caching-with-openai-anthropic-and-google-models)
- [Prompt Caching: Cost & Performance Analysis Across Providers — Artificial Analysis](https://artificialanalysis.ai/models/caching)
- [Gemini API Pricing 2026 — MetaCTO](https://www.metacto.com/blogs/the-true-cost-of-google-gemini-a-guide-to-api-pricing-and-integration)
- [OpenAI API Pricing Explained 2026 — AI Cost Calc](https://aicostcalc.net/blog/openai-api-pricing-explained-2026)
- [AI API Pricing in 2026: What You Actually Pay — DEV Community](https://dev.to/neverknowsbest_5e174c23a3/ai-api-pricing-in-2026-what-you-actually-pay-for-gpt-55-claude-opus-gemini-and-20-models-3ani)
