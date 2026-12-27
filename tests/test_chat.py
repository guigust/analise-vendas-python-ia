"""Testes das ferramentas e do ciclo de conversa, sem acesso à rede."""

import json
from types import SimpleNamespace

import httpx
import openai
import pandas as pd
import pytest

from data_pilot import chat
from data_pilot.data import load_sales_data
from data_pilot.metrics import calculate_dashboard_metrics, monthly_revenue, orders_by_status


@pytest.fixture(scope="module")
def sales() -> pd.DataFrame:
    return load_sales_data()


def reply(content=None, calls=(), finish_reason="stop"):
    """Monta uma resposta no formato lido pelo ciclo de conversa."""

    tool_calls = [
        SimpleNamespace(id=f"call_{i}", function=SimpleNamespace(name=name, arguments=arguments))
        for i, (name, arguments) in enumerate(calls)
    ]
    message = SimpleNamespace(content=content, tool_calls=tool_calls or None)
    return SimpleNamespace(
        choices=[SimpleNamespace(message=message, finish_reason=finish_reason)]
    )


class FakeClient:
    """Cliente simulado que registra os pedidos e devolve respostas prontas."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **request):
        self.requests.append(json.loads(json.dumps(request)))
        item = self.replies.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


@pytest.mark.parametrize(
    ("arguments", "status", "category"),
    [
        ({}, "entregue", None),
        ({"status": "todos", "categoria": "Cama_Mesa_Banho"}, None, "cama mesa banho"),
        ({"status": "cancelado"}, "cancelado", None),
    ],
)
def test_tools_match_dashboard_metrics(sales, arguments, status, category) -> None:
    expected = calculate_dashboard_metrics(sales, status=status, categoria=category)

    def run(name):
        return chat.execute_tool(sales, name, arguments)

    revenue = run("consultar_receita")
    for key in ("receita_item", "receita_frete", "receita_total"):
        assert revenue[key] == chat.format_currency(expected[key])
    assert run("consultar_pedidos")["pedidos_distintos"] == expected["pedidos"]
    assert run("consultar_clientes")["clientes_distintos"] == expected["clientes"]
    assert run("consultar_ticket_medio")["ticket_medio"] == chat.format_currency(expected["ticket_medio"])
    monthly = monthly_revenue(sales, status=status, categoria=category)
    assert run("consultar_receita_mensal")["receita_total_por_mes"] == {
        month: chat.format_currency(value)
        for month, value in zip(monthly["mes_compra"], monthly["receita_total"])
    }


def test_global_tools_and_published_values(sales) -> None:
    assert chat.execute_tool(sales, "consultar_receita", {})["receita_total"] == "R$ 15.419.773,75"
    assert chat.execute_tool(sales, "consultar_taxa_cancelamento", {})["taxa_cancelamento"] == "0,63%"
    assert chat.execute_tool(sales, "consultar_pedidos_por_status", {})[
        "pedidos_por_status"
    ] == orders_by_status(sales)


def test_every_described_tool_is_executable(sales) -> None:
    names = [tool["function"]["name"] for tool in chat.TOOLS]
    assert len(names) == len(set(names)) == 8
    for name in names:
        arguments = {"criterio": "itens"} if name == chat.RANKING_TOOL else {}
        assert chat.execute_tool(sales, name, arguments)


@pytest.mark.parametrize(
    ("criterion", "first"),
    [
        ("itens", {"categoria": "cama mesa banho", "itens": 10953}),
        ("receita_item", {"categoria": "beleza saude", "receita_item": "R$ 1.233.131,72"}),
        ("preco_medio_item", {"categoria": "pcs", "preco_medio_item": "R$ 1.098,92"}),
        ("pedidos", {"categoria": "cama mesa banho", "pedidos": 9272}),
        (
            "taxa_cancelamento",
            {"categoria": "telefonia fixa", "taxa_cancelamento": "1,38%",
             "pedidos": 217, "cancelados": 3},
        ),
    ],
)
def test_category_ranking_leaders(sales, criterion, first) -> None:
    result = chat.execute_tool(
        sales, chat.RANKING_TOOL, {"criterio": criterion, "limite": 3}
    )
    assert len(result["ranking"]) == 3
    assert first.items() <= result["ranking"][0].items()
    assert result["recorte"]["status"] == (
        "todos" if criterion == "taxa_cancelamento" else "entregue"
    )


@pytest.mark.parametrize(
    ("name", "arguments", "message"),
    [
        ("apagar_base", {}, "Ferramenta inexistente"),
        ("consultar_receita", {"categoria": "foguetes"}, "Categoria inexistente"),
        ("consultar_receita", {"status": "perdido"}, "Status inexistente"),
        ("consultar_receita", {"mes": "2018-01"}, "Argumentos não aceitos"),
        ("consultar_receita", {"categoria": 7}, "deve ser texto"),
        ("consultar_taxa_cancelamento", {"categoria": "artes"}, "não aceita filtros"),
        (chat.RANKING_TOOL, {}, "Informe um critério"),
        (chat.RANKING_TOOL, {"criterio": "itens", "limite": 50}, "inteiro de 1 a 10"),
    ],
)
def test_invalid_tool_requests_are_rejected(sales, name, arguments, message) -> None:
    with pytest.raises(ValueError, match=message):
        chat.execute_tool(sales, name, arguments)


def test_ask_executes_tool_and_returns_result_to_model(sales) -> None:
    client = FakeClient(
        reply(calls=[("consultar_pedidos", "{}"), ("consultar_ticket_medio", "{}")]),
        reply("São 96.478 pedidos entregues."),
    )
    history = [{"role": "user", "content": "Olá"}, {"role": "assistant", "content": "Oi"}]

    answer = chat.ask("Quantos pedidos?", sales, client, "modelo", history)

    assert answer.text == "São 96.478 pedidos entregues."
    assert [tool.name for tool in answer.tools] == ["consultar_pedidos", "consultar_ticket_medio"]
    assert all(request["tools"] == chat.TOOLS for request in client.requests)
    sent = client.requests[1]["messages"]
    assert [item["role"] for item in sent] == [
        "system", "user", "assistant", "user", "assistant", "tool", "tool"
    ]
    assert [item["tool_call_id"] for item in sent[-2:]] == ["call_0", "call_1"]
    assert json.loads(sent[-2]["content"])["pedidos_distintos"] == 96478


def test_requests_do_not_expose_identifiers(sales) -> None:
    client = FakeClient(
        reply(calls=[(tool["function"]["name"], '{"criterio": "itens"}' if tool["function"]["name"] == chat.RANKING_TOOL else "{}") for tool in chat.TOOLS]), reply("ok")
    )
    chat.ask("Resumo", sales, client, "modelo")

    sent = json.dumps(client.requests)
    for column in ("id_pedido", "id_cliente", "id_produto", "id_vendedor"):
        assert str(sales[column].dropna().iloc[0]) not in sent


@pytest.mark.parametrize("arguments", ["{quebrado", "[1]", '{"categoria": "foguetes"}'])
def test_invalid_arguments_return_to_model_for_correction(sales, arguments) -> None:
    client = FakeClient(reply(calls=[("consultar_receita", arguments)]), reply("Não encontrei."))

    answer = chat.ask("Receita?", sales, client, "modelo")

    assert "erro" in answer.tools[0].result
    assert "erro" in json.loads(client.requests[1]["messages"][-1]["content"])


def test_tool_rounds_are_limited(sales) -> None:
    rounds = chat.MAX_TOOL_ROUNDS + 1
    client = FakeClient(*[reply(calls=[("consultar_pedidos", "{}")]) for _ in range(rounds)])

    with pytest.raises(chat.ChatError, match="não chegou"):
        chat.ask("Pedidos?", sales, client, "modelo")
    assert len(client.requests) == rounds


def _status_error(kind, code):
    request = httpx.Request("POST", chat.OPENROUTER_BASE_URL)
    return kind("falha", response=httpx.Response(code, request=request), body=None)


@pytest.mark.parametrize(
    ("failure", "message"),
    [
        (_status_error(openai.AuthenticationError, 401), "recusou a chave"),
        (_status_error(openai.RateLimitError, 429), "Limite de uso"),
        (_status_error(openai.APIStatusError, 402), "saldo"),
        (_status_error(openai.APIStatusError, 503), "código 503"),
        (openai.APITimeoutError(httpx.Request("POST", chat.OPENROUTER_BASE_URL)), "conectar"),
        (SimpleNamespace(choices=None), "não concluiu"),
        (reply(finish_reason="error"), "não concluiu"),
        (reply("  "), "vazia"),
    ],
)
def test_service_failures_have_clear_messages(sales, failure, message) -> None:
    with pytest.raises(chat.ChatError, match=message):
        chat.ask("Receita?", sales, FakeClient(failure), "modelo")


def test_client_configuration(monkeypatch) -> None:
    monkeypatch.setattr(chat, "load_dotenv", lambda path: None)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_MODEL", raising=False)
    with pytest.raises(chat.ChatError, match="não configurada"):
        chat.create_client()

    monkeypatch.setenv("OPENROUTER_API_KEY", "chave-ficticia")
    client, model = chat.create_client()
    assert str(client.base_url).startswith(chat.OPENROUTER_BASE_URL)
    assert model == "openrouter/free"
