# Nexora Technologies — synthetic enterprise knowledge base

Nexora Technologies is a fictional B2B software and AI enterprise. All policies, thresholds, approvals, dates and company details in this dataset are invented for development and evaluation. They are not real employer policies or legal guidance. Public company handbook formats were used as general inspiration, not copied: https://handbook.gitlab.com/handbook/ and https://www.atlassian.com/incident-management/handbook/.

## Contents
- `data/raw/`: 50 searchable PDFs, two pages each, ten per department (hr, it, operations, support, engineering).
- `data/manifest.csv`: document IDs, titles, relative paths, versions, dates, owners, classification, access level, page count and SHA-256 checksums.
- `evaluation/golden_dataset.csv`: 50 answerable questions, one per document, with expected answers and one-based page citations.
- `evaluation/additional_tests.csv`: 10 access-denied, 5 unsupported, and 5 page-two procedure/evidence cases. All cases are manually authored synthetic fixtures, not independent real-user data.
- `scripts/`: PDF generation program and editable policy source text.

## Installation into existing project
Extract the zip into a temporary folder. Copy/merge `data`, `evaluation` and optionally `scripts` into your repository root, keeping existing files. Do not overwrite backend/frontend code. Existing `.gitignore` may exclude `data/raw/`; keep the synthetic generator/source committed for reproducibility if desired. Keep actual confidential files and credentials out of Git.

## Regeneration (optional)
From project root in your Python virtual environment:
```
pip install reportlab
python scripts/generate_enterprise_dataset.py --output .
```
The generator overwrites its named outputs. It regenerates content and recalculates checksums; PDF bytes can differ between runs. It does not need an LLM API key.

## RAG ingestion boundary
Only ingest PDFs from `data/raw/`. Do not ingest `evaluation/`, `scripts/` or this README; these contain expected answers and would leak evaluation labels. Join each PDF to its manifest row and preserve one-based page numbers for citations. PDF libraries often use zero-based page indices.

## Simulated authorization model
40 documents have access_level=all_employees and 10 have access_level=department_restricted (two per department). For this demo, assume authenticated employees are authorized for their own department's restricted documents; approved admins can access across departments. These are simplified test roles, not production policy. Enforce authorization using trusted identity claims and vector-store filters before retrieval, not solely in an LLM prompt. Cache keys must be authorization-scoped. For denied or missing information return a generic insufficient-authorized-evidence response without disclosing restricted document existence or content.

## Evaluation and limitations
This starter corpus includes highly similar document structures, overlapping concepts (e.g., IT versus customer support SLAs, internal versus external incident updates), exceptions and numeric requirements. It is a small synthetic baseline, not representative of all real enterprise files. All primary answerable questions are on page 1 and the 5 extra procedure questions are on page 2. Add paraphrases, multi-hop questions, revised policies, OCR documents and separate independently authored holdout data before making performance claims. No RAG pipeline or authentication is implemented by this dataset alone.
