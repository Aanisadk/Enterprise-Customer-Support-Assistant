![Support Atlas — Enterprise Customer Support Assistant](docs/images/support-atlas.png)

# Support Atlas

Ask a support question in plain English and check the PDF pages behind the answer. Support Atlas is the Streamlit interface for **Enterprise Customer Support Assistant**. It searches the indexed document in two ways, sends the strongest passages to a local Qwen model, and checks the draft against those passages before displaying it.

[Run locally](#run-locally) · [Try the sample policy](#try-the-sample-policy) · [Explore the retrieval pipeline](#how-a-question-becomes-an-answer)

<details>
<summary>Preview the Streamlit workspace</summary>

![Support Atlas workspace with the PDF library, question starters and chat input](docs/images/workspace.png)

</details>

## Try the sample policy

1. Start the app using the instructions below. Open **Document library** in the sidebar and choose [sample_support_policy.pdf](Enterprise-Customer-Support-Assistant/documents/sample_support_policy.pdf).
2. Select **Index document**. This replaces the shared index with the selected PDF and starts a fresh conversation in your session.
3. Ask **“What do I need to provide to request a refund?”** The policy lists an order number and proof of purchase. Expand **Source pages** to check page 1.

| Ask the sample policy | Detail to look for on page 1 |
| --- | --- |
| How long do I have to request a refund? | Within 30 days of purchase |
| How long does standard delivery take? | Usually 3 to 5 business days |
| Where can I reset my password? | The **Forgot Password** option on the login page |

## Run locally

Use Python 3.11 and a running [Ollama](https://ollama.com/) service on the same machine as Streamlit. The embedding model indexes and searches passages. The chat model writes and verifies answers.

```sh
git clone https://github.com/Aanisadk/Enterprise-Customer-Support-Assistant.git
cd Enterprise-Customer-Support-Assistant
python -m venv .venv
```

Activate the environment with `source .venv/bin/activate` on macOS or Linux, or `.venv\Scripts\activate.bat` in Windows Command Prompt. From the repository root, run:

```sh
python -m pip install -r requirements.txt
ollama pull nomic-embed-text
ollama pull qwen2.5:3b
python -m streamlit run Enterprise-Customer-Support-Assistant/src/interface/app.py
```

Open [localhost:8501](http://localhost:8501). If the model commands report a connection error, start Ollama with `ollama serve` in a separate terminal. Choose a PDF with selectable text so the loader can extract its pages.

## How a question becomes an answer

```mermaid
flowchart TD
    P["Indexed PDF passages"] --> D["Dense vector search"]
    P --> K["BM25 keyword search"]
    Q["Question"] --> D
    Q --> K
    D --> F["Weighted reciprocal rank fusion"]
    K --> F
    F --> G["Qwen drafts an answer from retrieved passages"]
    G --> V{"Does the verifier find support?"}
    V -->|Yes| A["Answer and source pages"]
    V -->|No| U["Insufficient evidence message"]
```

The retrieval chain requests up to eight passages. The source list identifies the retrieved pages used as context. If the search returns nothing or verification fails, the app displays an insufficient-evidence message.

| Explore the code | Responsibility |
| --- | --- |
| [Streamlit workspace](Enterprise-Customer-Support-Assistant/src/interface/app.py) | Upload, index, chat and inspect source pages |
| [Ingestion](Enterprise-Customer-Support-Assistant/src/pipeline/ingestion_pipeline.py) | Extract PDF text, split pages and refresh the ChromaDB index |
| [Hybrid retriever](Enterprise-Customer-Support-Assistant/src/retrieval/hybrid_retriever.py) | Combine semantic and keyword rankings |
| [Answer chain](Enterprise-Customer-Support-Assistant/src/llm/rag_chain.py) | Assemble context, request an answer and collect page references |
| [Verifier](Enterprise-Customer-Support-Assistant/src/llm/answer_verifier.py) | Check the draft against the retrieved text |

## Run the tests

From the repository root with the environment active:

```sh
cd Enterprise-Customer-Support-Assistant
python -m pytest -q
```

The real-embedding tests require Ollama with `nomic-embed-text` installed. To run the preprocessing and storage checks independently:

```sh
python -m pytest -q tests/test_preprocessing.py tests/test_vector_store.py tests/test_chroma_store.py
```
