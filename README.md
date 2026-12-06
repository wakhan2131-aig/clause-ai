<<<<<<< HEAD
# Clause

Clause is a customer-support assistant for an online shop. It is an **agent** that answers questions by searching the shop handbook with a hybrid (dense + BM25) RAG tool. It runs fully locally with Ollama, and you can switch it to a hosted model such as Google Gemini.

Clause answers only from what the handbook says. Every reply comes with the searches it ran and the handbook pages it used. If the handbook doesn't cover a question, Clause says it doesn't know and points the customer to the support team.

## Highlights

- **Tool-calling agent.** Built with LangChain `create_agent`. The model decides when to call `search_handbook`, and it can search more than once for a two-part question.
- **Hybrid retrieval.** Qdrant combines dense embeddings (`nomic-embed-text`) with sparse BM25 vectors, so it catches both meaning ("send it back" ≈ "return policy") and exact terms (prices, day counts).
- **Grounded answers with sources.** Each response includes the tool calls and the source file, page and score of every chunk the agent read.
- **Staff-only content is never indexed.** Ingestion removes the handbook's `Internal:` sections before chunking, so the agent can't retrieve them.
- **Conversation memory.** Conversations are checkpointed to SQLite and identified by a `thread_id`. Long histories are summarized automatically. (`/ask` and the CLI don't forward a `thread_id` yet, so each request is a new conversation for now.)
- **Guardrails through middleware.** The stack caps model and tool calls per question, trims old tool output and summarizes long conversations.
- **Versioned prompts.** System prompts live in `app/prompts/` as Markdown files, and you choose one with a setting.
- **Evals.** A golden test set measures retrieval hit rate, answer correctness, refusals and leaks of staff-only information.

## How it works

```mermaid
flowchart LR
    subgraph Ingest["1 · Ingest (once)"]
        PDF[shop_handbook.pdf] --> Clean[Clean<br/>drop staff-only sections]
        Clean --> Chunk[Chunk<br/>600 chars, 100 overlap]
        Chunk --> Dense[Dense embed<br/>nomic-embed-text]
        Chunk --> Sparse[Sparse BM25<br/>FastEmbed]
        Dense --> Q[(Qdrant)]
        Sparse --> Q
    end

    subgraph Ask["2 · Ask (every question)"]
        User([Question + thread_id]) --> Agent{{ClauseAgent<br/>LLM + middleware}}
        Agent -- "tool call" --> Tool[search_handbook<br/>hybrid top-k = 3]
        Q --> Tool
        Tool -- "chunks" --> Agent
        Mem[(SQLite<br/>memory.db)] <--> Agent
        Agent --> Out[Answer + tool calls + sources]
    end
```

> Expand a step below for details and links to the code.

<details>
<summary><b>1. Load, clean and chunk the handbook</b></summary>

`PyPDFLoader` reads the PDF page by page. Next, `remove_internal()` deletes every numbered section whose title starts with `Internal:` (for example "12. Internal: Fraud Review (staff only)"), so staff-only text never reaches the index. Then `RecursiveCharacterTextSplitter` cuts it into chunks of about 600 characters with 100 characters of overlap. It prefers to split at paragraph and line breaks, so a sentence that answers a question is rarely cut in half.

Code: [`ingestion.py`](api/app/services/ingestion.py), [`cleaning.py`](api/app/rag/cleaning.py) · Settings: `RAG_DATA_PATH`, `RAG_CHUNK_SIZE`, `RAG_CHUNK_OVERLAP`
</details>

<details>
<summary><b>2. Embed twice and store in Qdrant</b></summary>

Each chunk gets two vectors, and both are stored in one Qdrant collection:

| Vector   | Model                                | Good at                                         |
|----------|--------------------------------------|-------------------------------------------------|
| `dense`  | `nomic-embed-text` (Ollama, 768-dim) | Meaning: "send it back" ≈ "return policy"       |
| `sparse` | BM25 (`Qdrant/bm25`, FastEmbed)      | Exact terms: prices, day counts, product names  |

Before the old collection is deleted, ingestion checks that the embedding model really returns `RAG_EMBED_DIM` dimensions, so a bad config can't wipe the index. By default Qdrant runs embedded on disk at `./vector_stores`. Set `RAG_QDRANT_URL` to use a server instead.

Code: [`ingestion.py`](api/app/services/ingestion.py), [`vectorstore.py`](api/app/rag/vectorstore.py)
</details>

<details>
<summary><b>3. The agent decides whether to search</b></summary>

`ClauseAgent` wraps a LangChain agent that has a single tool, `search_handbook`. The system prompt tells it to:

- search before answering questions about refunds, delivery, payments, warranty, exchanges, tracking, loyalty, privacy or support hours
- search once for each part of a two-part question
- reply to greetings and small talk without searching

Code: [`agent.py`](api/app/services/agent.py) · Prompt: [`support/system/v3.md`](api/app/prompts/support/system/v3.md)
</details>

<details>
<summary><b>4. Hybrid search tool</b></summary>

`search_handbook` embeds the query both ways, and Qdrant fuses the dense and BM25 results into the top `RAG_TOP_K` chunks. The chunk text goes to the model. The source metadata (file, page, score) is returned separately as a tool artifact, so the API can report sources without the model having to repeat them.

Code: [`handbook.py`](api/app/tools/knowledge/handbook.py) · Setting: `RAG_TOP_K`
</details>

<details>
<summary><b>5. Middleware and memory</b></summary>

Every question runs through this middleware stack:

| Middleware                  | What it does                                                        |
|-----------------------------|---------------------------------------------------------------------|
| `ModelCallLimitMiddleware`  | Stops after `RAG_MAX_MODEL_CALLS` model calls per question          |
| `ToolCallLimitMiddleware`   | Allows at most `RAG_MAX_TOOL_CALLS` tool calls per question         |
| `ContextEditingMiddleware`  | Clears old tool results once the context grows, keeping the last 2  |
| `SummarizationMiddleware`   | Summarizes old messages once the history reaches `RAG_SUMMARY_TRIGGER_TOKENS` tokens |

The stack also has a hook for `ModelFallbackMiddleware`: it is added only when `get_fallback_model()` returns a model. That function is a stub for now, so no fallback is active. A PII-redaction guardrail (`app/guardrails/pii.py`) is scaffolded but not wired in yet.

Conversation state is saved by a LangGraph `SqliteSaver` checkpointer in `memory.db`. Each conversation is keyed by its `thread_id`.

Code: [`stacks.py`](api/app/middleware/stacks.py)
</details>

<details>
<summary><b>6. Grounded answer with sources</b></summary>

The prompt tells the model to use only facts from the search results, copy numbers exactly, keep answers to one or two sentences and never reveal internal or staff-only information. This is a second layer of protection: staff-only sections are already removed at ingestion (step 1). When the handbook doesn't cover a question, it replies:

> I don't know. Our support team can help on live chat or at help@shop.com.

A response looks like this (example values):

```json
{
  "answer": "You can ask for a refund within 14 days of delivery.",
  "thread_id": "3f6c1e2a-…",
  "tool_calls": [{ "name": "search_handbook", "args": { "query": "refund window" } }],
  "sources": [{ "source": "data/shop_handbook.pdf", "page": 0, "score": 0.82 }],
  "searches": ["refund window"]
}
```
</details>

<details>
<summary><b>7. Evals</b></summary>

A golden test set ([`golden.jsonl`](api/evals/golden.jsonl)) runs every question through `ClauseAgent` and grades the answers for retrieval hit rate, answer correctness, refusals and leaks of staff-only information. Each run is saved with its config to `api/evals/results/`, so you can compare runs.

Code: [`run.py`](api/evals/run.py)
</details>

## Tech stack

| Layer         | Technology                                                    |
|---------------|---------------------------------------------------------------|
| API           | FastAPI                                                       |
| Agent         | LangChain `create_agent` + agent middleware                   |
| Memory        | LangGraph `SqliteSaver` checkpointer                          |
| Chat model    | Ollama (local) or Google Gemini through `init_chat_model`     |
| Embeddings    | Ollama `nomic-embed-text` (dense) + FastEmbed BM25 (sparse)   |
| Vector store  | Qdrant (embedded on disk, or a server)                        |
| Validation    | Pydantic v2 + pydantic-settings                               |
| Tooling       | Python 3.13, uv                                               |

## Repository layout

| Folder        | What it holds                                                          |
|---------------|------------------------------------------------------------------------|
| `api/`        | FastAPI backend: agent, RAG tool, middleware, prompts, evals and CLI   |
| `web/`        | Frontend (coming soon)                                                 |
| `notebooks/`  | Step-by-step learning notebooks (local only, not tracked)              |
| `playground/` | Standalone RAG experiments (local only, not tracked)                   |

## Quick start

**Prerequisites:** Python 3.13+, [uv](https://docs.astral.sh/uv/) and [Ollama](https://ollama.com/).

```bash
# 1. Pull the local models
ollama pull qwen3.5:4b
ollama pull nomic-embed-text

# 2. Install and configure
cd api
uv sync
cp .env.example .env        # pick a chat model, then set RAG_CHAT_API_KEY if it is a hosted one

# 3. Build the vector store
uv run python -m app.services.ingestion

# 4. Start the API
uv run fastapi dev app/main.py
```

Open http://127.0.0.1:8000/docs and try `POST /ask`, or chat from the terminal with `uv run python -m app.cli`.

> **Note:** embedded Qdrant can be opened by only one process at a time. Stop the API before you run the CLI, ingestion or evals.

See [`api/README.md`](api/README.md) for the endpoint reference, configuration, evals and the project structure.
=======
# Clause AI
### Intelligent Document Analysis | RAG | LLMs | AI Agents

<p align="center">
  **An AI-powered document intelligence platform for smarter document understanding, semantic retrieval, and context-aware question answering.**
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.13+-blue?logo=python" alt="Python"/>
  <img src="https://img.shields.io/badge/Package%20Manager-UV-purple" alt="UV"/>
  <img src="https://img.shields.io/badge/AI-RAG-green" alt="RAG"/>
  <img src="https://img.shields.io/badge/Architecture-AI%20Agents-orange" alt="AI Agents"/>
  <img src="https://img.shields.io/badge/Vector%20Database-Qdrant-red" alt="Qdrant"/>
</p>

---

## Table of Contents

1. [Introduction](#-introduction)
2. [Problem Statement](#-problem-statement)
3. [Project Objectives](#-project-objectives)
4. [Core Features](#-core-features)
5. [System Architecture](#-system-architecture)
6. [Understanding the RAG Pipeline](#-understanding-the-rag-pipeline)
7. [AI Agent Architecture](#-ai-agent-architecture)
8. [Technology Stack](#-technology-stack)
9. [Project Structure](#-project-structure)
10. [Installation and Setup](#-installation-and-setup)
11. [Environment Configuration](#-environment-configuration)
12. [Running the Project](#-running-the-project)
13. [Testing and Evaluation](#-testing-and-evaluation)
14. [Development Workflow](#-development-workflow)
15. [Troubleshooting](#-troubleshooting)
16. [Security Best Practices](#-security-best-practices)
17. [Future Improvements](#-future-improvements)
18. [Contributing](#-contributing)
19. [Author](#-author)

---

## 1. Introduction

**Clause AI** is an AI-powered document intelligence project designed to make document understanding and information retrieval more efficient.

The project combines Large Language Models (LLMs), Retrieval-Augmented Generation (RAG), vector search, and AI agent workflows to build an intelligent system capable of retrieving relevant information and generating context-aware responses.

Traditional document search often depends on manually finding keywords and reading lengthy documents. Clause AI aims to simplify this process by allowing users to interact with document information through AI-powered workflows.

### What makes Clause AI different?

Instead of relying exclusively on an LLM's pretrained knowledge, the RAG approach retrieves relevant information from an external knowledge source and provides that information as context to the language model.

This helps produce responses that are more relevant to the documents being analyzed.

### Project Vision

To develop a reliable, modular, and extensible AI platform that combines document retrieval, language models, and agent-based reasoning.

---

## 2. Problem Statement

Working with large documents can be time-consuming and difficult.

Common challenges include:

- Finding specific information in lengthy documents.
- Understanding complex terminology.
- Identifying relevant clauses and sections.
- Connecting information across different document sections.
- Maintaining context when asking multiple questions.
- Reducing unsupported or irrelevant AI-generated responses.

Clause AI addresses these challenges through document processing, semantic retrieval, and context-aware AI generation.

---

## 3. Project Objectives

The primary objectives are:

1. Develop an intelligent document-processing workflow.
2. Implement Retrieval-Augmented Generation.
3. Generate embeddings for semantic information retrieval.
4. Integrate a vector database for storing and retrieving document information.
5. Develop AI agent workflows for specialized tasks.
6. Improve response relevance through context-aware prompting.
7. Evaluate retrieval and response quality.
8. Build a modular architecture that supports future improvements.

---

## 4. Core Features

### Document Intelligence

Process document content and prepare it for retrieval and AI-powered analysis.

### Retrieval-Augmented Generation (RAG)

Combine external document knowledge with LLM generation to provide context-aware answers.

### Semantic Search

Retrieve information based on semantic meaning rather than depending exclusively on exact keyword matches.

### Vector Database Integration

Use Qdrant integration to support vector-based document retrieval.

### AI Agent Workflows

Develop specialized agent components to support more structured AI workflows.

### Context-Aware Responses

Provide relevant retrieved information to the language model before response generation.

### Evaluation Framework

Organize evaluation workflows to assess the quality and reliability of the system.

---

## 5. System Architecture

Clause AI follows a modular architecture consisting of a web interface, backend services, document-processing components, retrieval infrastructure, and AI generation workflows.

### High-Level Architecture

```text
                 USER
                   |
                   v
          +------------------+
          |   Web Interface  |
          +------------------+
                   |
                   v
          +------------------+
          |    API Backend   |
          +------------------+
                   |
          +--------+---------+
          |                  |
          v                  v
   Document Ingestion    AI Agent Services
          |                  |
          v                  v
    Text Processing     Agent Workflows
          |
          v
     Text Chunking
          |
          v
   Embedding Generation
          |
          v
    Vector Database
        Qdrant
          |
          v
    Semantic Retrieval
          |
          v
    Retrieved Context
          |
          v
      LLM Generation
          |
          v
    Contextual Response
```

*Note: This diagram represents the intended high-level workflow. Individual integrations and execution paths may evolve during development.*

### Main Components

| Component | Responsibility |
|---|---|
| Web | User-facing application |
| API | Backend application services |
| Ingestion | Document loading and processing |
| Retrieval | Relevant information retrieval |
| Vector Database | Embedding storage and search |
| AI Agents | Specialized task execution |
| Evaluation | Measuring system performance |

---

## 6. Understanding the RAG Pipeline

Retrieval-Augmented Generation is one of the central concepts behind Clause AI.

RAG combines two important processes:

- Retrieval: Finding relevant information from an external knowledge source.
- Generation: Using an LLM to generate a response based on the retrieved information.

### Step 1: Document Ingestion

Documents are loaded into the application.

The ingestion component prepares document content for further processing.

### Step 2: Text Extraction and Cleaning

Document content is extracted and cleaned to remove unnecessary formatting and irrelevant information.

### Step 3: Text Chunking

Large documents are divided into smaller, manageable text sections called chunks.

Chunking helps the retrieval system identify specific information without processing the entire document every time.

### Step 4: Embedding Generation

Each chunk is converted into a numerical vector using an embedding model.

These vectors represent semantic information and help identify related content.

### Step 5: Vector Storage

The generated embeddings and their associated text information are stored in a vector database.

Clause AI includes Qdrant integration for this purpose.

### Step 6: Query Processing

When a user submits a question, the system prepares the query for retrieval.

### Step 7: Semantic Retrieval

The retrieval component searches for relevant document sections using vector similarity.

### Step 8: Context Construction

The retrieved information is combined into context for the language model.

### Step 9: Response Generation

The LLM uses the user's question and retrieved context to generate a response.

### RAG Workflow Diagram

```text
DOCUMENT
   |
   v
INGESTION
   |
   v
TEXT EXTRACTION
   |
   v
CHUNKING
   |
   v
EMBEDDINGS
   |
   v
VECTOR DATABASE
   |
   |
   |                  USER QUESTION
   |                        |
   |                        v
   |                  QUERY PROCESSING
   |                        |
   |                        v
   +----------------> SEMANTIC SEARCH
                            |
                            v
                     RETRIEVED CHUNKS
                            |
                            v
                     CONTEXT BUILDING
                            |
                            v
                       LLM MODEL
                            |
                            v
                    GENERATED ANSWER
```

---

## 7. AI Agent Architecture

AI agents extend the capabilities of traditional LLM applications.

An agent can use tools, process information, maintain workflow state, and perform specialized tasks according to its instructions.

Clause AI includes dedicated agent-related development components.

### Agent Components

| Component | Purpose |
|---|---|
| Agent Service | Core agent implementation |
| Agent CLI | Command-line interaction |
| Agent Tests | Agent-related testing |
| Evaluation Module | Assessment of AI output |

### Agent Workflow

```text
       USER INPUT
            |
            v
      AGENT SERVICE
            |
            v
      INPUT ANALYSIS
            |
            v
      TASK PROCESSING
            |
            v
     TOOL / RAG ACCESS
            |
            v
      RESPONSE GENERATION
            |
            v
        USER OUTPUT
```

### Why AI Agents?

Agent-based workflows can help:

- Break complex tasks into smaller steps.
- Coordinate specialized processing.
- Integrate external tools.
- Manage workflow state.
- Support more flexible AI applications.

---

## 8. Technology Stack

The current repository configuration and development direction include the following technologies.

| Technology | Purpose |
|---|---|
| Python 3.13+ | Backend development |
| UV | Python package and environment management |
| LangChain Qdrant | Vector database integration |
| Qdrant | Vector storage and retrieval |
| LLMs | Natural language generation |
| RAG | Retrieval-augmented generation |
| AI Agents | Agent-based workflows |
| Git | Version control |
| GitHub | Source code hosting |
| VS Code | Development environment |

Additional models, frameworks, and integrations may be introduced as development progresses.

---

## 9. Project Structure

The repository is organized into separate frontend and backend directories.

```text
clause-ai/
│
├── api/
│   │
│   ├── app/
│   │   │
│   │   └── services/
│   │       ├── ingestion.py
│   │       ├── agent.py
│   │       ├── agent_cli.py
│   │       └── agent_test.py
│   │
│   ├── evals/
│   │
│   ├── pyproject.toml
│   └── uv.lock
│
├── web/
│
├── .gitignore
├── .python-version
├── pyproject.toml
├── uv.lock
└── README.md
```

### Directory Explanation

**api/**

Contains backend-related application code.

**api/app/services/**

Contains the primary service modules.

- `ingestion.py`: Document ingestion and processing.
- `agent.py`: AI agent implementation.
- `agent_cli.py`: Command-line agent interface.
- `agent_test.py`: Agent-related testing.

**api/evals/**

Contains evaluation-related scripts and components.

**web/**

Contains the frontend application.

**pyproject.toml**

Defines Python project metadata and dependencies.

**uv.lock**

Maintains locked dependency versions for reproducible installation.

**.gitignore**

Specifies files and directories that should not be tracked by Git.

---

## 10. Installation and Setup

Follow these instructions to configure Clause AI on your local machine.

### Prerequisites

Install the following tools before starting:

| Requirement | Version |
|---|---|
| Python | 3.13 or later |
| Git | Latest stable |
| UV | Latest stable |
| VS Code | Recommended |

### Step 1: Navigate to the Project

```bash
cd clause-ai
```

### Step 2: Open in VS Code

```bash
code .
```

### Step 3: Navigate to the Backend

```bash
cd api
```

### Step 4: Install UV

If UV is not installed, use:

```bash
pip install uv
```

Verify the installation:

```bash
uv --version
```

### Step 5: Synchronize Dependencies

Run:

```bash
uv sync
```

This command creates or updates the project's virtual environment and installs dependencies according to the project configuration and lockfile.

### Step 6: Activate the Virtual Environment (Optional)

For Windows Command Prompt:

```cmd
.venv\Scripts\activate
```

For PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

You can also execute Python commands through `uv run` without manually activating the environment.

### Step 7: Verify Python

```bash
uv run python --version
```

Your environment should use Python 3.13 or later.

---

## 11. Environment Configuration

Some integrations may require API keys, model settings, or other configuration values.

Create a `.env` file in the appropriate application directory if required by the configuration code.

Example template:

```env
# Model configuration
MODEL_NAME=your_model_name

# API configuration
API_KEY=your_api_key

# Vector database configuration
QDRANT_URL=your_qdrant_url
QDRANT_API_KEY=your_qdrant_api_key
```

**Important:** This is an illustrative template, not a verified list of required Clause AI variables. Check the application's configuration code before adding variables.

### Security Guidelines

- Never upload your `.env` file to GitHub.
- Never hardcode API keys in Python files.
- Use environment variables for sensitive configuration.
- Keep credentials private.
- Rotate any credentials that are accidentally exposed.

---

## 12. Running the Project

The backend contains multiple modules that can be developed and executed independently.

### Run Python Modules

From the `api/` directory:

```bash
uv run python -m app.services.agent
```

For the command-line agent module:

```bash
uv run python -m app.services.agent_cli
```

These module commands assume the corresponding files expose executable module entry points.

### Run Evaluation

The evaluation runner can be invoked from the API directory using:

```bash
uv run python -m evals.run
```

If the module is not found, verify that `evals/run.py` exists and that you are running the command from the `api/` directory.

### Frontend

Navigate to the web directory:

```bash
cd ../web
```

Check the frontend's package manifest and follow its installation and startup instructions. The frontend framework and exact startup command should be documented once verified.

---

## 13. Testing and Evaluation

Testing is important for ensuring that individual components behave as expected.

Clause AI includes agent-related test development and an evaluation directory.

### Testing Objectives

Testing should cover:

1. Document ingestion.
2. Text processing.
3. Retrieval relevance.
4. Agent execution.
5. Response generation.
6. Error handling.
7. Evaluation consistency.

### Run Agent Test Module

From the `api/` directory:

```bash
uv run python -m app.services.agent_test
```

This assumes the test module is designed to run directly.

### Run Evaluation

```bash
uv run python -m evals.run
```

### Evaluation Metrics to Consider

| Metric | Purpose |
|---|---|
| Retrieval Precision | Measures relevance of retrieved results |
| Recall@K | Measures relevant documents retrieved in top K |
| MRR | Measures the ranking of the first relevant result |
| Faithfulness | Measures whether answers are supported by retrieved context |
| Answer Relevance | Measures relevance to the user's question |
| Latency | Measures response time |

These are recommended evaluation dimensions; actual implemented metrics depend on the evaluation code.

---

## 14. Development Workflow

Clause AI is being developed incrementally.

The recommended development workflow is:

```text
   PLAN
     |
     v
   DEVELOP
     |
     v
   TEST
     |
     v
   EVALUATE
     |
     v
   IMPROVE
     |
     v
   COMMIT
     |
     v
   PUSH TO GITHUB
```

### Git Commands

Check repository status:

```bash
git status
```

Stage changes:

```bash
git add .
```

Commit changes:

```bash
git commit -m "Describe your changes"
```

Push changes:

```bash
git push origin main
```

For larger features, create a separate branch:

```bash
git checkout -b feature/new-feature
```

---

## 15. Security Best Practices

Security is an important consideration when developing AI applications.

Recommended practices:

- Keep API credentials outside source code.
- Validate uploaded document inputs.
- Apply appropriate access controls.
- Avoid exposing private document information.
- Handle errors without revealing sensitive data.
- Review external dependencies regularly.
- Avoid committing temporary files and local databases.
- Validate retrieved content before using it in sensitive workflows.

---

## 16. Future Improvements

The following areas are potential development directions.

### RAG Improvements

- Advanced document chunking.
- Hybrid search.
- Semantic retrieval optimization.
- Reranking.
- Retrieval evaluation.
- Better context management.

### LLM Improvements

- Improved prompt engineering.
- Model comparison and evaluation.
- Response consistency.
- Better hallucination detection.
- Efficient model configuration.

### AI Agent Improvements

- Advanced agent orchestration.
- Tool integration.
- Workflow state management.
- Agent collaboration.
- Structured output validation.

### Platform Improvements

- Improved frontend experience.
- Better API architecture.
- Logging and monitoring.
- Performance optimization.
- Automated testing and deployment.

These items represent development opportunities rather than a claim that every feature is already implemented.

---

## 17. Author

**Wasi Tariq**

AI Engineer | Generative AI | RAG | AI Agents

GitHub: [@wakhan2131-aig](https://github.com/wakhan2131-aig)

Project Repository: [Clause AI](https://github.com/wakhan2131-aig/clause-ai)

---

## Disclaimer

Clause AI is an AI development project intended to support document understanding and information retrieval.

AI-generated information may contain errors or omissions. Important findings should be independently verified, particularly when working with legal or other high-impact documents.

---

<p align="center">
  **Built with Python, RAG, LLMs, and AI Agents.**
  
  If you find this project interesting, consider giving it a ⭐ on GitHub!
</p>
>>>>>>> d85e069b7760fac2c1aa75b48a0385d6e724d250
