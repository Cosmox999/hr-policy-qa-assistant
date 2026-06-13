# data/

Holds the knowledge base for the HR Policy Q&A Assistant.

- **`policies/`** — the source HR policy documents (plain-text). These are the
  ground truth the assistant answers from.
- **`embeddings.pkl`** *(generated, not committed)* — the vector index built by
  `python ingest.py` from the files in `policies/`. It is recreated locally and
  is intentionally git-ignored.

To (re)build the index after changing any policy document, run:

```bash
python ingest.py
```
