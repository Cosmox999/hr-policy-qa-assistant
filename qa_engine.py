"""Retrieval-augmented Q&A engine.

Embeds the user query, finds the most similar policy chunks via cosine
similarity, and asks a Groq-hosted LLM to answer using ONLY that context.

Public API:
    answer_question(query, history=None) -> dict
"""
import os
import pickle

import config  # imported first: sets env vars that quiet TF before the import below

import numpy as np
from sentence_transformers import SentenceTransformer

FALLBACK_MESSAGE = (
    "I don't have information about this in the policy documents — "
    "please reach out to HR directly."
)

SYSTEM_PROMPT = (
    "You are an HR policy assistant for Acme Corp. Answer the employee's "
    "question using ONLY the policy context provided. Follow these rules:\n"
    "1. Base your answer strictly on the context. Do not use outside knowledge.\n"
    "2. Cite the source document(s) you used, e.g. (Source: leave_policy.txt).\n"
    "3. If the context does not contain the answer, reply with EXACTLY this "
    "sentence and nothing else: \"" + FALLBACK_MESSAGE + "\"\n"
    "Keep answers concise and clear for a non-technical employee."
)

# --- Lazily-loaded singletons (loaded once, reused across queries) ---
_model = None
_store = None
_groq_client = None


def _get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(config.EMBEDDING_MODEL)
    return _model


def _get_store():
    global _store
    if _store is None:
        if not os.path.exists(config.EMBEDDINGS_PATH):
            raise FileNotFoundError(
                "Embeddings not found. Run `python ingest.py` first."
            )
        with open(config.EMBEDDINGS_PATH, "rb") as f:
            _store = pickle.load(f)
    return _store


def _get_groq_client():
    global _groq_client
    if _groq_client is None:
        from groq import Groq  # imported here so retrieval works without the key
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GROQ_API_KEY is not set. Get a free key from "
                "https://console.groq.com and set it as an environment "
                "variable (see README)."
            )
        _groq_client = Groq(api_key=api_key)
    return _groq_client


def retrieve(query, top_k=config.TOP_K):
    """Return the top_k most similar chunks as a list of dicts."""
    store = _get_store()
    model = _get_model()

    # Embeddings are normalized at ingest time, so a dot product == cosine sim.
    query_vec = model.encode([query], normalize_embeddings=True)[0]
    scores = store["embeddings"] @ query_vec

    top_idx = np.argsort(scores)[::-1][:top_k]
    return [
        {
            "text": store["texts"][i],
            "source": store["sources"][i],
            "score": float(scores[i]),
        }
        for i in top_idx
    ]


def _build_user_prompt(query, chunks, history=None):
    context_blocks = []
    for c in chunks:
        context_blocks.append(f"[From {c['source']}]\n{c['text']}")
    context = "\n\n---\n\n".join(context_blocks)

    parts = []
    if history:
        # Phase 2D: include the last couple of exchanges for follow-up questions.
        convo = "\n".join(
            f"Employee: {h['question']}\nAssistant: {h['answer']}"
            for h in history
        )
        parts.append("Recent conversation (for context on follow-ups):\n" + convo)
    parts.append("Policy context:\n" + context)
    parts.append("Employee question: " + query)
    return "\n\n".join(parts)


def answer_question(query, history=None):
    """Answer a question from the policy documents.

    Returns a dict:
        answer    -> str, the grounded answer (or the fallback message)
        sources   -> list[str], unique source documents used for retrieval
        top_score -> float, similarity of the best-matching chunk
        chunks    -> list[dict], the retrieved chunks (text/source/score)
    """
    chunks = retrieve(query)
    top_score = chunks[0]["score"] if chunks else 0.0
    # Preserve order while de-duplicating source filenames.
    sources = list(dict.fromkeys(c["source"] for c in chunks))

    user_prompt = _build_user_prompt(query, chunks, history)
    client = _get_groq_client()
    response = client.chat.completions.create(
        model=config.GROQ_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.1,
    )
    answer = response.choices[0].message.content.strip()

    return {
        "answer": answer,
        "sources": sources,
        "top_score": top_score,
        "chunks": chunks,
    }
