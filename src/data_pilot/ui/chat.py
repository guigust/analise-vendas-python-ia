"""Tela de conversa com os dados."""

from __future__ import annotations

from typing import Any

import streamlit as st

from data_pilot.chat import ChatError, ask, create_client
from data_pilot.ui.dashboard import _load_dashboard_data


CHAT_HISTORY_KEY = "chat_history"
HISTORY_LIMIT = 6


def _render_message(message: dict[str, Any]) -> None:
    """Exibe uma mensagem e, nas respostas, a origem dos números."""

    with st.chat_message(message["role"]):
        # O cifrão é escapado para que "R$" não seja interpretado como fórmula.
        st.markdown(message["content"].replace("$", r"\$"))
        if message["role"] != "assistant":
            return
        if not message["tools"]:
            st.caption("Resposta sem consulta às métricas.")
            return
        with st.expander("Consultas realizadas"):
            for tool in message["tools"]:
                st.markdown(f"`{tool.name}`")
                st.json({"argumentos": tool.arguments, "resultado": tool.result})


def render_chat() -> None:
    """Renderiza o histórico da sessão e responde a novas perguntas."""

    history = st.session_state.setdefault(CHAT_HISTORY_KEY, [])
    st.caption(
        "Exemplos: Qual foi a receita total? • Quantos pedidos foram cancelados? • "
        "Qual categoria mais vendeu?"
    )
    st.caption(
        "Sua pergunta e os resultados agregados são enviados ao OpenRouter. "
        "Não informe dados pessoais."
    )
    if history and st.button("Limpar conversa", key="chat_clear"):
        history.clear()
        st.rerun()

    for message in history:
        _render_message(message)

    question = st.chat_input("Pergunte sobre as vendas", max_chars=500)
    if not question or not question.strip():
        return

    user_message = {"role": "user", "content": question.strip()}
    _render_message(user_message)
    try:
        with st.spinner("Consultando as métricas..."):
            client, model = create_client()
            answer = ask(
                user_message["content"],
                _load_dashboard_data(),
                client,
                model,
                history[-HISTORY_LIMIT:],
            )
    except ChatError as error:
        st.error(str(error))
        return

    history.extend(
        [
            user_message,
            {"role": "assistant", "content": answer.text, "tools": answer.tools},
        ]
    )
    st.rerun()
