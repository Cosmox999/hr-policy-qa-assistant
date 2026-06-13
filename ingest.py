"""Document ingestion & embedding (run once).

Loads every .txt policy file, splits it into overlapping word-based chunks,
embeds each chunk with a local sentence-transformers model, and saves the
embeddings + chunk text + source filename to data/embeddings.pkl.

Usage:
    python ingest.py
"""
import glob
import os
import pickle

import config  # imported first: sets env vars that quiet TF before the import below

import numpy as np
from sentence_transformers import SentenceTransformer


def chunk_text(text, chunk_words=config.CHUNK_WORDS,
               overlap_words=config.CHUNK_OVERLAP_WORDS):
    """Split text into ~chunk_words-sized passages with a small overlap.

    Word-based chunking keeps related sentences together while the overlap
    avoids losing context that straddles a chunk boundary.
    """
    words = text.split()
    if not words:
        return []

    chunks = []
    step = max(1, chunk_words - overlap_words)
    for start in range(0, len(words), step):
        chunk = " ".join(words[start:start + chunk_words])
        if chunk.strip():
            chunks.append(chunk)
        if start + chunk_words >= len(words):
            break
    return chunks


def load_and_chunk(policies_dir=config.POLICIES_DIR):
    """Return parallel lists of (chunk_text, source_filename)."""
    paths = sorted(glob.glob(os.path.join(policies_dir, "*.txt")))
    if not paths:
        raise FileNotFoundError(
            f"No .txt policy files found in {policies_dir}. "
            "Add documents to data/policies/ first."
        )

    texts, sources = [], []
    for path in paths:
        filename = os.path.basename(path)
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        chunks = chunk_text(content)
        for chunk in chunks:
            texts.append(chunk)
            sources.append(filename)
        print(f"  - {filename}: {len(chunks)} chunks")
    return texts, sources


def main():
    print(f"Loading policy documents from {config.POLICIES_DIR} ...")
    texts, sources = load_and_chunk()
    print(f"Total chunks: {len(texts)}")

    print(f"Loading embedding model '{config.EMBEDDING_MODEL}' "
          "(first run downloads it) ...")
    model = SentenceTransformer(config.EMBEDDING_MODEL)

    print("Generating embeddings ...")
    embeddings = model.encode(
        texts, normalize_embeddings=True, show_progress_bar=True
    ).astype(np.float32)

    store = {"embeddings": embeddings, "texts": texts, "sources": sources}
    os.makedirs(os.path.dirname(config.EMBEDDINGS_PATH), exist_ok=True)
    with open(config.EMBEDDINGS_PATH, "wb") as f:
        pickle.dump(store, f)

    print(f"\nSaved {len(texts)} chunks to {config.EMBEDDINGS_PATH}")
    print("Ingestion complete. You can now run: python main.py")


if __name__ == "__main__":
    main()
