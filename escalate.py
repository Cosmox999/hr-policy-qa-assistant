"""Phase 2A — Auto-escalation for unanswered / low-confidence queries.

When the assistant can't confidently answer (similarity below threshold or the
LLM returns the fallback), we:
  1. log the question to output/escalated_queries.csv, and
  2. write a short draft email/ticket for HR to output/escalations/.

This is the HR-query equivalent of "flag for human review."

Can also be run standalone to inspect what's been escalated:
    python escalate.py
"""
import csv
import datetime
import os
import re

import config

ESCALATION_LOG = os.path.join(config.OUTPUT_DIR, "escalated_queries.csv")
ESCALATION_DIR = os.path.join(config.OUTPUT_DIR, "escalations")


def _slugify(text, max_len=40):
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return slug[:max_len] or "query"


def _draft_email(question, result, timestamp):
    """Build a short, template-based draft for HR (no extra LLM call needed)."""
    best = result["chunks"][0] if result.get("chunks") else None
    nearest = (
        f"{best['source']} (similarity {best['score']:.2f})"
        if best else "none found"
    )
    return f"""To: people@acme.internal
Subject: [HR Assistant] Employee question needs a human answer

Hi People team,

The HR Policy Assistant received a question it could not confidently answer
from the current policy documents, so it has been flagged for your review.

  Time asked : {timestamp}
  Question   : {question}
  Nearest doc: {nearest}

This may indicate either an employee needing a direct reply, or a gap in our
policy documentation worth addressing. Please follow up with the employee.

— Acme HR Policy Assistant (automated draft)
"""


def escalate_query(question, result):
    """Log an unanswered query and write a draft HR email. Returns draft path."""
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    os.makedirs(ESCALATION_DIR, exist_ok=True)
    timestamp = datetime.datetime.now().isoformat(timespec="seconds")

    # 1. Append to the CSV log (write header if the file is new).
    new_file = not os.path.exists(ESCALATION_LOG)
    with open(ESCALATION_LOG, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["timestamp", "question"])
        writer.writerow([timestamp, question])

    # 2. Write a draft email/ticket file.
    fname = f"{timestamp.replace(':', '-')}_{_slugify(question)}.txt"
    draft_path = os.path.join(ESCALATION_DIR, fname)
    with open(draft_path, "w", encoding="utf-8") as f:
        f.write(_draft_email(question, result, timestamp))

    return draft_path


def main():
    if not os.path.exists(ESCALATION_LOG):
        print("No escalated queries yet.")
        return
    with open(ESCALATION_LOG, "r", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    print(f"Escalated queries ({len(rows) - 1}):")
    for row in rows[1:]:
        print(f"  {row[0]}  |  {row[1]}")
    print(f"\nDraft emails are in: {ESCALATION_DIR}")


if __name__ == "__main__":
    main()
