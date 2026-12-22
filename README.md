# Enterprise AI Knowledge Assistant

This is a chat app for employees who need an answer from a company policy and a way to check it. Ask a question in plain English and the assistant returns a short answer with the document title and page number. If the documents you can access don't support an answer, it should say so.

## How it works

I split the work into two parts. The first prepares the documents when the knowledge base changes. The second runs when someone asks a question.

```mermaid
flowchart TD
    subgraph Indexing["Preparing the documents"]
        PDF["PDFs and manifest"] --> Parse["Extract text by page with PyMuPDF"]
        Parse --> Chunks["Split text and keep page and access metadata"]
        Chunks --> Embeddings["OpenAI embeddings"]
        Embeddings --> Qdrant[("Qdrant")]
        Chunks --> BM25["BM25 keyword index"]
    end

    subgraph Chat["Answering a question"]
        UI["React and TypeScript chat"] <-->|Sign in| Cognito["AWS Cognito"]
        UI --> API["FastAPI verifies the token and checks access"]
        API <-->|Conversation history| DB[("PostgreSQL")]
        API --> Cache{"Can Redis serve a cached answer?"}
        Cache -->|Yes| Reply["Return answer and sources"]
        Cache -->|No or bypass| Search["Search documents the employee can access"]
        Search --> Dense["Semantic matches"]
        Search --> Keywords["Keyword matches"]
        Dense --> Merge["Combine rankings with reciprocal rank fusion"]
        Keywords --> Merge
        Merge --> Rank["Cross-encoder reranks the passages"]
        Rank --> Evidence{"Enough evidence?"}
        Evidence -->|Yes| Generate["Generate an answer and check citations"]
        Evidence -->|No| Abstain["Explain that the evidence is insufficient"]
        Generate --> Reply
        Abstain --> Reply
    end

    Qdrant --> Dense
    BM25 --> Keywords
```

### Datasets

The dataset contains 50 synthetic PDFs across HR, IT, Engineering, Operations and Support. Any signed-in employee can read 40 of them. The other 10 are restricted to the department that owns them.

I keep the document ID, department, access level and page number with each passage. That lets the backend filter the search results and gives the reader a page to check. Splitting each page separately makes the citations straightforward, although it can separate a rule from an exception on the following page.

I used LangChain's recursive text splitter with a target of 250 tokens and 40 tokens of overlap. The 100 pages produced 121 chunks. Each chunk has a 1,536-dimensional vector from OpenAI's `text-embedding-3-small` model.

### Answering a question

A question like “Can I get my money back?” benefits from a search by meaning. A policy ID like `SUP-001` is a good fit for keyword search. The backend runs both searches and combines their rankings using reciprocal rank fusion (RRF). This avoids comparing two different scoring scales directly.

A cross-encoder then reads the question alongside each candidate passage and ranks them again. The best three passages are candidates for the answer. The model uses the selected evidence to write a response with citations.

PostgreSQL stores conversation history so a follow-up like “What about renewals?” has context. Redis caches query embeddings and eligible answers separately. Follow-up questions bypass the response cache because the same words can mean different things in different conversations.

If you're reading the code, start with `backend/main.py` for the API and `backend/rag/rag_pipeline.py` for answer generation. The search logic lives in `backend/retrieval/hybrid_search.py` and `backend/retrieval/reranker.py`.


## What I measured

I used MLflow to track retrieval, answer quality, access control, latency and cost in separate runs. All results below come from local tests on the synthetic dataset.

| Measure | Result |
| --- | ---: |
| Answer F1 | 0.8855 |
| Document citation precision / recall | 0.96 / 0.96 |
| Page citation precision / recall | 0.93 / 0.96 |
| Faithfulness scored by an LLM judge | 0.99 |
| Average / p95 response time in the full pipeline run | 7.02 s / 8.16 s |
| Access and answer behavior tests passed | 19 of 20 |

The difference between document and page precision matters here. A citation can name the correct policy and still leave the reader looking at the wrong page.

All 10 access-denied cases and all five unanswerable questions passed in the latest run. One of the five procedure questions (`X016`) failed the answer check even though the permission audit passed. That's the case I'd investigate first.

In a separate 10-question run, the chat model averaged about **$0.00137 per request**. That estimate excludes embeddings and infrastructure. The judge scores also depend on the test questions and the judge model.


## What I'd change next

In the first five-question comparison, all three search methods put the expected document first. Semantic search averaged 2.57 seconds, while hybrid search with reranking averaged 4.85 seconds. That small test gave me a reason to look more closely at when the extra work pays off.

I'd expand the evaluation set with similar policies, exceptions spread across pages and questions that need two documents. Then I'd compare page-level accuracy and latency before deciding which questions need reranking. I'd also add a way to upload a revised policy and check that old answers disappear from the cache.
