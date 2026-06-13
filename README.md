# HR Policy Q&A Assistant

An AI assistant that answers employee HR questions directly from company policy
documents, using **Retrieval-Augmented Generation (RAG)**. Answers are grounded
in the official documents, cite their source, and honestly fall back to "contact
HR" when the policies don't cover the question.

Built for the ANSR Global AI Builder Intern assignment. See
[SOLUTION_DESIGN.md](SOLUTION_DESIGN.md) for the business framing, workflow
diagram, assumptions, and impact estimate.

---

## How it works

```
Question → embed → find top 3 matching policy chunks → Groq LLM answers
           using only that context, cites sources → answer + confidence
```

- **Embeddings:** `sentence-transformers` (`all-MiniLM-L6-v2`) — local, free, no key.
- **Answer generation:** Groq-hosted `llama-3.3-70b-versatile`.
- **Vector store:** a simple local NumPy file — no database needed at this scale.

## Setup

**1. Python 3.9+** (developed on 3.12). Install dependencies:

```bash
pip install -r requirements.txt
```

**2. Get a free Groq API key** from <https://console.groq.com> (no credit card
needed). Then make it available to the app — either set an environment variable:

```bash
# Windows (PowerShell)
$env:GROQ_API_KEY = "your_key_here"
# macOS / Linux
export GROQ_API_KEY="your_key_here"
```

…or copy `.env.example` to `.env` and paste your key in (it's loaded
automatically).

**3. Ingest the policy documents (one time):**

```bash
python ingest.py
```

This reads `data/policies/*.txt`, chunks and embeds them, and saves
`data/embeddings.pkl`. Re-run it only when the policy documents change.

**4. Start the assistant:**

```bash
python main.py
```

## Folder structure

```
.
├── data/
│   ├── policies/              # 5 mock HR policy documents (.txt)
│   └── embeddings.pkl         # created by ingest.py
├── config.py                  # shared paths, model names, thresholds
├── ingest.py                  # one-time: chunk + embed the documents
├── qa_engine.py               # retrieval + Groq answer generation (core API)
├── main.py                    # CLI chat interface  ← run this
├── requirements.txt
├── .env.example
├── SOLUTION_DESIGN.md          # the design deliverable
│
│   # ── Phase 2 (optional add-ons; Phase 1 runs fine without them) ──
├── escalate.py                # log + draft HR email for unanswered queries
├── analytics.py               # query log + policy-gap report
├── app_streamlit.py           # optional web UI (alternative to the CLI)
└── output/                    # created at runtime by the Phase 2 modules
```

## Sample questions & expected behavior

| Question | Expected behavior |
|----------|-------------------|
| _How many annual leave days do I get?_ | "24 days…", cites `leave_policy.txt` |
| _What's the hybrid work schedule?_ | "3 days office, 2 remote…", cites `wfh_policy.txt` |
| _When are performance bonuses paid?_ | "Paid in May…", cites `compensation_benefits.txt` |
| _What's the buddy program?_ | Explains the 90-day buddy pairing, cites `onboarding_guide.txt` |
| **_How do I reset my VPN password?_** | **Not in the docs** → returns the fallback: _"I don't have information about this in the policy documents — please reach out to HR directly."_ (and, with Phase 2, escalates to HR) |

## Optional: Phase 2 add-ons

These layer extra value on top of Phase 1 and are documented in
[SOLUTION_DESIGN.md](SOLUTION_DESIGN.md#bonus--future-enhancements-already-prototyped).
They run automatically from `main.py` when present and degrade gracefully if not.

- **Escalation** — unanswered/low-confidence questions are logged to
  `output/escalated_queries.csv` and a draft HR email is written to
  `output/escalations/`.
- **Analytics & policy-gap report** — after asking a few questions, run:
  ```bash
  python analytics.py
  ```
  to generate `output/analytics_report.md` (most-asked topics, top questions,
  and unanswered topics = documentation gaps).
- **Citations + confidence** — shown inline with every CLI answer.
- **Conversational memory** — follow-up questions work within a session.
- **Web UI (optional)** — `pip install streamlit` then:
  ```bash
  streamlit run app_streamlit.py
  ```

## Notes

- Policy content is **fictional sample data** created for this prototype.
- This is a happy-path prototype: no authentication, no production UI hardening —
  per the assignment, which asks to avoid over-engineering.
