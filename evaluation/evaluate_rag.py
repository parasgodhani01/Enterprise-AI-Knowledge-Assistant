import os
import re
import argparse
import tempfile
import time

from pathlib import Path

import mlflow
import pandas as pd
import numpy as np

from dotenv import load_dotenv

from evaluation.metrics import (
    precision_at_k,
    recall_at_k,
    hit_rate_at_k,
    reciprocal_rank,
    answer_f1,
    citation_precision,
    citation_recall
)

from backend.vectorstore.similarity_search import (
    search_documents
)

from backend.retrieval.hybrid_search import (
    hybrid_search
)

from backend.retrieval.reranker import (
    retrieve_documents
)

from backend.rag.rag_pipeline import generate_answer


load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

TOP_K = 3

DEPARTMENTS = {
    "engineering",
    "hr",
    "it",
    "operations",
    "support"
}


# MLflow configuration

mlflow.set_tracking_uri(
    os.getenv(
        "MLFLOW_TRACKING_URI",
        "http://127.0.0.1:5000"
    )
)

mlflow.set_experiment(
    os.getenv(
        "MLFLOW_EXPERIMENT_NAME",
        "nexora-rag-evaluation"
    )
)


# Dataset column validation

def find_column(df, candidates):

    for column in candidates:

        if column in df.columns:
            return column

    raise ValueError(
        f"Expected one of {candidates}. "
        f"Available columns: {df.columns.tolist()}"
    )


def load_dataset(limit=None):

    df = pd.read_csv(BASE_DIR / "golden_dataset.csv")

    df.columns = df.columns.str.strip().str.lower()

    question_col = find_column(
        df,
        ["question", "query"]
    )

    answer_col = find_column(
        df,
        ["expected_answer", "answer", "ground_truth"]
    )

    document_col = find_column(
        df,
        [
            "expected_doc_id",
            "expected_doc_ids",
            "doc_id",
            "document_id",
            "expected_document",
            "source_doc_id"
        ]
    )

    department_col = find_column(
    df,
    [
        "requester_department",
        "user_department",
        "department",
        "employee_department"
    ]
)

    df = df.rename(columns={
        question_col: "question",
        answer_col: "expected_answer",
        document_col: "expected_doc_ids",
        department_col: "department"
    })

    required = [
        "question",
        "expected_answer",
        "expected_doc_ids",
        "department"
    ]

    if df[required].isna().any().any():
        raise ValueError(
            "Golden dataset contains missing values."
        )

    return df.head(limit) if limit else df


# Extract document IDs

def get_document_ids(results):

    document_ids = []

    for result in results:

        if isinstance(result, dict):
            payload = result["payload"]
        else:
            payload = result.payload

        document_ids.append(
            str(payload["doc_id"]).upper()
        )

    return document_ids


def get_expected_ids(value):

    ids = re.findall(
        r"\b[A-Z]+-\d+\b",
        str(value).upper()
    )

    if not ids:
        raise ValueError(
            f"Invalid expected document ID: {value}"
        )

    return set(ids)


def get_department(value):

    department = str(value).strip().lower()

    if department in {
        "common", "all", "all_employees"
    }:
        return "engineering"

    if department not in DEPARTMENTS:
        raise ValueError(
            f"Unknown department: {department}"
        )

    return department


# Select retrieval experiment

def retrieve(question, department, method):

    if method == "semantic_search":

        return search_documents(
            query=question,
            department=department,
            top_k=TOP_K
        )

    if method == "hybrid_search":

        return hybrid_search(
            query=question,
            department=department,
            top_k=TOP_K
        )

    if method == "hybrid_reranking":

        return retrieve_documents(
            query=question,
            department=department,
            top_k=TOP_K
        )

    raise ValueError(f"Unknown method: {method}")


# Log results to MLflow

def log_results(records, metric_names):

    df = pd.DataFrame(records)

    summary = {
        metric: float(df[metric].mean())
        for metric in metric_names
    }

    summary["average_latency"] = float(
        df["latency"].mean()
    )

    summary["p95_latency"] = float(
        np.percentile(df["latency"], 95)
    )

    mlflow.log_metrics(summary)

    with tempfile.TemporaryDirectory() as directory:

        report = Path(directory) / "results.csv"

        df.to_csv(report, index=False)

        mlflow.log_artifact(str(report))

    print("\nFINAL RESULTS")

    for name, value in summary.items():

        print(f"{name}: {value:.4f}")


# Evaluate retrieval

def evaluate_retrieval(dataset, method):

    records = []

    with mlflow.start_run(run_name=method):

        mlflow.log_params({
            "retrieval_method": method,
            "top_k": TOP_K,
            "dataset": "golden_dataset.csv",
            "total_questions": len(dataset)
        })

        for index, (_, row) in enumerate(
            dataset.iterrows(), start=1
        ):

            question = str(row["question"])

            department = get_department(
                row["department"]
            )

            expected = get_expected_ids(
                row["expected_doc_ids"]
            )

            start = time.perf_counter()

            results = retrieve(
                question,
                department,
                method
            )

            latency = time.perf_counter() - start

            retrieved = get_document_ids(results)

            records.append({
                "question": question,
                "department": department,
                "expected_documents": sorted(expected),
                "retrieved_documents": retrieved,
                "precision_at_3": precision_at_k(
                    retrieved, expected
                ),
                "recall_at_3": recall_at_k(
                    retrieved, expected
                ),
                "hit_rate_at_3": hit_rate_at_k(
                    retrieved, expected
                ),
                "mrr_at_3": reciprocal_rank(
                    retrieved, expected
                ),
                "latency": latency
            })

            print(
                f"[{method}] {index}/{len(dataset)}"
            )

        log_results(records, [
            "precision_at_3",
            "recall_at_3",
            "hit_rate_at_3",
            "mrr_at_3"
        ])


# Evaluate complete RAG pipeline

def evaluate_answers(dataset):

    records = []

    with mlflow.start_run(run_name="full_rag_pipeline"):

        mlflow.log_params({
            "retrieval_method": "hybrid_reranking",
            "total_questions": len(dataset),
            "dataset": "golden_dataset.csv",
            "chat_model": os.getenv(
                "OPENAI_CHAT_MODEL", "unknown"
            )
        })

        for index, (_, row) in enumerate(
            dataset.iterrows(), start=1
        ):

            question = str(row["question"])

            department = get_department(
                row["department"]
            )

            expected_answer = str(
                row["expected_answer"]
            )

            expected_ids = get_expected_ids(
                row["expected_doc_ids"]
            )

            start = time.perf_counter()

            response = generate_answer(
                question=question,
                department=department
            )

            latency = time.perf_counter() - start

            answer = response["answer"]

            cited = [
                str(source["doc_id"]).upper()
                for source in response["sources"]
            ]

            records.append({
                "question": question,
                "department": department,
                "expected_answer": expected_answer,
                "generated_answer": answer,
                "expected_documents": sorted(expected_ids),
                "cited_documents": cited,
                "answer_f1": answer_f1(
                    answer, expected_answer
                ),
                "citation_precision": citation_precision(
                    cited, expected_ids
                ),
                "citation_recall": citation_recall(
                    cited, expected_ids
                ),
                "latency": latency
            })

            print(
                f"[Full RAG] {index}/{len(dataset)}"
            )

        log_results(records, [
            "answer_f1",
            "citation_precision",
            "citation_recall"
        ])


# Main execution

if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit",
        type=int,
        default=None
    )

    parser.add_argument(
        "--answers",
        action="store_true"
    )

    args = parser.parse_args()

    dataset = load_dataset(args.limit)

    if dataset.empty:
        raise ValueError("Evaluation dataset is empty.")

    methods = [
        "semantic_search",
        "hybrid_search",
        "hybrid_reranking"
    ]

    for method in methods:

        print(f"\nRunning: {method}")

        evaluate_retrieval(dataset, method)

    if args.answers:

        print("\nEvaluating generated answers")

        evaluate_answers(dataset)

    print("\nEvaluation completed successfully.")