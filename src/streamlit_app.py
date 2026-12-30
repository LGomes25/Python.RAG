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
            timeout=(5, 180),
        )
        response.raise_for_status()
        answer = response.json()["response"]
    except requests.ConnectTimeout:
        answer = "Não foi possível conectar à API do agente dentro do prazo."
    except requests.ReadTimeout:
        answer = (
            "O agente não respondeu em 180 segundos. Verifique a disponibilidade "
            "do Gemini e tente novamente."
        )
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "desconhecido"
        detail = None
        if exc.response is not None:
            try:
                body = exc.response.json()
            except ValueError:
                body = {}
            if isinstance(body, dict) and isinstance(body.get("detail"), str):
                detail = body["detail"]
        answer = f"Agente respondeu com HTTP {status}: {detail or 'sem detalhe.'}"
    except requests.Timeout:
        answer = "A comunicação com o agente excedeu o tempo limite."
    except requests.RequestException as exc:
        answer = f"Não foi possível acessar o agente: {exc}"

    st.session_state.messages.append({"role": "assistant", "content": answer})
    with st.chat_message("assistant"):
        st.markdown(answer)
