import base64
import logging
import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ASSETS = Path(__file__).with_name("assets")
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.llm.rag_chain import RAGChain
from src.pipeline.ingestion_pipeline import run_ingestion

st.set_page_config(
    page_title="Support Atlas · Enterprise Customer Support Assistant",
    page_icon="📑",
    layout="wide",
    initial_sidebar_state="auto",
)


@st.cache_resource
def initialize_rag():
    return RAGChain(top_k=8)


@st.cache_data
def workspace_header():
    css = (ASSETS / "workspace.css").read_text(encoding="utf-8")
    illustration = base64.b64encode((ASSETS / "atlas.png").read_bytes()).decode("ascii")
    return f"""
<style>{css}</style>
<div class="atlas-hero">
  <img src="data:image/png;base64,{illustration}" alt="">
  <div class="atlas-label">Enterprise Customer Support Assistant</div>
  <h1>Support Atlas</h1>
  <p>Ask a question. Find the page behind the answer.</p>
</div>
"""


def render_reply(message):
    if message.get("error"):
        st.error(message["content"])
        return
    st.markdown(message["content"])
    sources = message.get("sources", [])
    if sources:
        with st.expander(f"Source pages ({len(sources)})"):
            for source in sources:
                st.text(f"{source['source']}  ·  Page {source['page']}")


st.session_state.setdefault("messages", [])
with st.sidebar:
    st.header("Document library")
    st.caption("Index one PDF at a time. Indexing replaces the shared knowledge base and clears this chat.")
    uploaded_file = st.file_uploader("Choose a PDF", type=["pdf"], key="knowledge_pdf_upload")
    if st.button("Index document", type="primary", disabled=uploaded_file is None):
        file_path = PROJECT_ROOT / "documents" / Path(uploaded_file.name).name
        try:
            with st.spinner("Reading pages and indexing passages…"):
                file_path.parent.mkdir(parents=True, exist_ok=True)
                file_path.write_bytes(uploaded_file.getbuffer())
                count = run_ingestion(str(file_path), persist_directory="data/chroma_db")
            initialize_rag.clear()
            st.session_state.messages = []
            st.session_state.index_notice = f"Indexed {file_path.name} · {count} passages"
            st.rerun()
        except Exception:
            logging.exception("PDF indexing failed")
            st.error("Indexing failed. Check that the PDF contains selectable text and that Ollama is running.")
    if notice := st.session_state.pop("index_notice", None):
        st.success(notice)
    st.divider()
    if st.button("Clear conversation", disabled=not st.session_state.messages):
        st.session_state.messages = []
        st.rerun()

st.markdown(workspace_header(), unsafe_allow_html=True)
st.subheader("Conversation")
starter_area = st.empty()
starter = None
if not st.session_state.messages:
    with starter_area.container():
        st.caption("Open the document library in the sidebar to index a PDF, then choose a question or write your own.")
        prompts = (
            ("Summarise the document", "What are the main points of this document?"),
            ("Find requirements", "What requirements does this document specify?"),
            ("Find deadlines", "What deadlines or time limits does this document mention?"),
        )
        for column, (label, prompt) in zip(st.columns(len(prompts)), prompts):
            if column.button(label, use_container_width=True):
                starter = prompt

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        render_reply(message)

typed_question = st.chat_input("Ask about the indexed document…")
question = typed_question or starter
if question:
    starter_area.empty()
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Finding passages and checking the answer…"):
                result = initialize_rag().ask(question)
            reply = {"role": "assistant", "content": result["answer"], "sources": result["sources"]}
        except Exception:
            logging.exception("Question processing failed")
            reply = {
                "role": "assistant",
                "content": "The question could not be processed. Check that Ollama is running and both models are installed, then try again.",
                "error": True,
            }
        render_reply(reply)
        st.session_state.messages.append(reply)
    st.rerun()
