import sys
from pathlib import Path

# let Python find the project's src/ folder
sys.path.append(str(Path(__file__).resolve().parents[2]))

import streamlit as st
from src.generation.answer import ask

st.set_page_config(page_title="FAST-NUCES Assistant", page_icon="🎓")
st.title("🎓 FAST-NUCES Student Assistant")
st.caption("Answers come from the Student Handbook 2026. Always verify important rules with the university.")

if "messages" not in st.session_state:
    st.session_state.messages = []

# show earlier messages
for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m.get("sources"):
            with st.expander("Sources"):
                for s in m["sources"]:
                    st.write("-", s)

question = st.chat_input("Ask about rules, exams, fees, library...")

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Searching the handbook..."):
            answer, sources = ask(question)
        st.markdown(answer)

        found = "couldn't find" not in answer.lower() and "unavailable" not in answer.lower()
        if found:
            with st.expander("Sources"):
                for s in sources:
                    st.write("-", s)

    st.session_state.messages.append(
        {"role": "assistant", "content": answer, "sources": sources if found else []}
    )