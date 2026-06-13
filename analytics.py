"""Phase 2B — Query analytics & policy-gap report.

Two responsibilities:
  1. log_query(...) — called by main.py to record every question asked, to
     output/query_log.csv (timestamp, question, answered_y/n, score, source).
  2. `python analytics.py` — reads the log, uses the Groq LLM to categorize each
     question into a topic, and writes output/analytics_report.md summarizing
     the most-asked categories, top questions, and unanswered topics (a proxy
     for policy documentation gaps HR should address).
"""
import csv
import datetime
import os
from collections import Counter

import config

QUERY_LOG = os.path.join(config.OUTPUT_DIR, "query_log.csv")
REPORT_PATH = os.path.join(config.OUTPUT_DIR, "analytics_report.md")

CATEGORIES = ["Leave", "WFH", "Compensation", "Onboarding", "Conduct", "Other"]


def log_query(question, result, answered):
    """Append one query record to the analytics log."""
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    timestamp = datetime.datetime.now().isoformat(timespec="seconds")
    source = result["sources"][0] if result.get("sources") else ""

    new_file = not os.path.exists(QUERY_LOG)
    with open(QUERY_LOG, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(
                ["timestamp", "question", "answered", "top_score", "source"]
            )
        writer.writerow([
            timestamp,
            question,
            "y" if answered else "n",
            f"{result['top_score']:.3f}",
            source,
        ])


def _categorize(questions):
    """Use the Groq LLM to assign each question a topic. Falls back to 'Other'."""
    if not questions:
        return []
    try:
        from groq import Groq
        client = Groq(api_key=os.environ["GROQ_API_KEY"])
        numbered = "\n".join(f"{i+1}. {q}" for i, q in enumerate(questions))
        prompt = (
            "Categorize each HR question into exactly one of these topics: "
            f"{', '.join(CATEGORIES)}.\n"
            "Reply with one line per question in the form '<number>: <Topic>'.\n\n"
            f"{numbered}"
        )
        resp = client.chat.completions.create(
            model=config.GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
        )
        text = resp.choices[0].message.content
        # Parse "<n>: <Topic>" lines back into a list aligned with questions.
        result = ["Other"] * len(questions)
        for line in text.splitlines():
            if ":" in line:
                num, _, topic = line.partition(":")
                num = "".join(ch for ch in num if ch.isdigit())
                topic = topic.strip()
                if num.isdigit():
                    idx = int(num) - 1
                    if 0 <= idx < len(questions):
                        match = next(
                            (c for c in CATEGORIES if c.lower() in topic.lower()),
                            "Other",
                        )
                        result[idx] = match
        return result
    except Exception as e:
        print(f"[warn] LLM categorization unavailable ({e}); using 'Other'.")
        return ["Other"] * len(questions)


def _read_log():
    if not os.path.exists(QUERY_LOG):
        return []
    with open(QUERY_LOG, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def generate_report():
    rows = _read_log()
    if not rows:
        print(f"No queries logged yet ({QUERY_LOG} is empty). "
              "Run main.py and ask a few questions first.")
        return

    questions = [r["question"] for r in rows]
    categories = _categorize(questions)

    total = len(rows)
    answered = sum(1 for r in rows if r["answered"] == "y")
    unanswered = total - answered

    cat_counts = Counter(categories)
    question_counts = Counter(questions)
    unanswered_cats = Counter(
        cat for cat, r in zip(categories, rows) if r["answered"] == "n"
    )

    lines = []
    lines.append("# HR Assistant — Query Analytics Report")
    lines.append("")
    lines.append(f"_Generated: {datetime.datetime.now():%Y-%m-%d %H:%M}_")
    lines.append("")
    lines.append("## Summary")
    lines.append(f"- Total questions asked: **{total}**")
    lines.append(f"- Answered from policy docs: **{answered}** "
                 f"({answered / total * 100:.0f}%)")
    lines.append(f"- Unanswered / escalated: **{unanswered}** "
                 f"({unanswered / total * 100:.0f}%)")
    lines.append("")
    lines.append("## Most-asked categories")
    lines.append("| Category | Questions |")
    lines.append("|----------|-----------|")
    for cat, n in cat_counts.most_common():
        lines.append(f"| {cat} | {n} |")
    lines.append("")
    lines.append("## Most-asked questions")
    lines.append("| Count | Question |")
    lines.append("|-------|----------|")
    for q, n in question_counts.most_common(10):
        lines.append(f"| {n} | {q} |")
    lines.append("")
    lines.append("## Unanswered topics (potential policy gaps)")
    if unanswered_cats:
        lines.append("These categories had questions the assistant could not "
                     "answer — candidates for new or expanded policy docs:")
        lines.append("")
        for cat, n in unanswered_cats.most_common():
            lines.append(f"- **{cat}**: {n} unanswered")
        lines.append("")
        lines.append("Unanswered questions:")
        for r in rows:
            if r["answered"] == "n":
                lines.append(f"- {r['question']}")
    else:
        lines.append("None — every logged question was answered from the docs.")
    lines.append("")

    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"Report written to {REPORT_PATH} ({total} queries analyzed).")


if __name__ == "__main__":
    generate_report()
