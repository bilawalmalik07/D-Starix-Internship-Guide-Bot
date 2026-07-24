"""
ingest.py
---------
Standalone script to (re)build the FAISS vector store from the internship
guide PDF located at data/internship_guide.pdf.

Run this whenever you replace the internship guide document, or delete the
vector_store/ folder and just start the app (it will auto-ingest on startup).

Usage:
    python3 ingest.py
"""

import os
import sys

from dotenv import load_dotenv

from rag_engine import DATA_DIR, RAGPipeline

load_dotenv()


def main():
    pdf_path = os.path.join(DATA_DIR, "internship_guide.pdf")
    if not os.path.exists(pdf_path):
        print(f"ERROR: Could not find guide document at {pdf_path}")
        sys.exit(1)

    print(f"Ingesting: {pdf_path}")
    pipeline = RAGPipeline()
    num_chunks = pipeline.ingest(pdf_path)
    print(f"Done. Indexed {num_chunks} chunks into the vector store.")


if __name__ == "__main__":
    main()
