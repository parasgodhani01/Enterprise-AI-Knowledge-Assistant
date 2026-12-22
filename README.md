# Nexora | Enterprise AI Knowledge Assistant

Nexora is a chat app for employees who need an answer from a company policy and a way to check it. Ask a question in plain English and the assistant returns a short answer with the document title and page number. If the documents you can access don't support an answer, it should say so.

I built it around a fictional software company so I could test questions across five departments without using anyone's internal documents. The app runs locally with Docker Compose. It uses AWS Cognito for sign-in and OpenAI for embeddings and answer generation.

## A question I kept coming back to

> **What is our refund policy?**

Customers can request a refund within 14 calendar days of their initial monthly subscription purchase, subject to an eligibility review. Once approved, the processing target is five business days. Renewals and enterprise contracts have separate terms.

*Source — Customer Refund Policy (SUP-001), page 1.*

In one of my first searches, the top result was page 2. It explained how a support employee should process a refund. The actual 14-day rule was on page 1, which came second. The third result was an HR policy about reimbursing employee expenses.

That search gave me a useful way to test the system. Finding the right PDF was only half the job. I also needed to check whether the assistant found the right page and preserved details like “after approval.”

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

### Preparing the documents

The dataset contains 50 synthetic PDFs across HR, IT, Engineering, Operations and Support. Any signed-in employee can read 40 of them. The other 10 are restricted to the department that owns them.

I keep the document ID, department, access level and page number with each passage. That lets the backend filter the search results and gives the reader a page to check. Splitting each page separately makes the citations straightforward, although it can separate a rule from an exception on the following page.

I used LangChain's recursive text splitter with a target of 250 tokens and 40 tokens of overlap. The 100 pages produced 121 chunks. Each chunk has a 1,536-dimensional vector from OpenAI's `text-embedding-3-small` model.

### Answering a question

A question like “Can I get my money back?” benefits from a search by meaning. A policy ID like `SUP-001` is a good fit for keyword search. The backend runs both searches and combines their rankings using reciprocal rank fusion (RRF). This avoids comparing two different scoring scales directly.

A cross-encoder then reads the question alongside each candidate passage and ranks them again. The best three passages are candidates for the answer. The model uses the selected evidence to write a response with citations.

PostgreSQL stores conversation history so a follow-up like “What about renewals?” has context. Redis caches query embeddings and eligible answers separately. Follow-up questions bypass the response cache because the same words can mean different things in different conversations.

If you're reading the code, start with `backend/main.py` for the API and `backend/rag/rag_pipeline.py` for answer generation. The search logic lives in `backend/retrieval/hybrid_search.py` and `backend/retrieval/reranker.py`.

## Running the app locally

These steps restart an existing development setup. For a fresh checkout, you'll also need the policy data, a populated Qdrant collection, a configured Cognito user pool and app client, and an OpenAI API key.

From the project root, check your local configuration before starting the containers.

| Setting | What to check |
| --- | --- |
| `OPENAI_API_KEY`, `OPENAI_CHAT_MODEL` | The backend has access to the key and model. Keep the key out of the frontend and Git. |
| `COGNITO_REGION`, `COGNITO_USER_POOL_ID`, `COGNITO_CLIENT_ID` | The backend and frontend use the same Cognito application. |
| `POSTGRES_IMAGE`, `QDRANT_IMAGE` | Both image variables are set in the root `.env` file. |
| `DATABASE_URL`, `REDIS_URL`, `QDRANT_URL` | Inside Docker, the backend uses the Compose service names and internal ports. |
| `QDRANT_COLLECTION` | The indexed collection is `nexora_knowledge_base`. |
| `VITE_API_URL` | The browser can reach the API at `http://127.0.0.1:8000`. |

```powershell
docker compose config --quiet
docker compose up -d --build
docker compose ps
```

Open the [chat app](http://127.0.0.1:5173), sign in and try the refund question above. The [API health endpoint](http://127.0.0.1:8000/) is a quick way to check that FastAPI started.

One issue I ran into was that the health endpoint worked while the app couldn't connect to PostgreSQL. If the chat fails after sign-in, check the backend logs and test the database connection from inside the backend container.

```powershell
docker compose logs --tail 60 backend
@'
from backend.database.connection import engine

with engine.connect() as conn:
    print(conn.exec_driver_sql("SELECT 1").scalar())
'@ | docker compose exec -T backend python -
```

A successful database check prints `1`. In this setup, PostgreSQL is available at `localhost:5433` from the host and `postgres:5432` from the backend container.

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

### Running a small evaluation

With the project's Python environment active, the index loaded and MLflow running, use these commands from the repository root. They can make paid API calls.

```powershell
python -m evaluation.evaluate_rag --limit 5
python -m evaluation.cost_evaluation --limit 10
python -m evaluation.cache_benchmark --limit 5
```

The first command compares semantic search, hybrid search and hybrid search with reranking. The cache benchmark measures repeated questions separately so fast cache hits don't hide the cost of answering a new question.

## What I'd change next

In the first five-question comparison, all three search methods put the expected document first. Semantic search averaged 2.57 seconds, while hybrid search with reranking averaged 4.85 seconds. That small test gave me a reason to look more closely at when the extra work pays off.

I'd expand the evaluation set with similar policies, exceptions spread across pages and questions that need two documents. Then I'd compare page-level accuracy and latency before deciding which questions need reranking. I'd also add a way to upload a revised policy and check that old answers disappear from the cache.
