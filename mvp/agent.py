"""Main entry point for the MVP.

Usage:
    python agent.py --entry_point county_daily
    python agent.py --entry_point state_monthly --model anthropic/claude-haiku-4-5
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any

import httpx
import pandas as pd
from smolagents import CodeAgent, LiteLLMModel
from smolagents.models import ChatMessage, MessageRole, Model
from smolagents.monitoring import TokenUsage

import tools
from plan import PRODUCTS, compute_plan
from prompts import build_task_prompt

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"


class HarvardBedrockModel(Model):
    """Minimal smolagents model for Harvard's AIS Bedrock gateway.

    The gateway accepts Bedrock Runtime-style URLs:
        {base}/model/{model_id}/invoke

    but returns Anthropic Messages-style JSON. LiteLLM's direct Anthropic
    provider posts to /v1/messages, which is why it fails against this gateway.
    """

    def __init__(self, model_id: str, api_base: str, api_key: str):
        super().__init__(model_id=model_id)
        self.api_base = api_base.rstrip("/")
        self.api_key = api_key

    def generate(
        self,
        messages: list[ChatMessage | dict],
        stop_sequences: list[str] | None = None,
        response_format: dict[str, str] | None = None,
        tools_to_call_from: list[Any] | None = None,
        **kwargs: Any,
    ) -> ChatMessage:
        completion = self._prepare_completion_kwargs(
            messages=messages,
            stop_sequences=stop_sequences,
            response_format=response_format,
            tools_to_call_from=None,
            flatten_messages_as_text=True,
            **kwargs,
        )

        system_parts: list[str] = []
        request_messages: list[dict[str, Any]] = []
        for message in completion["messages"]:
            role = message["role"]
            content = message.get("content", "")
            if role == "system":
                system_parts.append(str(content))
            elif role in {"user", "assistant"}:
                request_messages.append({"role": role, "content": content})
            else:
                request_messages.append({"role": "user", "content": str(content)})

        payload: dict[str, Any] = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": completion.get("max_tokens", 4096),
            "messages": request_messages,
        }
        if system_parts:
            payload["system"] = "\n\n".join(system_parts)
        if stop_sequences:
            payload["stop_sequences"] = stop_sequences

        url = f"{self.api_base}/model/{self.model_id}/invoke"
        headers = {
            "x-api-key": self.api_key,
            "content-type": "application/json",
            "accept": "application/json",
        }
        response = httpx.post(url, headers=headers, json=payload, timeout=120)
        response.raise_for_status()
        data = response.json()

        text = "".join(
            block.get("text", "")
            for block in data.get("content", [])
            if block.get("type") == "text"
        )
        usage = data.get("usage", {})
        return ChatMessage(
            role=MessageRole.ASSISTANT,
            content=text,
            raw=data,
            token_usage=TokenUsage(
                input_tokens=usage.get("input_tokens", 0),
                output_tokens=usage.get("output_tokens", 0),
            ),
        )


def _seed_entry_input(entry_point: str) -> Path:
    """Make sure data/{entry_point}.csv exists so dry-run can plan against it.

    snakemake --dry-run still verifies that the *input file at the entry
    point* exists (it just doesn't run any commands). For the demo we
    create a tiny but schema-correct CSV if the user hasn't placed one.
    """
    DATA.mkdir(exist_ok=True)
    path = DATA / f"{entry_point}.csv"
    if path.exists():
        return path

    spatial, temporal = entry_point.split("_", 1)
    rows: list[dict] = []
    if spatial == "county":
        ids = [("001", "01"), ("002", "01"), ("003", "02")]
        spatial_cols = lambda cid, sid: {"county_id": cid, "state_id": sid}
    else:
        ids = [("01",), ("02",)]
        spatial_cols = lambda sid: {"state_id": sid}

    if temporal == "daily":
        time_rows = [{"date": "2026-01-01"}, {"date": "2026-01-02"}]
    elif temporal == "monthly":
        time_rows = [{"year": 2026, "month": 1}, {"year": 2026, "month": 2}]
    else:  # yearly
        time_rows = [{"year": 2026}]

    value = 0
    for id_tuple in ids:
        for tr in time_rows:
            value += 1
            rows.append({**spatial_cols(*id_tuple), **tr, "value": value})

    pd.DataFrame(rows).to_csv(path, index=False)
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--entry_point",
        required=True,
        choices=PRODUCTS,
        help="One of the six dataset products to use as the pipeline input.",
    )
    parser.add_argument(
        "--model",
        default=os.environ.get("MVP_MODEL", "anthropic/claude-haiku-4-5"),
        help="LiteLLM model id (default: env MVP_MODEL or anthropic/claude-haiku-4-5).",
    )
    parser.add_argument(
        "--max_steps",
        type=int,
        default=8,
        help="Maximum agent loop iterations.",
    )
    args = parser.parse_args()

    plan = compute_plan(args.entry_point)
    print(f"[harness] entry_point        = {plan.entry_point}")
    print(f"[harness] expected outputs   = {plan.expected_outputs}")
    print(f"[harness] expected edges     :")
    for e in plan.edges:
        print(f"[harness]   {e.source} --[{e.script}]--> {e.target}")

    # Short-circuit: nothing to produce.
    if not plan.expected_outputs:
        print(
            f"[harness] {plan.entry_point} is at the top of the lattice; "
            "no downstream products are reachable. Nothing for the agent to do."
        )
        return 0

    seeded = _seed_entry_input(plan.entry_point)
    print(f"[harness] seeded entry input = {seeded}")

    tools.set_entry_point(plan.entry_point)
    task = build_task_prompt(plan)

    bedrock_base = os.environ.get("ANTHROPIC_BEDROCK_BASE_URL")
    if bedrock_base and args.model.startswith("us.anthropic."):
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY must be set when using ANTHROPIC_BEDROCK_BASE_URL."
            )
        model = HarvardBedrockModel(
            model_id=args.model,
            api_base=bedrock_base,
            api_key=api_key,
        )
    else:
        model = LiteLLMModel(model_id=args.model)
    agent = CodeAgent(
        tools=[tools.write_snakefile, tools.validate],
        model=model,
        max_steps=args.max_steps,
    )

    print(f"[harness] handing off to agent (model={args.model})...\n")
    result = agent.run(task)
    print("\n[harness] agent finished. Final report:")
    print(result)

    snakefile = ROOT / "Snakefile"
    if snakefile.exists():
        print(f"\n[harness] Snakefile written to {snakefile}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
