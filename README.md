# DStarix Internship Guide Chatbot (RAG)

## Project Description
A Retrieval-Augmented Generation (RAG) chatbot, delivered as a web app, that
answers questions about the DStarix internship's GitHub & submission
guidelines. Instead of relying on an LLM's general knowledge, the app
retrieves the most relevant passages from the internship guide document
using vector similarity search, and passes only that context to the LLM so
answers stay grounded in the actual document.

Built for **Week 3 — Retrieval-Augmented Generation (RAG)**.

## Features
- Web chat interface (Flask backend + vanilla HTML/CSS/JS frontend) — no CLI required
- PDF document loader that extracts and chunks the internship guide
- Overlapping character-based text splitter tuned for coherent chunks
- Gemini embeddings (`gemini-embedding-001`) for semantic search
- FAISS vector database for fast similarity search, persisted to disk
- Answer generation via **Google Gemini** (`gemini-2.5-flash`)
- Shows the retrieved source passages ("waypoints") behind every answer
- Graceful error handling if API keys are missing or a query has no relevant match

## Technologies Used
- Python 3.10+
- Flask (web server + API)
- FAISS (`faiss-cpu`) — vector database
- pypdf — PDF text extraction
- Google Gemini API — embeddings and chat completion
- Google Gemini API / Anthropic Claude API — optional chat completion providers
- HTML / CSS / JavaScript — frontend chat UI

## Installation Instructions

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd week-3-rag-chatbot
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

## Setup Instructions

1. **Configure environment variables**
   ```bash
   cp .env.example .env
   ```
   Then edit `.env` and fill in:
   - `GEMINI_API_KEY` — required for both embeddings and chat generation
   - `GEMINI_MODEL` — which Gemini model answers questions (defaults to `gemini-2.5-flash`)

   Never commit your real `.env` file — it's already listed in `.gitignore`.

2. **The knowledge base document is already included**
   `data/internship_guide.pdf` is the internship guide used to build the
   chatbot's knowledge base. To use a different document, replace this file
   (keep the same filename) or point `ingest.py` at a new path.

3. **(Optional) Pre-build the vector store**
   ```bash
   python ingest.py
   ```
   This is optional — if you skip it, the app automatically builds the
   vector store the first time it starts.

## Usage Guide

1. **Start the web app**
   ```bash
   python app.py
   ```
2. Open your browser to **http://localhost:5000**
3. Type a question about the internship guide, e.g.:
   - "What files does every repository need?"
   - "When is the weekly submission deadline?"
   - "What should I never upload to GitHub?"
4. Each answer includes a **Waypoints** section showing the exact passages
   from the guide that were retrieved to generate the response.

### API (used internally by the frontend, also usable directly)
| Method | Endpoint      | Body                        | Description                     |
|--------|---------------|------------------------------|----------------------------------|
| GET    | `/api/health` | —                             | Reports whether the bot is ready |
| POST   | `/api/chat`   | `{"message": "your question"}`| Returns `{answer, sources}`      |

## Project Structure
```
week-3-rag-chatbot/
├── app.py                  # Flask web server & API routes
├── rag_engine.py           # PDF loading, chunking, embeddings, FAISS store
├── llm_providers.py        # Gemini answer-generation logic
├── ingest.py                # Standalone script to (re)build the vector store
├── requirements.txt
├── .env.example
├── .gitignore
├── data/
│   └── internship_guide.pdf   # Knowledge base document
├── vector_store/              # Auto-generated FAISS index (gitignored)
├── templates/
│   └── index.html          # Chat UI markup
└── static/
    ├── style.css            # Chat UI styling
    └── script.js            # Chat UI behavior (fetch calls to /api/chat)
```

## Example Outputs

**Q: What files does every repository need?**
> Every repository should include: complete source code, a README.md,
> requirements.txt, a .gitignore, and any additional project files required
> for execution. If your project uses environment variables, include a
> sample configuration file such as .env.example.

**Q: When is the weekly submission deadline?**
> Weekly assignments must be submitted before the start of the following
> week — specifically, every Sunday, with all repository links submitted
> before Monday begins.

## Notes on RAG Architecture
1. **Load** — `rag_engine.load_pdf_text()` extracts raw text from the PDF.
2. **Split** — `rag_engine.split_text()` breaks the text into ~800-character
   overlapping chunks on sentence boundaries where possible.
3. **Embed** — `Embedder` calls Gemini's embedding model on each chunk.
4. **Store** — `VectorStore` normalizes and indexes the embeddings in FAISS
   (`IndexFlatIP`, i.e. cosine similarity), and persists the index + chunks
   to `vector_store/`.
5. **Retrieve** — On each query, the question is embedded and FAISS returns
   the top-k most similar chunks.
6. **Generate** — The retrieved chunks are inserted into a prompt and sent
   to Gemini, which answers using only that context.
