import argparse
import json
import time
import tempfile

from pathlib import Path

import mlflow
import pandas as pd
import numpy as np

from dotenv import load_dotenv
from langchain_core.callbacks import (
    get_usage_metadata_callback
)

load_dotenv()

from backend.rag.rag_pipeline import generate_answer

from evaluation.evaluate_rag import (
    load_dataset,
    get_department
)


# USD per one million tokens
# Input, cached input, output

MODEL_PRICES = {
    "gpt-5.4-mini": (0.75, 0.075, 4.50),
    "gpt-5-mini": (0.25, 0.025, 2.00),
    "gpt-4o-mini": (0.15, 0.075, 0.60)
}


def get_model_price(model):

    for name, prices in MODEL_PRICES.items():

        if model == name or model.startswith(name + "-"):
            return prices

    return None


def calculate_usage(usage_metadata):

    input_tokens = 0
    output_tokens = 0
    cached_tokens = 0

    total_cost = 0.0

    unknown_models = []

    for model, usage in usage_metadata.items():

        inputs = usage.get("input_tokens", 0)

        outputs = usage.get("output_tokens", 0)

        cached = (
            usage.get("input_token_details", {})
            .get("cache_read", 0)
        )

        cached = min(cached, inputs)

        input_tokens += inputs
        output_tokens += outputs
        cached_tokens += cached

        prices = get_model_price(model)

        if prices is None:

            unknown_models.append(model)
            continue

        input_price, cached_price, output_price = prices

        cost = (
            (inputs - cached) * input_price
            + cached * cached_price
            + outputs * output_price
        ) / 1_000_000

        total_cost += cost

    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cached_tokens": cached_tokens,
        "total_tokens": input_tokens + output_tokens,
        "estimated_chat_cost_usd": (
            total_cost
            if not unknown_models and usage_metadata
            else None
        ),
        "unknown_models": unknown_models
    }


def run_cost_evaluation(limit=10):

    dataset = load_dataset(limit)

    if dataset.empty:
        raise ValueError("Evaluation dataset is empty.")

    records = []

    with mlflow.start_run(
        run_name="token_and_cost_evaluation"
    ):

        mlflow.log_params({
            "total_questions": len(dataset),
            "cost_currency": "USD",
            "cost_scope": "chat_models_only",
            "pricing_tier": "standard"
        })

        mlflow.log_dict(
            MODEL_PRICES,
            "model_prices.json"
        )

        for index, (_, row) in enumerate(
            dataset.iterrows(), start=1
        ):

            question = str(row["question"])

            department = get_department(
                row["department"]
            )

            start = time.perf_counter()

            with get_usage_metadata_callback() as callback:

                generate_answer(
                    question=question,
                    department=department
                )

            latency = time.perf_counter() - start

            usage = calculate_usage(
                callback.usage_metadata
            )

            records.append({
                "question": question,
                "department": department,
                **usage,
                "latency": latency,
                "usage_by_model": json.dumps(
                    callback.usage_metadata
                )
            })

            cost = usage["estimated_chat_cost_usd"]

            cost_display = (
                f"${cost:.6f}"
                if cost is not None
                else "Unknown"
            )

            print(
                f"[Cost Evaluation] "
                f"{index}/{len(dataset)} | "
                f"Tokens: {usage['total_tokens']} | "
                f"Cost: {cost_display}",
                flush=True
            )

        results = pd.DataFrame(records)

        summary = {
            "average_input_tokens":
                float(results["input_tokens"].mean()),

            "average_output_tokens":
                float(results["output_tokens"].mean()),

            "average_total_tokens":
                float(results["total_tokens"].mean()),

            "total_tokens":
                float(results["total_tokens"].sum()),

            "total_cached_tokens":
                float(results["cached_tokens"].sum()),

            "average_latency":
                float(results["latency"].mean()),

            "p95_latency":
                float(np.percentile(results["latency"], 95)),

            "usage_capture_rate":
                float((results["total_tokens"] > 0).mean()),

            "cost_coverage":
                float(
                    results["estimated_chat_cost_usd"]
                    .notna().mean()
                )
        }

        if results["estimated_chat_cost_usd"].notna().all():

            average_cost = float(
                results["estimated_chat_cost_usd"].mean()
            )

            summary["average_chat_cost_usd"] = average_cost

            summary["total_chat_cost_usd"] = float(
                results["estimated_chat_cost_usd"].sum()
            )

            summary["chat_cost_per_1000_requests"] = (
                average_cost * 1000
            )

            summary["chat_cost_per_10000_requests"] = (
                average_cost * 10000
            )

        mlflow.log_metrics(summary)

        with tempfile.TemporaryDirectory() as directory:

            report = Path(directory) / "cost_results.csv"

            results.to_csv(report, index=False)

            mlflow.log_artifact(str(report))

        print("\nFINAL COST RESULTS")

        for metric, value in summary.items():

            print(f"{metric}: {value:.6f}")

        if summary["usage_capture_rate"] < 1:

            print(
                "\nWARNING: Some token usage was not captured."
            )

        if summary["cost_coverage"] < 1:

            print(
                "\nWARNING: Some model prices or usage "
                "metadata are missing."
            )


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit",
        type=int,
        default=10
    )

    args = parser.parse_args()

    run_cost_evaluation(args.limit)