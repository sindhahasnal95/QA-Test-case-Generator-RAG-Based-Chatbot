<<<<<<< HEAD
# Introlligent QA Chat Assistant

An AI-powered **Retrieval-Augmented Generation (RAG)** Assistant engineered for Software Testing and Quality Assurance teams. 
Built with **LangChain**, **FAISS**, **Streamlit**, and **OpenAI / Google Gemini**, it transforms Acceptance Criteria (AC), requirements, and project documentation 
into structured **Test Scenarios** and **Test Cases** with one-click **Excel (`.xlsx`) export** and a **Semantic Cache** layer for sub-second responses and token cost optimization.

---

## Key Features

1. **Dynamic Test Scenario & Test Case Generation:**
   * Converts any Acceptance Criteria (AC) or user story into standardized QA Test Scenarios (`<MODULE>_<FEATURE>_<ID>_Verify...`), numbered `Test Steps`, and `Expected Results` under configurable character length rules.
2. **One-Click Excel (`.xlsx`) Export:**
   * Automatically parses generated Test Scenarios, Test Steps, and Expected Results into a downloadable `.xlsx` spreadsheet ready for import into **Jira, Xray, TestRail, or ServiceNow**.
3. **Multi-Format Document Ingestion:**
   * Supports uploading `.pdf`, `.docx`, `.txt`, `.xlsx`, and `.csv` documents with row, sheet, and page metadata tracking.
   * Works seamlessly **with or without uploaded files** (auto-initializes the local FAISS vector store on first startup).
4. **Two-Tier Vector Architecture (Knowledge Base + Semantic Cache):**
   * **Knowledge Base FAISS Store (`vectorstores/openai_faiss_index`):** Stores chunked document embeddings for contextual retrieval.
   * **Semantic Cache Store (`vectorstores/semantic_cache`):** Caches validated Question-Answer embeddings to serve repeated queries in ~0.15s with **0 LLM tokens consumed**.
5. **Zero-Token Response Quality Guardrail:**
   * Validates generated outputs before caching so incomplete or fallback replies never pollute the Semantic Cache.
6. **Hybrid Conversational Memory:**
   * Combines **Conversation Summary Memory** (long-term context) with a **Rolling Short-Term Context Window** across isolated multi-chat sessions.
7. **Live Observability & ROI Dashboards:**
   * **Knowledge Base Tracker:** Displays Total Vectors, Stored Documents, Duplicates, Database Size, Source Document count, and a one-click Reset control.
   * **Semantic Cache Tracker:** Displays Cache Memory Size, Total Cached Q&As, **Cache Hit Rate (%)**, **Estimated Tokens Saved**, Duplicates, and a one-click Clear Cache control.

---

## Project Architecture

```text
RAG_CHATBOT/
├── app/
│   └── streamlit_app.py        # Main Streamlit UI, Session Manager, Chat & ROI Dashboards
├── config/
│   ├── config.json             # LLM, Embedding, Vector Store, Retriever & Chunking config
│   └── .env                    # API Keys (OPENAI_API_KEY, GOOGLE_API_KEY) [Git-ignored]
├── data/
│   ├── sample_docs/            # Sample reference documents
│   └── uploaded_docs/          # User-uploaded PDF, DOCX, TXT, XLSX, CSV files
├── modules/
│   ├── loader.py               # Multi-format document loader (PDF, DOCX, TXT, XLSX, CSV, URL)
│   ├── splitter.py             # RecursiveCharacterTextSplitter with chunk metadata
│   ├── embedder.py             # FAISS & Pinecone vector store builder and updater
│   ├── retriever.py            # Base similarity & MultiQuery retriever setup
│   ├── rag_chain.py            # Hybrid RAG + Summary + Recent Memory LangChain LCEL pipeline
│   ├── memory.py               # Session-isolated Summary Memory + Short-term rolling memory
│   ├── semantic_cache.py       # FAISS-backed Semantic Cache with analytics & duplicate tracking
│   ├── llm_chat.py             # Direct LLM helper integrated with Semantic Cache
│   ├── vector_db_stats.py      # Real-time Knowledge Base FAISS index health & size metrics
│   ├── Excel_Output.py         # Regex parser & openpyxl Excel (.xlsx) test suite exporter
│   └── utils.py                # Environment loader & OpenAI / Gemini embedding initializer
├── vectorstores/
│   ├── openai_faiss_index/     # Persisted Knowledge Base FAISS index
│   └── semantic_cache/         # Persisted Semantic Cache FAISS index
└── requirements.txt            # Project dependencies
```

---

## Setup & Installation

### 1. Activate the Virtual Environment
From the `RAG_CHATBOT` project root directory:
```bash
source rag312/bin/activate
```
*(Or create a new Python 3.12 virtual environment and install dependencies:)*
```bash
python3 -m venv rag312
source rag312/bin/activate
python3 -m pip install -r requirements.txt
python3 -m pip install openpyxl "pyarrow==17.0.0"
```

### 2. Configure API Keys
Create `config/.env` and add your API keys:
```env
OPENAI_API_KEY=your_openai_api_key_here
GOOGLE_API_KEY=your_google_gemini_api_key_here
```

### 3. Run the Streamlit Application
```bash
python3 -m streamlit run app/streamlit_app.py
```

---

## Usage Guide

1. **Generate Test Scenarios & Test Cases from Acceptance Criteria:**
   * Paste Acceptance Criteria directly into the chat box, **or** upload a requirement file (`.txt`, `.pdf`, `.docx`, `.xlsx`, `.csv`) in the left sidebar and ask:
     > *"Kindly generate the Test scenarios and test cases"*
2. **Download as Excel (`.xlsx`):**
   * Click the **`📥 Download Test Cases (.xlsx)`** button below the generated response to export a structured spreadsheet with `Test Scenario`, `Test Steps`, and `Expected Result` columns.
3. **Monitor Vector DB & Semantic Cache ROI:**
   * Use the right-side **📊 Knowledge Base Tracker** and **⚡ Semantic Knowledge Base Tracker** panels to view vector counts, cache hit rates, token savings, and reset either database at any time.
=======
# QA-Test-case-Generator-RAG-Based-Chatbot
It will generate Test Scenarios, Test cases and summarize the Acceptance criteria
>>>>>>> c30eeff6ed0381b695a28e1e8b90e995a7186f5c
