import re
import json
from pathlib import Path


def clean_text(text):

    # Remove company header
    text = re.sub(
        r"^\s*NEXORA / TECHNOLOGIES[^\n]*$",
        "",
        text,
        flags=re.M
    )

    # Remove repeated document banner
    text = re.sub(
        r"^\s*EMPLOYEE KNOWLEDGE BASE / "
        r"(?:POLICY & PROCEDURE|OPERATING INSTRUCTIONS)\s*$",
        "",
        text,
        flags=re.M
    )

    # Remove repeated footer
    text = re.sub(
        r"^\s*SYNTHETIC TRAINING DOCUMENT \| "
        r"Not an actual company policy[^\n]*$",
        "",
        text,
        flags=re.M
    )

    # Normalize spaces
    lines = [
        re.sub(r"[ \t]+", " ", line).strip()
        for line in text.splitlines()
    ]

    text = "\n".join(lines)

    # Remove excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def preprocess_documents():

    input_path = Path("data/processed/documents.jsonl")
    output_path = Path("data/processed/cleaned_documents.jsonl")

    records = []
    seen = set()
    original_chars = 0
    cleaned_chars = 0

    with input_path.open("r", encoding="utf-8") as file:

        for line in file:

            if not line.strip():
                continue

            record = json.loads(line)

            metadata = record["metadata"]
            original_text = record["text"]

            page_id = (
                metadata["doc_id"],
                metadata["version"],
                metadata["page"]
            )

            if page_id in seen:
                raise ValueError(f"Duplicate page: {page_id}")

            cleaned_text = clean_text(original_text)

            if not cleaned_text:
                raise ValueError(f"Empty page: {page_id}")

            original_chars += len(original_text)
            cleaned_chars += len(cleaned_text)

            records.append({
                "text": cleaned_text,
                "metadata": {
                    **metadata,
                    "synthetic": True
                }
            })

            seen.add(page_id)

    if not records:
        raise ValueError("No valid records found")

    with output_path.open("w", encoding="utf-8") as file:

        for record in records:
            file.write(
                json.dumps(record, ensure_ascii=False) + "\n"
            )

    reduction = (
        (original_chars - cleaned_chars) / original_chars
    ) * 100

    print(f"Pages processed: {len(records)}")
    print(f"Original characters: {original_chars}")
    print(f"Cleaned characters: {cleaned_chars}")
    print(f"Text reduction: {reduction:.2f}%")
    print(f"Output: {output_path}")

    return records


if __name__ == "__main__":
    preprocess_documents()