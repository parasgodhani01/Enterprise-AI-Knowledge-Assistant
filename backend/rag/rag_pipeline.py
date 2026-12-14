import os

from dotenv import load_dotenv
from pydantic import BaseModel
from langchain_openai import ChatOpenAI

from backend.rag.prompts import RAG_PROMPT
from backend.retrieval.reranker import retrieve_documents


load_dotenv()


class RAGAnswer(BaseModel):

    answer: str
    answerable: bool
    source_ids: list[int]


llm = ChatOpenAI(
    model=os.getenv("OPENAI_CHAT_MODEL", "gpt-5.4-mini"),
    max_retries=3
)

structured_llm = llm.with_structured_output(
    RAGAnswer,
    method="json_schema"
)

chain = RAG_PROMPT | structured_llm


def no_answer():

    return {
        "answer": "I could not find sufficient information in the available company documents.",
        "sources": []
    }


def generate_answer(question, department):

    # Step 1: Retrieve relevant documents
    results = retrieve_documents(
    query=question,
    department=department,
    top_k=3
)

    if not results:
        return no_answer()

    # Step 2: Prepare context
    context_parts = []
    sources = {"score_type": "cross_encoder"}

    for index, result in enumerate(results, start=1):

        payload = result.payload

        context_parts.append(
            f"Source ID: {index}\n"
            f"Document: {payload['title']}\n"
            f"Page: {payload['page']}\n"
            f"Content: {payload['text']}"
        )

        sources[index] = {
            "doc_id": payload["doc_id"],
            "title": payload["title"],
            "page": payload["page"],
            "score": round(result.score, 4)
        }

    context = "\n\n".join(context_parts)

    # Step 3: Generate answer
    response = chain.invoke({
        "context": context,
        "question": question
    })

    # Step 4: Validate response
    if not response or not response.answerable:
        return no_answer()

    if not response.source_ids:
        return no_answer()

    if any(
        source_id not in sources
        for source_id in response.source_ids
    ):
        return no_answer()

    # Step 5: Return answer and verified source IDs
    return {
        "answer": response.answer,
        "sources": [
            sources[source_id]
            for source_id in dict.fromkeys(response.source_ids)
        ]
    }


if __name__ == "__main__":

    question = input("Enter your question: ")

    result = generate_answer(
        question=question,
        department="engineering"
    )

    print("\nAnswer:")
    print(result["answer"])

    print("\nSources:")

    for source in result["sources"]:

        print(
            f"{source['title']} | "
            f"Page {source['page']} | "
            f"Score: {source['score']}"
        )