"""
rag_engine.py
--------------
Core Retrieval-Augmented Generation (RAG) logic for the DStarix Internship
Guide Chatbot.

Responsibilities:
  1. Load the internship guide PDF and extract raw text (Document Loader).
  2. Split the text into overlapping chunks (Text Splitter / Chunking Strategy).
  3. Embed each chunk using Gemini's embedding model (Embedding Model).
  4. Store / load the embeddings in a FAISS vector index (Vector Database).
  5. Run similarity search to retrieve the most relevant chunks for a query
     (Similarity Search / Retriever).
"""

import os
import pickle
from typing import List, Tuple

import faiss
import numpy as np
from pypdf import PdfReader
import google.generativeai as genai

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
STORE_DIR = os.path.join(os.path.dirname(__file__), "vector_store")
INDEX_PATH = os.path.join(STORE_DIR, "faiss.index")
CHUNKS_PATH = os.path.join(STORE_DIR, "chunks.pkl")

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "models/gemini-embedding-001")
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "800"))       # characters per chunk
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))  # overlap between chunks
TOP_K = int(os.getenv("TOP_K", "4"))                    # chunks retrieved per query


# --------------------------------------------------------------------------- #
# Document Loader
# --------------------------------------------------------------------------- #
def load_pdf_text(pdf_path: str) -> str:
    """Extract raw text from a PDF file."""
    reader = PdfReader(pdf_path)
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages)


# --------------------------------------------------------------------------- #
# Text Splitter (simple recursive character splitter, no extra dependencies)
# --------------------------------------------------------------------------- #
def split_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
    """
    Split text into overlapping chunks. Tries to break on paragraph/sentence
    boundaries where possible so chunks stay semantically coherent.
    """
    text = " ".join(text.split())  # normalize whitespace
    if not text:
        return []

    chunks = []
    start = 0
    text_len = len(text)

    while start < text_len:
        end = min(start + chunk_size, text_len)

        # Try to end on a sentence boundary for cleaner chunks
        if end < text_len:
            boundary = text.rfind(". ", start, end)
            if boundary != -1 and boundary > start + chunk_size * 0.5:
                end = boundary + 1

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= text_len:
            break
        start = end - overlap  # step forward with overlap

    return chunks


# --------------------------------------------------------------------------- #
# Embeddings
# --------------------------------------------------------------------------- #
class Embedder:
    def __init__(self, api_key: str = None, model: str = EMBEDDING_MODEL):
        genai.configure(api_key=api_key or os.getenv("GEMINI_API_KEY"))
        self.model = model

    def embed(self, texts: List[str], task_type: str = "retrieval_document") -> np.ndarray:
        """Embed a list of texts, returning a (n, dim) float32 numpy array."""
        if not texts:
            return np.zeros((0, 3072), dtype="float32")

        # Gemini's embed_content handles one request per call; loop for
        # reliability across SDK versions rather than assuming batch support.
        vectors = []
        for text in texts:
            result = genai.embed_content(
                model=self.model,
                content=text,
                task_type=task_type,
            )
            vectors.append(result["embedding"])
        return np.array(vectors, dtype="float32")


# --------------------------------------------------------------------------- #
# Vector Store (FAISS)
# --------------------------------------------------------------------------- #
class VectorStore:
    def __init__(self):
        self.index = None
        self.chunks: List[str] = []

    def build(self, chunks: List[str], embeddings: np.ndarray):
        self.chunks = chunks
        dim = embeddings.shape[1]
        # Normalize for cosine similarity via inner product
        faiss.normalize_L2(embeddings)
        self.index = faiss.IndexFlatIP(dim)
        self.index.add(embeddings)

    def save(self):
        os.makedirs(STORE_DIR, exist_ok=True)
        faiss.write_index(self.index, INDEX_PATH)
        with open(CHUNKS_PATH, "wb") as f:
            pickle.dump(self.chunks, f)

    def load(self) -> bool:
        if not (os.path.exists(INDEX_PATH) and os.path.exists(CHUNKS_PATH)):
            return False
        self.index = faiss.read_index(INDEX_PATH)
        with open(CHUNKS_PATH, "rb") as f:
            self.chunks = pickle.load(f)
        return True

    def search(self, query_embedding: np.ndarray, k: int = TOP_K) -> List[Tuple[str, float]]:
        faiss.normalize_L2(query_embedding)
        scores, indices = self.index.search(query_embedding, k)
        results = []
        for idx, score in zip(indices[0], scores[0]):
            if idx == -1:
                continue
            results.append((self.chunks[idx], float(score)))
        return results


# --------------------------------------------------------------------------- #
# High-level RAG pipeline
# --------------------------------------------------------------------------- #
class RAGPipeline:
    def __init__(self, api_key: str = None):
        self.embedder = Embedder(api_key=api_key)
        self.store = VectorStore()

    def ingest(self, pdf_path: str):
        """Build the vector store from the internship guide PDF."""
        text = load_pdf_text(pdf_path)
        chunks = split_text(text)
        if not chunks:
            raise ValueError(f"No extractable text found in {pdf_path}")
        embeddings = self.embedder.embed(chunks)
        self.store.build(chunks, embeddings)
        self.store.save()
        return len(chunks)

    def ensure_ready(self, pdf_path: str = os.path.join(DATA_DIR, "internship_guide.pdf")):
        """Load an existing vector store, or build one if it doesn't exist yet."""
        if not self.store.load():
            self.ingest(pdf_path)

    def retrieve(self, query: str, k: int = TOP_K) -> List[Tuple[str, float]]:
        query_embedding = self.embedder.embed([query], task_type="retrieval_query")
        return self.store.search(query_embedding, k=k)
