import sys, os
import streamlit as st
import json, uuid

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)


from modules.loader import load_document
from modules.splitter import split_documents
from modules.embedder import build_or_update_vectorstore
from modules.retriever import get_retriever
from modules.rag_chain import build_rag_chain
from modules.memory import add_memory_to_chain
from modules.llm_chat import ask_llm
from modules.vector_db_stats import get_vector_db_stats
from modules.llm_chat import ask_llm, cache
from langchain_core.documents import Document
import shutil
import time
from modules.Excel_Output import extract_test_cases_to_excel


def evaluate_response(response_text: str) -> dict:
    """Zero-token validator to check response quality and prevent caching fallback replies."""
    lower_text = response_text.lower()

    # Phrases that indicate the LLM did not have enough info (should NOT be cached)
    fallback_phrases = [
        "please provide the acceptance criteria",
        "no relevant context found",
        "not found in the retrieved context",
        "i don't have access to",
        "error:",
    ]
    is_valid_answer = bool(response_text.strip()) and not any(
        phrase in lower_text for phrase in fallback_phrases
    )

    # Check if QA Test Case format sections are present
    has_qa_format = (
            ("suite title" in lower_text or "scenario" in lower_text)
            and ("test steps" in lower_text or "instructions" in lower_text)
    )

    return {
        "should_cache": is_valid_answer,
        "has_qa_format": has_qa_format,
        "char_count": len(response_text),
    }
# define page config

st.set_page_config(page_title = "Introlligent QA Chat Assistant ",page_icon="images/img_1.png", layout = "wide", )
st.image("images/img.png", width=150)
st.caption("AI-powered assistant for software testing and quality assurance")

# load config
CONFIG_PATH = os.path.join(project_root, "config", "config.json")
with open(CONFIG_PATH, "r") as f:
    CONFIG = json.load(f)


# session & multichat management
if "chat_sessions" not in st.session_state:
    st.session_state.chat_sessions = {}

if "active_session" not in st.session_state:
    st.session_state.active_session = None


# sidebar: chat sessions
st.sidebar.header("Chat Settings")


# new chat button
if st.sidebar.button("➕ New Chat"):
    new_id = str(uuid.uuid4())
    st.session_state.chat_sessions[new_id] = {
        "name": f"Chat {len(st.session_state.chat_sessions) + 1}",
        "llm_provider": "openai",
        "memory_enabled": True,
        "chat_history": []
    }
    st.session_state.active_session = new_id

# if no session exists, initialize first chat
if not st.session_state.chat_sessions:
    new_id = str(uuid.uuid4())
    st.session_state.chat_sessions[new_id] = {
        "name": f"Chat 1",
        "llm_provider": "openai",
        "memory_enabled": True,
        "chat_history": []
    }
    st.session_state.active_session = new_id


# select active chat session
session_names = {
    sid: info["name"] for sid, info in st.session_state.chat_sessions.items()
}

selected_name = st.sidebar.selectbox(
    "Active Chat Session",
    options=list(session_names.values()),
    index=list(session_names.values()).index(
        st.session_state.chat_sessions[st.session_state.active_session]["name"]
    ),
)


for sid, info in st.session_state.chat_sessions.items():
    if info["name"] == selected_name:
        st.session_state.active_session = sid
        break

current_session = st.session_state.chat_sessions[st.session_state.active_session]

# show session ID for reference: optional
st.sidebar.text(f"Session ID: {st.session_state.active_session}")

# session-specific LLM provider
current_session["llm_provider"] = st.sidebar.selectbox(
    "LLM Provider",
    ["openai", "gemini"],
    index = 0 if current_session["llm_provider"] == "openai" else 1,
    key = f"provider_{st.session_state.active_session}",
)

# session-specific memory toggle
current_session["memory_enabled"] = st.sidebar.toggle(
    "Enable Memory",
    value = current_session["memory_enabled"],
    key = f"memory_{st.session_state.active_session}"
)


# upload documents section
st.sidebar.subheader(" Upload Document")
uploaded_file = st.sidebar.file_uploader(
    "Upload PDF/DOCX/TXT/EXCEL/CSV", type=["pdf", "docx", "docs", "txt", "xlsx", "csv"]
)

# Path to the active FAISS index file
index_file = os.path.join(project_root, "vectorstores", "openai_faiss_index", "index.faiss")

# handle the uploaded document
if "processed_files" not in st.session_state:
    st.session_state.processed_files = set()

if uploaded_file:
    upload_path = os.path.join(
        project_root, "data", "uploaded_docs", uploaded_file.name
    )
    os.makedirs(os.path.dirname(upload_path), exist_ok=True)
    with open(upload_path, "wb") as f:
        f.write(uploaded_file.getbuffer())

    docs = load_document(upload_path)
    # Always keep the attached document text available in session_state
    st.session_state.current_doc_text = "\n\n".join(d.page_content for d in docs)
    st.session_state.current_doc_name = uploaded_file.name

    if uploaded_file.name not in st.session_state.processed_files or not os.path.exists(index_file):
        with st.spinner("Processing uploaded document..."):
            chunk_cfg = CONFIG.get("chunking", {})
            chunks = split_documents(
                docs,
                chunk_size=chunk_cfg.get("chunk_size", 500),
                chunk_overlap=chunk_cfg.get("chunk_overlap", 100),
            )
            vectorstore = build_or_update_vectorstore(chunks, CONFIG)
            st.session_state.processed_files.add(uploaded_file.name)

            st.success(f"{uploaded_file.name}: processed and added to vectorstore!!!")
else:
    st.session_state.current_doc_text = None
    st.session_state.current_doc_name = None

# Auto-initialize FAISS index if no file has been uploaded yet
if not os.path.exists(index_file):
    init_doc = Document(
        page_content="QA Knowledge Base initialized.",
        metadata={"source": "system_init"}
    )
    build_or_update_vectorstore([init_doc], CONFIG)

# build RAG chain for Active-Session
try:
    vectorstore = build_or_update_vectorstore([], CONFIG)
    retriever = get_retriever(vectorstore, CONFIG)

    CONFIG["llm_provider"] = current_session["llm_provider"]

    rag_chain = build_rag_chain(retriever, CONFIG)

    rag_chain_with_memory = add_memory_to_chain(
        rag_chain,
        session_id = st.session_state.active_session,
        enabled = current_session["memory_enabled"],
    )
except Exception as e:
    st.error(f"Error initializing backend: {e}")
    st.stop()


# -------------------------------------------------------------
# Chat UI Section
# -------------------------------------------------------------

#st.title("💬 QA Assistant ")

# --- Display chat messages for current session ---
prompt = st.chat_input("Ask your question or paste Acceptance Criteria...")

# Initialize ROI tracking metrics in session_state
if "cache_hits" not in st.session_state:
    st.session_state.cache_hits = 0
if "cache_misses" not in st.session_state:
    st.session_state.cache_misses = 0
if "tokens_saved" not in st.session_state:
    st.session_state.tokens_saved = 0

chat_col, dashboard_col = st.columns([3, 1])

# LEFT SIDE: Chatbot UI
with chat_col:
    st.title("💬 QA Assistant")

    # Display chat messages for current session
    for idx, msg in enumerate(current_session["chat_history"]):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("meta_badge"):
                st.caption(msg["meta_badge"])
            if msg["role"] == "assistant" and evaluate_response(msg["content"])["has_qa_format"]:
                excel_bytes = extract_test_cases_to_excel(msg["content"])
                st.download_button(
                    label="📥 Download Test Cases (.xlsx)",
                    data=excel_bytes,
                    file_name=f"QA_Test_Cases_{idx + 1}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key=f"download_hist_{st.session_state.active_session}_{idx}",
                )

    # Handle new user prompt
    if prompt:
        current_session["chat_history"].append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            response_placeholder = st.empty()
            full_response = ""
            meta_badge = ""
            start_time = time.perf_counter()

            try:
                # Build the effective question (includes attached document text if uploaded)
                if st.session_state.get("current_doc_text"):
                    effective_question = (
                        f"{prompt}\n\n"
                        f"--- ATTACHED DOCUMENT ({st.session_state.get('current_doc_name')}) ---\n"
                        f"{st.session_state['current_doc_text']}"
                    )
                else:
                    effective_question = prompt

                # 1. Check Semantic Cache first using effective_question
                cached_answer = cache.find_answer(effective_question)
                if cached_answer:
                    full_response = cached_answer
                    elapsed = time.perf_counter() - start_time
                    est_tokens = max(1, (len(effective_question) + len(full_response)) // 4)
                    st.session_state.cache_hits += 1
                    st.session_state.tokens_saved += est_tokens
                    meta_badge = f"⚡ Semantic Cache Hit | ⏱️ {elapsed:.2f}s | 💰 ~{est_tokens} Tokens Saved"
                else:
                    # 2. Run RAG Chain with effective_question
                    response = rag_chain_with_memory.invoke(
                        {"question": effective_question},
                        config={
                            "configurable": {"session_id": st.session_state.active_session}
                        },
                    )
                    full_response = getattr(response, "content", str(response))
                    elapsed = time.perf_counter() - start_time
                    st.session_state.cache_misses += 1
                    meta_badge = f"🌐 LLM Generated | ⏱️ {elapsed:.2f}s"

                    # 3. Evaluate response before saving to Semantic Cache
                    eval_result = evaluate_response(full_response)
                    if eval_result["should_cache"]:
                        cache.save_answer(effective_question, full_response)

            except Exception as e:
                full_response = f"⚠️ Error: {e}"

            response_placeholder.markdown(full_response)
            if meta_badge:
                st.caption(meta_badge)

            # Show Excel Download button if Test Scenarios & Test Steps were generated
            if evaluate_response(full_response)["has_qa_format"]:
                excel_bytes = extract_test_cases_to_excel(full_response)
                st.download_button(
                    label="📥 Download Test Cases (.xlsx)",
                    data=excel_bytes,
                    file_name="QA_Test_Cases_Latest.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key=f"download_latest_{uuid.uuid4()}",
                )

        current_session["chat_history"].append(
            {
                "role": "assistant",
                "content": full_response,
                "meta_badge": meta_badge,
            }
        )

# RIGHT SIDE: Dashboards
with dashboard_col:
    with st.expander("📊 Knowledge Base Tracker", expanded=True):
        VECTOR_DB_PATH = os.path.join(project_root, "vectorstores", "openai_faiss_index")

        if vectorstore is not None:
            stats = get_vector_db_stats(
                vectorstore=vectorstore,
                folder_path=VECTOR_DB_PATH
            )

            st.metric("Total Vectors", stats["total_vectors"])
            st.metric("Stored Documents", stats["stored_documents"])
            st.metric("Duplicates", stats["duplicate_documents"])
            st.metric("Database Size", stats["database_size"])
            st.metric("Source Documents", stats["source_documents"])

            st.caption(f"Last checked: {stats['last_checked']}")
        else:
            st.info("Vector database not loaded.")

        # Button to Reset Knowledge Base Vector DB
        if st.button("🗑️ Reset Knowledge Base DB", key="reset_vector_db", use_container_width=True):
            if os.path.exists(VECTOR_DB_PATH):
                shutil.rmtree(VECTOR_DB_PATH)
                os.makedirs(VECTOR_DB_PATH, exist_ok=True)
            st.session_state.processed_files = set()
            st.session_state.current_doc_text = None
            st.session_state.current_doc_name = None
            st.success("Knowledge Base Vector DB cleared!")
            st.rerun()

    with st.expander("⚡ Semantic Knowledge Base Tracker", expanded=True):
        cache_stats = cache.get_cache_stats()
        total_queries = st.session_state.cache_hits + st.session_state.cache_misses
        hit_rate = round((st.session_state.cache_hits / total_queries) * 100, 1) if total_queries > 0 else 0.0

        st.metric("💾 Cache Memory Size", f"{cache_stats['memory_size_kb']} KB")
        st.metric("📦 Total Cached Q&As", cache_stats["total_entries"])
        st.metric("🎯 Cache Hit Rate", f"{hit_rate}% ({st.session_state.cache_hits}/{total_queries})")
        st.metric("💰 Est. Tokens Saved", f"{st.session_state.tokens_saved:,}")
        st.metric("🔁 Duplicates Found", cache_stats["duplicate_count"])
        st.caption(f"Last updated: {cache_stats['last_updated']}")

        # Button to Reset Semantic Cache DB
        if st.button("🗑️ Clear Semantic Cache DB", key="reset_semantic_cache", use_container_width=True):
            cache_dir = os.path.join(project_root, "vectorstores", "semantic_cache")
            if os.path.exists(cache_dir):
                shutil.rmtree(cache_dir)
                os.makedirs(cache_dir, exist_ok=True)
            cache.vectorstore = None
            st.session_state.cache_hits = 0
            st.session_state.cache_misses = 0
            st.session_state.tokens_saved = 0
            st.success("Semantic Cache DB cleared!")
            st.rerun()