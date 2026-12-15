import re
from collections import Counter


def precision_at_k(retrieved, expected, k=3):

    relevant = set(retrieved[:k]) & set(expected)

    return len(relevant) / k


def recall_at_k(retrieved, expected, k=3):

    if not expected:
        return 0.0

    relevant = set(retrieved[:k]) & set(expected)

    return len(relevant) / len(set(expected))


def hit_rate_at_k(retrieved, expected, k=3):

    relevant = set(retrieved[:k]) & set(expected)

    return float(bool(relevant))


def reciprocal_rank(retrieved, expected, k=3):

    for rank, doc_id in enumerate(retrieved[:k], start=1):

        if doc_id in expected:
            return 1.0 / rank

    return 0.0


def answer_f1(predicted, expected):

    predicted_tokens = re.findall(
        r"\w+", predicted.lower()
    )

    expected_tokens = re.findall(
        r"\w+", expected.lower()
    )

    common = Counter(predicted_tokens) & Counter(
        expected_tokens
    )

    matches = sum(common.values())

    if matches == 0:
        return 0.0

    precision = matches / len(predicted_tokens)
    recall = matches / len(expected_tokens)

    return 2 * precision * recall / (precision + recall)


def citation_precision(cited, expected):

    cited = set(cited)

    if not cited:
        return 0.0

    return len(cited & set(expected)) / len(cited)


def citation_recall(cited, expected):

    expected = set(expected)

    if not expected:
        return 0.0

    return len(set(cited) & expected) / len(expected)