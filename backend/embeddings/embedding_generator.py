import json

from pathlib import Path
from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings


load_dotenv()


def generate_embeddings():

    input_path = Path("data/processed/chunks.jsonl")
    output_path = Path("data/processed/embeddings.jsonl")

    model = OpenAIEmbeddings(
        model="text-embedding-3-small",
        dimensions=1536,
        max_retries=3
    )

    with input_path.open("r", encoding="utf-8") as file:

        chunks = [
            json.loads(line)
            for line in file
            if line.strip()
        ]

    if not chunks:
        raise ValueError("No chunks available")

    texts = [chunk["text"] for chunk in chunks]

    # Generate embeddings
    vectors = model.embed_documents(texts)

    # Validate embeddings
    if len(vectors) != len(chunks):
        raise ValueError("Embedding count mismatch")

    if any(len(vector) != 1536 for vector in vectors):
        raise ValueError("Invalid embedding dimensions")

    with output_path.open("w", encoding="utf-8") as file:

        for chunk, vector in zip(chunks, vectors):

            record = {
                **chunk,
                "embedding": vector,
                "embedding_model": "text-embedding-3-small"
            }

            file.write(
                json.dumps(record, ensure_ascii=False) + "\n"
            )

    print(f"Total chunks: {len(chunks)}")
    print(f"Embeddings generated: {len(vectors)}")
    print(f"Vector dimensions: {len(vectors[0])}")
    print(f"Output: {output_path}")


if __name__ == "__main__":
    generate_embeddings()