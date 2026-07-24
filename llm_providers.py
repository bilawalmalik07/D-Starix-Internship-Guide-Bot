"""
llm_providers.py
-----------------
Generates the final answer using Google's Gemini API, grounded in the
context chunks retrieved by the RAG pipeline.
"""

import os
import google.generativeai as genai

SYSTEM_INSTRUCTIONS = (
    "You are the DStarix Internship Guide Chatbot. Answer the user's question "
    "using ONLY the provided context from the internship guide document. "
    "If the answer is not contained in the context, say you don't have that "
    "information in the guide rather than making something up. Keep answers "
    "clear, concise, and helpful."
)


def build_prompt(question: str, context_chunks: list) -> str:
    context = "\n\n---\n\n".join(context_chunks)
    return (
        f"Context from the internship guide:\n\n{context}\n\n"
        f"Question: {question}\n\n"
        f"Answer based only on the context above:"
    )


def generate_answer(question: str, context_chunks: list) -> str:
    genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    model = genai.GenerativeModel(model_name, system_instruction=SYSTEM_INSTRUCTIONS)

    response = model.generate_content(build_prompt(question, context_chunks))
    return response.text.strip()
