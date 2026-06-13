# Solution Design — HR Policy Q&A Assistant

_Prepared for the People / HR team. Written for a non-technical audience._

---

## 1. Problem summary

Employees constantly ask HR routine questions — leave, work-from-home,
compensation, onboarding, conduct. Today HR answers these manually by searching
documents and replying over email or chat, which causes **delays, inconsistent
answers, and a lot of repetitive manual effort**. We want employees to get
instant, consistent answers, while HR focuses on the cases that genuinely need a
human.

## 2. Proposed solution

An **AI policy assistant** that employees can ask questions in plain English.
The assistant looks up the relevant section of the official HR policy documents
and generates a clear, grounded answer **with the source document cited**. It
only answers from approved policy content — if the answer isn't in the
documents, it honestly says so and points the employee to HR instead of guessing.

This approach is called **Retrieval-Augmented Generation (RAG)**: we *retrieve*
the most relevant policy text first, then have the AI *generate* an answer
strictly from that text. This keeps answers accurate and traceable, which is
essential for HR content.

## 3. End-to-end workflow

```mermaid
flowchart TD
    A[Employee asks a question] --> B[Convert question to an embedding]
    B --> C[Search policy chunks by similarity]
    C --> D{Top match confident enough?}
    D -- Yes --> E[Send top 3 policy chunks as context to the LLM]
    E --> F[LLM writes a grounded answer, citing source docs]
    F --> G[Answer + source + confidence shown to employee]
    D -- No --> H[Fallback: 'No info in policies — contact HR']
    H --> I[Log + draft escalation email to HR]
    G --> J[Log query for analytics]
    I --> J
```

**One-time setup step (not shown above):** all policy documents are split into
passages and converted to embeddings once, by running `ingest.py`. The live
workflow above then searches those stored embeddings.

## 4. Tools & why we chose them

| Need | Tool | Why |
|------|------|-----|
| Turn text into searchable "meaning" vectors | **sentence-transformers** (`all-MiniLM-L6-v2`) | Runs locally, free, no API key, no per-query cost. Fast and accurate enough for this scale. |
| Generate the final written answer | **Groq-hosted Llama 3.3 70B** (OpenAI-compatible API) | Very fast responses, generous free tier, strong instruction-following so it reliably sticks to the provided context and cites sources. |
| Store & search the policy vectors | **Simple local file** (NumPy arrays in a pickle) | At 5 documents / ~15 passages, a database is unnecessary. In-memory cosine similarity is instant. |
| Language / orchestration | **Python** | Standard, readable, easy for the team to extend. |

The local vector store is deliberately simple and **swappable** — at larger
scale it can be replaced with FAISS, pgvector, or Pinecone without changing the
rest of the system.

## 5. Assumptions

- Policy documents are plain text for this prototype. In production we would
  ingest real formats (PDF, Word, Confluence, SharePoint, Google Drive).
- The policy content is **fictional sample data** generated for the prototype.
- Single language (English).
- **No access control** on document sensitivity — every employee can see every
  policy. A real deployment would respect document-level permissions.
- Happy-path prototype: no authentication, no production UI hardening, no rate
  limiting. The assignment explicitly does not require these.
- The Groq free tier is sufficient for prototype query volumes.

## 6. Business impact estimate

These are illustrative estimates to show how impact would be quantified; real
numbers would come from HR's own ticket/email data.

| Assumption | Value |
|------------|-------|
| HR time per routine query today (search + reply) | ~10–15 min (use **12 min**) |
| Routine HR queries across the org | ~**50 / week** |
| Share that are routine & answerable from policy docs | ~**65%** → ~33 queries/week |

**Time saved:** 33 queries × 12 min ≈ **6.5 HR hours saved per week**
(~**28 hours/month**, ~**340 hours/year**), plus faster answers for employees
(seconds instead of hours/days) and **consistent** wording every time. HR is
freed to handle only the ~35% of queries that are genuine edge cases or
escalations — which the assistant now surfaces automatically (see below).

## 7. What's next / production path

1. **Connect to the real document repository** (SharePoint / Confluence /
   Google Drive) with scheduled re-ingestion so answers stay current.
2. **Front-end where employees already are** — a Slack or Microsoft Teams bot.
3. **Access control** so sensitive policies are only retrievable by authorized
   employees.
4. **Feedback loop** — let employees rate answers ("helpful / not"), and use the
   analytics + escalation logs to continuously improve retrieval and close
   documentation gaps.

---

## Bonus / Future Enhancements (already prototyped)

These are **additive, optional modules**. Phase 1 above runs completely on its
own without them — they layer on extra business value when enabled.

- **A. Auto-escalation for unanswered queries** (`escalate.py`) — when the
  assistant isn't confident (low match score) or has no answer, the question is
  logged to `output/escalated_queries.csv` and a ready-to-send **draft email to
  HR** is generated in `output/escalations/`. This is the HR-query equivalent of
  "flag for human review": nothing falls through the cracks.

- **B. Query analytics & policy-gap report** (`analytics.py`) — every question
  is logged, then auto-categorized by topic (Leave / WFH / Compensation /
  Onboarding / Conduct / Other). Running `python analytics.py` produces
  `output/analytics_report.md` showing the most-asked categories, the most-asked
  questions, and — most valuably — **which topics employees ask about but the
  docs can't answer**, i.e. a prioritized list of policy documentation gaps for
  HR to fix.

- **C. Source citation with confidence** — every answer shows the source
  document(s) and a match-confidence percentage (e.g. _"Source: wfh_policy.txt
  (match confidence: 82%)"_) so employees and HR can sanity-check grounding.

- **D. Conversational memory** — the assistant remembers the last couple of
  exchanges, so natural follow-ups work (e.g. _"What about for part-time
  employees?"_ after a leave question).

- **E. Minimal web UI** (`app_streamlit.py`) — an optional browser chat
  interface as an alternative to the command line, for non-technical users.
