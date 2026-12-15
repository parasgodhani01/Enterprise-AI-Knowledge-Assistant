from backend.rag.rag_pipeline import retrieve_documents

results = retrieve_documents(
    query="What is the minimum password length?",
    department="engineering",
    top_k=3
)

print("Retrieved chunks:", len(results))

for result in results:

    if isinstance(result, dict):
        payload = result["payload"]
    else:
        payload = result.payload

    print("\n" + "=" * 50)

    print("Available metadata fields:")
    print(list(payload.keys()))

    print("\nMetadata values:")

    for key, value in payload.items():

        if key not in {
            "text",
            "content",
            "chunk_text",
            "page_content",
            "embedding"
        }:
            print(f"{key}: {value}")