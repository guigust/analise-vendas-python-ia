"""Testes do resumo enviado e da interpretação da análise cruzada."""

import json
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from data_pilot import interpretation
from data_pilot.chat import ChatError
from data_pilot.data import load_sales_data
from data_pilot.metrics import (
    ANALYSIS_DIMENSIONS,
    ANALYSIS_METRICS,
    TOTAL_ROW_OPTION,
    build_analysis_matrix,
    filter_analysis_data,
)


@pytest.fixture(scope="module")
def sales() -> pd.DataFrame:
    return load_sales_data()


def summarize(data, rows, columns, metric, selections=None):
    matrix = build_analysis_matrix(data, rows, columns, metric)
    return interpretation.summarize_analysis(data, matrix, metric, selections or {})


def test_summary_values_match_known_metrics(sales) -> None:
    selections = {"Status": ["entregue"]}
    delivered = filter_analysis_data(sales, selections)
    summary = summarize(delivered, "Categoria", TOTAL_ROW_OPTION, "Receita composta", selections)

    assert summary["valor_geral_do_recorte"] == "R$ 15.419.773,75"
    assert summary["filtros"] == selections
    totals = delivered.groupby("categoria")["valor_item_com_frete"].sum()
    leader = summary["destaques"]["maiores_linhas"][0]
    assert leader["Categoria"] == totals.idxmax()
    assert leader["valor"] == interpretation.format_currency(totals.max())
    assert leader["participacao_no_valor_geral"] == interpretation.format_percentage(
        totals.max() / totals.sum()
    )


def test_large_tables_are_reduced_with_notice(sales) -> None:
    summary = summarize(sales, "Categoria", "Status", "Pedidos distintos")
    assert len(summary["tabela"]) == interpretation.MAX_ROWS
    assert any("15 maiores de 74 linhas" in note for note in summary["observacoes"])
    assert "participacao_no_valor_geral" not in summary["destaques"]["maiores_linhas"][0]
    assert summary["valor_geral_do_recorte"] == "99.441"

    summary = summarize(sales, "Mês", "Categoria", "Itens")
    months = list(summary["tabela"])
    assert months == sorted(months) and len(months) == sales["data_hora_compra"].dt.to_period("M").nunique()
    assert all(len(row) == interpretation.MAX_COLUMNS + 1 for row in summary["tabela"].values())
    assert any("10 de 74 colunas" in note for note in summary["observacoes"])


def test_hours_follow_numeric_order(sales) -> None:
    summary = summarize(sales, "Hora da compra", TOTAL_ROW_OPTION, "Itens")
    assert list(summary["tabela"]) == [str(hour) for hour in range(24)]


@pytest.mark.parametrize("rows", ANALYSIS_DIMENSIONS)
def test_every_screen_combination_can_be_sent_without_identifiers(sales, rows) -> None:
    sample = sales.iloc[:3000]
    identifiers = [str(sample[name].dropna().iloc[0]) for name in ("id_pedido", "id_cliente")]
    for columns in ("Status", "Categoria", "Ano", TOTAL_ROW_OPTION):
        if columns == rows:
            continue
        for metric in ANALYSIS_METRICS:
            sent = json.dumps(summarize(sample, rows, columns, metric))
            assert not any(value in sent for value in identifiers)


def test_interpretation_sends_only_the_summary() -> None:
    requests = []

    def create(**request):
        requests.append(request)
        message = SimpleNamespace(content=answers.pop(0))
        return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason="stop")])

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    answers = [" Leitura ", None]
    assert interpretation.interpret_analysis({"metrica": "Itens"}, client, "modelo") == "Leitura"
    assert json.loads(requests[0]["messages"][1]["content"]) == {"metrica": "Itens"}
    assert "tools" not in requests[0]
    with pytest.raises(ChatError, match="vazia"):
        interpretation.interpret_analysis({}, client, "modelo")


def open_analysis(username: str) -> AppTest:
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py").run(timeout=180)
    app.text_input[0].input(username)
    app.text_input[1].input("demo123")
    app.button[0].click().run(timeout=180)
    return app.button(key="internal_nav_analysis").click().run(timeout=180)


def test_button_is_hidden_without_chat_permission() -> None:
    app = open_analysis("analista")
    assert not app.exception
    assert len(app.dataframe) == 1
    assert "Interpretar com IA" not in [button.label for button in app.button]


def test_admin_reads_interpretation_until_analysis_changes(monkeypatch) -> None:
    from data_pilot.ui import analysis

    monkeypatch.setattr(analysis, "create_client", lambda: (None, "modelo"))
    monkeypatch.setattr(
        analysis, "interpret_analysis",
        lambda summary, client, model: f"Leitura R$ de {summary['metrica']}",
    )
    app = open_analysis("admin")
    app.button(key="analysis_interpret").click().run(timeout=180)
    assert not app.exception
    assert r"Leitura R\$ de Pedidos distintos" in [item.value for item in app.markdown]

    app.selectbox[2].set_value("Itens")
    next(b for b in app.button if b.label == "Gerar análise").click().run(timeout=180)
    assert not app.exception
    assert not any("Leitura" in item.value for item in app.markdown)

    def fail(*args):
        raise ChatError("Limite de uso do modelo atingido.")

    monkeypatch.setattr(analysis, "interpret_analysis", fail)
    app.button(key="analysis_interpret").click().run(timeout=180)
    assert "Limite de uso" in app.error[0].value
