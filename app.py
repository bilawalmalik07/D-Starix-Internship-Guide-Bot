"""
app.py
------
Flask web application for the DStarix Internship Guide Chatbot (RAG-based).

Run with:
    python3 app.py

Then open http://localhost:5050 in your browser.
"""

import os
import traceback

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from rag_engine import RAGPipeline
import llm_providers

load_dotenv()

app = Flask(__name__)

# Build / load the vector store once at startup so requests are fast.
pipeline = RAGPipeline()
_startup_error = None
try:
    pipeline.ensure_ready()
except Exception as exc:  # noqa: BLE001
    # Defer the error to request time so the server still starts and can
    # report a friendly message (e.g. missing API key) instead of crashing.
    _startup_error = str(exc)
    traceback.print_exc()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "ready": _startup_error is None})


@app.route("/api/chat", methods=["POST"])
def chat():
    if _startup_error:
        return jsonify({"error": f"Chatbot is not ready: {_startup_error}"}), 500

    data = request.get_json(silent=True) or {}
    question = (data.get("message") or "").strip()

    if not question:
        return jsonify({"error": "Please provide a non-empty 'message'."}), 400

    try:
        results = pipeline.retrieve(question)
        context_chunks = [chunk for chunk, _score in results]

        if not context_chunks:
            answer = (
                "I couldn't find anything relevant to that in the internship "
                "guide. Could you rephrase your question?"
            )
        else:
            answer = llm_providers.generate_answer(question, context_chunks)

        sources = [
            {"chunk": chunk[:220] + ("..." if len(chunk)
                                     > 220 else ""), "score": round(score, 3)}
            for chunk, score in results
        ]
        return jsonify({"answer": answer, "sources": sources})

    except Exception as exc:  # noqa: BLE001
        traceback.print_exc()
        return jsonify({"error": f"Something went wrong: {exc}"}), 500


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "true").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
