"""Phase 15: benchmark response caching without changing the RAG pipeline.

Run from project root: python -u -m evaluation.cache_benchmark --limit 5
"""
import argparse
import faulthandler
import importlib
import os
import sys
import tempfile
import time
import traceback
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def import_checked(name):
    print(f"[Startup] Importing {name}...", flush=True)
    try:
        module = importlib.import_module(name)
    except SystemExit as exc:
        raise RuntimeError(f"{name} called SystemExit({exc.code!r}) during import") from exc
    print(f"[Startup] {name} OK", flush=True)
    return module


def initialize():
    """Load the explicit .env before importing backend dependencies."""
    global mlflow, np, pd, get_usage_metadata_callback
    global rc, get_cache_metrics, reset_cache_metrics, calculate_usage

    dotenv = import_checked("dotenv")
    env_path = PROJECT_ROOT / ".env"
    if not env_path.is_file():
        raise FileNotFoundError(f"Missing environment file: {env_path}")
    dotenv.load_dotenv(dotenv_path=env_path, override=False)
    print(f"[Startup] Environment loaded: {env_path}", flush=True)

    mlflow = import_checked("mlflow")
    np = import_checked("numpy")
    pd = import_checked("pandas")
    callbacks = import_checked("langchain_core.callbacks")
    get_usage_metadata_callback = callbacks.get_usage_metadata_callback
    rc = import_checked("backend.cache.response_cache")
    metrics = import_checked("backend.cache.cache_metrics")
    get_cache_metrics = metrics.get_cache_metrics
    reset_cache_metrics = metrics.reset_cache_metrics
    cost = import_checked("evaluation.cost_evaluation")
    calculate_usage = cost.calculate_usage
    cache = import_checked("backend.cache.redis_cache")

    if not rc.RESPONSE_CACHE_ENABLED:
        raise RuntimeError("Set RESPONSE_CACHE_ENABLED=true in .env")
    if not cache.CACHE_ENABLED:
        raise RuntimeError("Set CACHE_ENABLED=true in .env")
    print("[Startup] Checking Redis...", flush=True)
    if not cache.redis_client.ping():
        raise RuntimeError("Redis did not respond to PING")
    print("[Startup] Redis OK", flush=True)


def measure_request(question, department, owner_id, scenario):
    before = get_cache_metrics()
    start = time.perf_counter()
    with get_usage_metadata_callback() as callback:
        response = rc.cached_answer(
            question=question, department=department, owner_id=owner_id
        )
    latency = time.perf_counter() - start
    after = get_cache_metrics()
    hits = after["hits"] - before["hits"]
    misses = after["misses"] - before["misses"]
    bypasses = after["bypasses"] - before["bypasses"]
    if hits + misses + bypasses != 1:
        raise RuntimeError(
            "Expected exactly one cache event per request; verify "
            "record_cache_event calls in response_cache.py. "
            f"Observed hits={hits}, misses={misses}, bypasses={bypasses}."
        )
    usage = calculate_usage(callback.usage_metadata)
    cost = usage["estimated_chat_cost_usd"]
    if hits == 1 and not callback.usage_metadata:
        cost = 0.0
    return {
        "scenario": scenario,
        "question": question,
        "department": department,
        "latency": latency,
        "cache_hit": hits,
        "cache_miss": misses,
        "cache_bypass": bypasses,
        "total_tokens": usage["total_tokens"],
        "chat_cost_usd": cost,
        "usage_captured": bool(callback.usage_metadata),
    }, response


def summarize_results(results):
    summary = {}
    for scenario in ("baseline", "cold_cache", "warm_cache"):
        group = results[results["scenario"] == scenario]
        if group.empty:
            raise ValueError(f"No results for {scenario}")
        summary[f"{scenario}_avg_latency"] = float(group["latency"].mean())
        summary[f"{scenario}_p95_latency"] = float(np.percentile(group["latency"], 95))
        summary[f"{scenario}_avg_tokens"] = float(group["total_tokens"].mean())
        summary[f"{scenario}_hit_rate"] = float(group["cache_hit"].mean())
        summary[f"{scenario}_cost_coverage"] = float(group["chat_cost_usd"].notna().mean())
        if group["chat_cost_usd"].notna().all():
            summary[f"{scenario}_avg_cost"] = float(group["chat_cost_usd"].mean())
    baseline = summary["baseline_avg_latency"]
    warm = summary["warm_cache_avg_latency"]
    if baseline > 0 and warm > 0:
        summary["latency_reduction_percent"] = (1 - warm / baseline) * 100
        summary["speedup"] = baseline / warm
    baseline_cost = summary.get("baseline_avg_cost")
    warm_cost = summary.get("warm_cache_avg_cost")
    if baseline_cost is not None and baseline_cost > 0 and warm_cost is not None:
        summary["chat_cost_reduction_percent"] = (1 - warm_cost / baseline_cost) * 100
    return summary


def run_benchmark(limit=5):
    if limit <= 0:
        raise ValueError("Limit must be positive.")
    initialize()
    dataset_path = PROJECT_ROOT / "evaluation" / "golden_dataset.csv"
    dataset = pd.read_csv(dataset_path).head(limit)
    if dataset.empty:
        raise ValueError("Evaluation dataset is empty.")
    required = {"question", "requester_department"}
    if not required.issubset(dataset.columns):
        raise ValueError(f"Missing dataset columns: {required - set(dataset.columns)}")
    departments = {"engineering", "hr", "it", "operations", "support"}
    cases = []
    for index, (_, row) in enumerate(dataset.iterrows(), start=1):
        if pd.isna(row["question"]) or not str(row["question"]).strip():
            raise ValueError(f"Empty question at row {index}")
        department = str(row["requester_department"]).strip().lower()
        if department not in departments:
            raise ValueError(f"Invalid department at row {index}: {department}")
        cases.append((str(row["question"]), department))

    print(f"Loaded {len(cases)} questions. Connecting to MLflow...", flush=True)
    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000"))
    mlflow.set_experiment(os.getenv("MLFLOW_EXPERIMENT_NAME", "nexora-rag-evaluation"))
    print("MLflow experiment selected. Running benchmark...", flush=True)
    reset_cache_metrics()
    records = []
    benchmark_id = str(uuid4())
    with mlflow.start_run(run_name="redis_response_cache_benchmark"):
        mlflow.log_params({
            "questions": len(cases),
            "cache_ttl": rc.RESPONSE_TTL,
            "embedding_cache": "enabled",
            "benchmark_scope": "response_cache_service",
            "cost_scope": "chat_models_only",
            "scenario_order": "baseline,cold_cache,warm_cache",
        })
        for index, (question, department) in enumerate(cases, start=1):
            owner_id = f"benchmark-{benchmark_id}-{index}:{department}"
            print(f"\nQuestion {index}/{len(cases)}", flush=True)
            with patch.object(rc, "RESPONSE_CACHE_ENABLED", False):
                baseline, _ = measure_request(question, department, owner_id, "baseline")
            print(f"Baseline: {baseline['latency']:.6f}s", flush=True)
            cold, cold_response = measure_request(question, department, owner_id, "cold_cache")
            print(f"Cold: {cold['latency']:.6f}s", flush=True)
            warm, warm_response = measure_request(question, department, owner_id, "warm_cache")
            print(f"Warm: {warm['latency']:.6f}s | Hit: {warm['cache_hit']}", flush=True)
            if warm["cache_hit"] == 1 and cold_response != warm_response:
                raise AssertionError("Cached response differs from original.")
            records.extend([baseline, cold, warm])

        results = pd.DataFrame(records)
        summary = summarize_results(results)
        cache_metrics = get_cache_metrics()
        mlflow.log_metrics(summary)
        mlflow.log_metrics({f"cache_{key}": float(value) for key, value in cache_metrics.items()})
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "cache_results.csv"
            results.to_csv(path, index=False)
            mlflow.log_artifact(str(path))
        print("\nFINAL CACHE BENCHMARK RESULTS", flush=True)
        for key, value in summary.items():
            print(f"{key}: {value:.6f}")
        print("\nCACHE METRICS")
        for key, value in cache_metrics.items():
            print(f"{key}: {value}")
        if summary["warm_cache_hit_rate"] < 1:
            print("\nWARNING: Some repeated requests were not served from cache.")
        if any(summary[f"{scenario}_cost_coverage"] < 1 for scenario in ("baseline", "cold_cache", "warm_cache")):
            print("WARNING: Some chat-model costs are unknown; missing costs were not treated as zero.")
    return summary


def main():
    faulthandler.enable()
    print("Starting Redis cache benchmark...", flush=True)
    print(f"Running file: {__file__}", flush=True)
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()
    try:
        run_benchmark(args.limit)
    except SystemExit as exc:
        print(f"Unexpected SystemExit: {exc.code!r}", file=sys.stderr, flush=True)
        traceback.print_exc()
        return 1
    except Exception:
        traceback.print_exc()
        return 1
    print("Benchmark completed successfully.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
