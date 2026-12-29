"""Interface web de teste do Reche-IA."""

import os

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv("AGENT_API_URL", "http://localhost:8000")
AGENT_API_KEY = os.getenv("AGENT_API_KEY")

st.set_page_config(page_title="Reche-IA", page_icon="🧁", layout="wide")
st.title("🧁 Reche-IA")
st.caption("Assistente inteligente da MiCakes")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Pergunte sobre pedidos, estoque, receitas...")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    try:
        response = requests.post(
            f"{API_URL.rstrip('/')}/chat",
            json={"message": prompt},
            headers={"X-Agent-Key": AGENT_API_KEY} if AGENT_API_KEY else {},
            timeout=120,
        )
        response.raise_for_status()
        answer = response.json()["response"]
    except requests.RequestException as exc:
        answer = f"Não foi possível acessar o agente: {exc}"

    st.session_state.messages.append({"role": "assistant", "content": answer})
    with st.chat_message("assistant"):
        st.markdown(answer)
