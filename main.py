"""CLI chat interface for the HR Policy Q&A Assistant.

    python main.py

Phase 1 (core): asks a question, retrieves policy context, prints a grounded
answer with the source document(s) and match confidence.

Phase 2 (optional add-ons, degrade gracefully if their modules are missing):
  - conversational memory for follow-up questions
  - analytics logging of every query
  - auto-escalation of low-confidence / unanswered queries to HR
"""
import sys

import qa_engine
from qa_engine import FALLBACK_MESSAGE

# Ensure non-ASCII characters (e.g. the em-dash in the fallback message) print
# safely on Windows consoles that default to a legacy code page.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

# --- Optional Phase 2 modules: import defensively so Phase 1 never breaks ---
# Broad catches and module-name rebinding are intentional here: if a Phase 2
# module is missing or fails to import for any reason, the core assistant must
# still run. (pylint disables document that intent.)
try:
    import analytics
except Exception:  # pylint: disable=broad-exception-caught
    analytics = None  # pylint: disable=invalid-name
try:
    import escalate
except Exception:  # pylint: disable=broad-exception-caught
    escalate = None  # pylint: disable=invalid-name

WELCOME = """
============================================================
  Acme Corp HR Policy Assistant
============================================================
Ask me anything about company policies. I answer only from
the official HR documents and cite my sources.

Try questions like:
  - How many annual leave days do I get?
  - Can I work from home, and what's the hybrid schedule?
  - When are performance bonuses paid out?

Type 'exit' to quit.
============================================================
"""


def format_response(result):
    """Build the printed answer block with sources and confidence (Phase 2C)."""
    lines = ["\n" + result["answer"]]
    is_fallback = result["answer"].strip() == FALLBACK_MESSAGE
    if not is_fallback:
        sources = ", ".join(result["sources"])
        confidence = round(result["top_score"] * 100)
        lines.append(f"\n  Source: {sources} (match confidence: {confidence}%)")
    return "\n".join(lines)


def main():
    """Run the interactive HR Q&A chat loop until the user exits."""
    print(WELCOME)
    history = []  # Phase 2D: keep last exchanges for follow-up context

    while True:
        try:
            question = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not question:
            continue
        if question.lower() in {"exit", "quit"}:
            print("Goodbye!")
            break

        try:
            result = qa_engine.answer_question(question, history=history[-2:])
        except Exception as e:  # pylint: disable=broad-exception-caught
            # Never crash the chat loop on a single bad query / API hiccup.
            print(f"\n[Error] {e}")
            continue

        print(format_response(result))

        is_fallback = result["answer"].strip() == FALLBACK_MESSAGE
        answered = (not is_fallback) and (
            result["top_score"] >= qa_engine.config.ESCALATION_THRESHOLD
        )

        # Phase 2D: remember this exchange for follow-up questions.
        history.append({"question": question, "answer": result["answer"]})

        # Phase 2B: log the query for analytics (best-effort).
        if analytics is not None:
            try:
                analytics.log_query(question, result, answered)
            except Exception:  # pylint: disable=broad-exception-caught
                pass  # analytics is best-effort; never block the answer

        # Phase 2A: escalate low-confidence / unanswered queries to HR.
        if escalate is not None and not answered:
            try:
                escalate.escalate_query(question, result)
                print("  (This question was flagged and escalated to HR.)")
            except Exception:  # pylint: disable=broad-exception-caught
                pass  # escalation is best-effort; never block the answer

    return 0


if __name__ == "__main__":
    main()
