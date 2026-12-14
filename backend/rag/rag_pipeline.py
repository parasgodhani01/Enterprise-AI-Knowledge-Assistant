import os

from dotenv import load_dotenv
from pydantic import BaseModel
from langchain_openai import ChatOpenAI

from backend.rag.prompts import RAG_PROMPT
from backend.retrieval.reranker import retrieve_documents

from backend.guardrails.input_guard import (
    validate_input,
    is_suspicious,
    contains_secret
)

from backend.guardrails.output_guard import verify_grounding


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

    # 1. Input guardrails
    if not validate_input(question):

        return {
            "answer": "I cannot process this request.",
            "sources": []
        }

    # 2. Retrieve documents
    results = retrieve_documents(
        query=question,
        department=department,
        top_k=3
    )

    # 3. Filter retrieved content
    results = [
        result for result in results
        if not is_suspicious(result.payload["text"])
        and not contains_secret(result.payload["text"])
    ]

    if not results:
        return no_answer()

    context_parts = []
    sources = {}
    evidence = {}

    # 4. Prepare context
    for index, result in enumerate(results, start=1):

        payload = result.payload

        context_parts.append(
            f"Source ID: {index}\n"
            f"Document: {payload['title']}\n"
            f"Page: {payload['page']}\n"
            f"Content: {payload['text']}"
        )

        evidence[index] = payload["text"]

        sources[index] = {
            "doc_id": payload["doc_id"],
            "title": payload["title"],
            "page": payload["page"],
            "score": round(result.score, 4),
            "score_type": "cross_encoder"
        }

    context = "\n\n".join(context_parts)

    # 5. Generate answer
    response = chain.invoke({
        "context": context,
        "question": question
    })

    if not response or not response.answerable:
        return no_answer()

    # 6. Validate citations
    if not response.source_ids:
        return no_answer()

    if any(
        source_id not in sources
        for source_id in response.source_ids
    ):
        return no_answer()

    source_ids = list(dict.fromkeys(response.source_ids))

    # 7. Verify answer grounding
    grounded = verify_grounding(
        llm=llm,
        question=question,
        answer=response.answer,
        evidence=[
            evidence[source_id]
            for source_id in source_ids
        ]
    )

    if not grounded:
        return no_answer()

    # 8. Return validated answer
    return {
        "answer": response.answer,
        "sources": [
            sources[source_id]
            for source_id in source_ids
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