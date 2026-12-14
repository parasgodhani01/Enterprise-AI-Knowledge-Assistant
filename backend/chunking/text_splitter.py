import json
import uuid
import tiktoken

from pathlib import Path
from langchain_text_splitters import RecursiveCharacterTextSplitter


def chunk_documents():

    input_path = Path("data/processed/cleaned_documents.jsonl")
    output_path = Path("data/processed/chunks.jsonl")

    tokenizer = tiktoken.get_encoding("cl100k_base")

    splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
        encoding_name="cl100k_base",
        chunk_size=250,
        chunk_overlap=40
    )

    records = []

    with input_path.open("r", encoding="utf-8") as file:

        for line in file:

            if not line.strip():
                continue

            document = json.loads(line)

            text = document["text"]
            metadata = document["metadata"]

            chunks = splitter.split_text(text)

            for index, chunk in enumerate(chunks):

                token_count = len(tokenizer.encode(chunk))

                chunk_key = (
                    f"{metadata['doc_id']}_"
                    f"{metadata['version']}_"
                    f"{metadata['page']}_{index}_{chunk}"
                )

                chunk_id = str(
                    uuid.uuid5(uuid.NAMESPACE_URL, chunk_key)
                )

                records.append({
                    "chunk_id": chunk_id,
                    "text": chunk,
                    "metadata": {
                        **metadata,
                        "chunk_index": index,
                        "token_count": token_count
                    }
                })

    if not records:
        raise ValueError("No chunks generated")

    with output_path.open("w", encoding="utf-8") as file:

        for record in records:

            file.write(
                json.dumps(record, ensure_ascii=False) + "\n"
            )

    print(f"Total chunks: {len(records)}")
    print(f"Output: {output_path}")

    return records


if __name__ == "__main__":
    chunk_documents()