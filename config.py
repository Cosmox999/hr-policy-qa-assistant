"""Shared configuration for the HR Policy Q&A Assistant.

Centralizes paths and constants so ingest.py, qa_engine.py, and the Phase 2
modules all agree on the same model and file locations.
"""
import os

# --- Quiet startup ---
# sentence-transformers pulls in `transformers`, which auto-imports TensorFlow
# if installed and prints noisy oneDNN/CUDA logs. Our model runs on PyTorch, so
# tell transformers to skip TensorFlow and silence any TF logging. These must be
# set BEFORE transformers/sentence-transformers is imported, so config.py is
# imported first everywhere.
os.environ.setdefault("USE_TF", "0")                 # transformers: don't load TF
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")   # if TF loads anyway: errors only
os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")  # suppress the oneDNN notice

# Load GROQ_API_KEY (and any other vars) from a local .env file if present.
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# --- Paths ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
POLICIES_DIR = os.path.join(BASE_DIR, "data", "policies")
EMBEDDINGS_PATH = os.path.join(BASE_DIR, "data", "embeddings.pkl")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

# --- Models ---
# Local embedding model (free, no API key, runs on CPU).
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
# Groq-hosted LLM for answer generation (OpenAI-compatible API).
GROQ_MODEL = "llama-3.3-70b-versatile"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"

# --- Retrieval / chunking ---
TOP_K = 3                  # number of chunks retrieved per query
CHUNK_WORDS = 180          # approximate words per chunk
CHUNK_OVERLAP_WORDS = 30   # overlap between consecutive chunks

# --- Phase 2: escalation threshold ---
# If the best chunk similarity is below this, the query is treated as a likely
# documentation gap and escalated to HR.
ESCALATION_THRESHOLD = 0.40
