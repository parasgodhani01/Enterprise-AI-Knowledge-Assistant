import csv
import hashlib
import json
from pathlib import Path

import pymupdf


def ingest_documents(root=Path(".")):

    root = root.resolve()
    raw_dir = root / "data" / "raw"
    manifest = root / "data" / "manifest.csv"
    output = root / "data" / "processed" / "documents.jsonl"

    output.parent.mkdir(parents=True, exist_ok=True)

    records = []
    errors = []
    seen = set()

    with manifest.open(encoding="utf-8-sig", newline="") as file:

        for row in csv.DictReader(file):

            try:
                path = (root / row["relative_path"]).resolve()

                # Validate file location
                if not path.is_relative_to(raw_dir.resolve()) or path.suffix.lower() != ".pdf":
                    raise ValueError("Invalid PDF path")

                # Validate access metadata
                if (
                    row["access_level"] not in {
                        "all_employees", "department_restricted"
                    }
                    or not row["department"]
                    or not row["doc_id"]
                ):
                    raise ValueError("Invalid access metadata")

                if row["status"] != "active":
                    continue

                if row["doc_id"] in seen:
                    raise ValueError("Duplicate document ID")

                # Validate file integrity
                pdf_bytes = path.read_bytes()

                if hashlib.sha256(pdf_bytes).hexdigest() != row["sha256"]:
                    raise ValueError("Checksum mismatch")

                pages = []

                # Extract PDF text
                with pymupdf.open(
                    stream=pdf_bytes, filetype="pdf"
                ) as pdf:

                    if pdf.needs_pass:
                        raise ValueError("Password-protected PDF")

                    if len(pdf) != int(row["page_count"]):
                        raise ValueError("Page count mismatch")

                    for page in pdf:

                        text = page.get_text(sort=True).strip()

                        if not text:
                            raise ValueError(
                                f"Empty or scanned page {page.number + 1}"
                            )

                        pages.append({
                            "text": text,
                            "metadata": {
                                **row,
                                "page": page.number + 1
                            }
                        })

                records.extend(pages)
                seen.add(row["doc_id"])

            except Exception as exc:
                errors.append((row.get("doc_id", "unknown"), str(exc)))

    if errors:
        for doc_id, error in errors:
            print(f"FAILED {doc_id}: {error}")

        raise RuntimeError("Ingestion failed; output not updated")

    if not records:
        raise RuntimeError("No pages extracted")

    # Save extracted documents
    with output.open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"Documents processed: {len(seen)}")
    print(f"Pages extracted: {len(records)}")
    print(f"Output: {output}")

    return records


if __name__ == "__main__":
    ingest_documents()