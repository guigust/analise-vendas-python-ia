"""Testes da tela de conversa com o serviço externo simulado."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from data_pilot import chat


@pytest.fixture
def app(monkeypatch) -> AppTest:
    monkeypatch.setattr(chat, "load_dotenv", lambda path: None)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py").run(timeout=60)
    app.text_input[0].input("admin")
    app.text_input[1].input("demo123")
    app.button[0].click().run(timeout=60)
    return app.button(key="internal_nav_chat").click().run(timeout=60)


def test_missing_key_shows_guidance_without_storing_question(app) -> None:
    app.chat_input[0].set_value("Qual a receita?").run(timeout=60)

    assert not app.exception
    assert "OPENROUTER_API_KEY" in app.error[0].value
    assert app.session_state["chat_history"] == []


def test_answer_is_shown_with_its_source_and_cleared_on_logout(app, monkeypatch) -> None:
    from data_pilot.ui import chat as chat_ui

    received = []

    def fake_ask(question, data, client, model, history):
        received.append([item["content"] for item in history])
        result = chat.execute_tool(data, "consultar_receita", {})
        return chat.ChatAnswer(
            f"A receita foi {result['receita_total']}.",
            [chat.ToolExecution("consultar_receita", {}, result)],
        )

    monkeypatch.setattr(chat_ui, "create_client", lambda: (None, "modelo"))
    monkeypatch.setattr(chat_ui, "ask", fake_ask)
    app.chat_input[0].set_value("Qual a receita?").run(timeout=60)

    assert not app.exception
    assert [message.name for message in app.chat_message] == ["user", "assistant"]
    assert app.chat_message[1].markdown[0].value == r"A receita foi R\$ 15.419.773,75."
    assert "15.419.773,75" in app.json[0].value
    app.chat_input[0].set_value("E agora?").run(timeout=60)
    assert received == [[], ["Qual a receita?", "A receita foi R$ 15.419.773,75."]]

    app.button(key="internal_logout").click().run(timeout=60)
    assert "chat_history" not in app.session_state
