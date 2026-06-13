"""Phase 2E (optional) — Minimal Streamlit chat UI over qa_engine.

An alternative front-end to the CLI. Functional, no styling effort.

    pip install streamlit
    streamlit run app_streamlit.py
"""
import streamlit as st

import qa_engine
from qa_engine import FALLBACK_MESSAGE

st.set_page_config(page_title="Acme HR Policy Assistant", page_icon="📘")
st.title("📘 Acme HR Policy Assistant")
st.caption("Answers come only from official HR policy documents, with sources cited.")

if "messages" not in st.session_state:
    st.session_state.messages = []

# Replay the conversation so far.
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Ask an HR policy question..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Searching policy documents..."):
            # Pass the last couple of exchanges for follow-up context.
            history = [
                {"question": st.session_state.messages[i]["content"],
                 "answer": st.session_state.messages[i + 1]["content"]}
                for i in range(0, len(st.session_state.messages) - 1, 2)
            ][-2:]
            try:
                result = qa_engine.answer_question(prompt, history=history)
                answer = result["answer"]
                if answer.strip() != FALLBACK_MESSAGE:
                    sources = ", ".join(result["sources"])
                    confidence = round(result["top_score"] * 100)
                    answer += (f"\n\n_Source: {sources} "
                               f"(match confidence: {confidence}%)_")
            except Exception as e:
                answer = f"Error: {e}"
        st.markdown(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})
