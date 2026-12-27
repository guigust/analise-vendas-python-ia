"""Testes das métricas de negócio compartilhadas."""

import pandas as pd

from data_pilot.data import REQUIRED_COLUMNS, standardize_sales_data
from data_pilot.metrics import (
    calculate_average_ticket,
    calculate_cancellation_rate,
    calculate_dashboard_metrics,
    calculate_revenue,
    count_customers,
    count_orders,
    count_unavailable_orders,
    monthly_revenue,
    orders_by_status,
    rank_categories,
)


def sales_fixture() -> pd.DataFrame:
    """Retorna linhas com itens repetidos e status distintos."""

    rows = [
        ("A", "c1", "delivered", "Casa", 10.0, 2.0, "2024-01-10"),
        ("A", "c1", "delivered", "Casa", 5.0, 1.0, "2024-01-10"),
        ("B", "c2", "canceled", "Casa", 20.0, 3.0, "2024-02-10"),
        ("C", "c3", "unavailable", "Tech", 30.0, 4.0, "2024-02-10"),
        ("D", "c4", "status_futuro", "Tech", 40.0, 5.0, "2024-03-10"),
    ]
    data = {column: [None] * len(rows) for column in REQUIRED_COLUMNS}
    data.update(
        {
            "id_pedido": [row[0] for row in rows],
            "id_cliente": [row[1] for row in rows],
            "status_pedido": [row[2] for row in rows],
            "categoria": [row[3] for row in rows],
            "valor_item": [row[4] for row in rows],
            "valor_frete": [row[5] for row in rows],
            "valor_item_com_frete": [row[4] + row[5] for row in rows],
            "data_hora_compra": [row[6] for row in rows],
        }
    )
    return standardize_sales_data(pd.DataFrame(data))


def test_revenue_orders_customers_and_ticket_use_distinct_orders() -> None:
    data = sales_fixture()

    revenue = calculate_revenue(data)

    assert revenue == {
        "receita_item": 15.0,
        "receita_frete": 3.0,
        "receita_total": 18.0,
    }
    assert count_orders(data) == 1
    assert count_customers(data) == 1
    assert calculate_average_ticket(data) == 18.0


def test_category_filter_is_applied_before_revenue_and_counts() -> None:
    data = sales_fixture()

    assert count_orders(data, status=None, categoria="Tech") == 2
    assert calculate_revenue(data, status=None, categoria="Tech")["receita_total"] == 79.0


def test_multiple_statuses_and_categories_limit_revenue_and_distinct_orders() -> None:
    data = sales_fixture()

    metrics = calculate_dashboard_metrics(
        data, status=["entregue", "indisponível"], categoria=["Casa", "Tech"]
    )

    assert metrics["receita_total"] == 52.0
    assert metrics["pedidos"] == 2
    assert metrics["clientes"] == 2
    assert metrics["ticket_medio"] == 26.0
    assert count_unavailable_orders(data, categoria=["Casa"]) == 0
    assert monthly_revenue(data, status=["entregue", "indisponível"])["receita_total"].tolist() == [18.0, 34.0]

def test_exceptions_respect_both_status_and_category_filters() -> None:
    data = sales_fixture()

    assert calculate_dashboard_metrics(
        data, status=["entregue", "cancelado", "status_desconhecido"]
    )["pedidos_unavailable"] == 0
    assert calculate_dashboard_metrics(data, status=None, categoria=["Casa"])["pedidos_unavailable"] == 0
    assert calculate_dashboard_metrics(data, status=None, categoria=["Tech"])["pedidos_unavailable"] == 1
    assert calculate_dashboard_metrics(
        data, status=["indisponível"], categoria=["Casa"]
    )["pedidos_unavailable"] == 0

def test_cancellation_rate_uses_all_orders_and_only_canceled_numerator() -> None:
    data = sales_fixture()

    assert calculate_cancellation_rate(data) == 1 / 4


def test_unknown_status_is_kept_in_status_distribution() -> None:
    data = sales_fixture()

    distribution = orders_by_status(data)

    assert distribution["status_desconhecido"] == 1
    assert distribution["cancelado"] == 1
    assert count_unavailable_orders(data) == 1


def test_monthly_revenue_returns_sorted_months_for_selected_status() -> None:
    data = sales_fixture()

    result = monthly_revenue(data, status=None)

    assert result["mes_compra"].tolist() == ["2024-01", "2024-02", "2024-03"]
    assert result["receita_total"].tolist() == [18.0, 57.0, 45.0]


def test_monthly_revenue_matches_selected_filters_even_with_missing_dates() -> None:
    data = sales_fixture()
    data.loc[3, "data_hora_compra"] = pd.NaT

    selected = monthly_revenue(data, status=["indisponível", "entregue"], categoria=["Tech"])

    assert selected["mes_compra"].tolist() == ["Sem data"]
    assert selected["receita_total"].sum() == calculate_revenue(
        data, status=["indisponível", "entregue"], categoria=["Tech"]
    )["receita_total"]


def test_dashboard_metrics_bundle_uses_the_same_contract() -> None:
    data = sales_fixture()

    metrics = calculate_dashboard_metrics(data)

    assert metrics["pedidos"] == 1
    assert metrics["clientes"] == 1
    assert metrics["pedidos_unavailable"] == 0
    assert metrics["taxa_cancelamento"] == 1 / 4


def test_analysis_matrix_shares_real_counts_and_distinct_row_totals() -> None:
    from data_pilot.metrics import build_analysis_matrix

    data = sales_fixture()
    data.loc[1, "categoria"] = "Tech"
    matrix = build_analysis_matrix(data, "Status", "Categoria", "Pedidos distintos")

    assert matrix.loc["entregue", "Casa"] == 1
    assert matrix.loc["entregue", "Tech"] == 1
    assert matrix.loc["entregue", "Total"] == 1
    assert matrix.loc["indisponível", "Tech"] == 1


def test_analysis_matrix_default_matches_category_status_contract() -> None:
    from data_pilot.metrics import build_analysis_matrix

    matrix = build_analysis_matrix(sales_fixture(), "Categoria", "Status", "Pedidos distintos")

    assert matrix.loc["Casa", "entregue"] == 1
    assert matrix.loc["Casa", "cancelado"] == 1
    assert matrix.loc["Casa", "Total"] == 2
    assert matrix.loc["Tech", "indisponível"] == 1


def test_analysis_matrix_revenue_ticket_and_missing_categories() -> None:
    from data_pilot.metrics import build_analysis_matrix

    data = sales_fixture()
    data.loc[1, "categoria"] = "Tech"
    data.loc[2, "categoria"] = None
    ticket = build_analysis_matrix(data, "Status", "Categoria", "Ticket médio")
    revenue = build_analysis_matrix(data, "Categoria", "Status", "Receita composta")

    assert ticket.loc["entregue", "Total"] == 18.0
    assert ticket.loc["entregue", "Casa"] == 12.0
    assert revenue.loc["Sem categoria", "cancelado"] == 23.0
    assert revenue.loc["Tech", "entregue"] == 6.0


def test_analysis_matrix_without_column_keeps_single_total() -> None:
    from data_pilot.metrics import build_analysis_matrix

    result = build_analysis_matrix(sales_fixture(), "Ano", "Total da linha", "Pedidos distintos")

    assert result.columns.tolist() == ["Total"]
    assert result.loc["2024", "Total"] == 4

def test_detailed_analysis_filters_values_before_recalculating_totals() -> None:
    from data_pilot.metrics import build_analysis_matrix, filter_analysis_data

    data = sales_fixture()
    data.loc[1, "categoria"] = "Tech"
    selected = filter_analysis_data(data, {"Categoria": ["Tech"], "Status": ["entregue"]})
    matrix = build_analysis_matrix(selected, "Status", "Categoria", "Pedidos distintos")

    assert selected["id_pedido"].tolist() == ["A"]
    assert matrix.loc["entregue", "Tech"] == 1
    assert matrix.loc["entregue", "Total"] == 1
    assert matrix.index.tolist() == ["entregue"]

def test_detailed_analysis_supports_time_and_missing_values() -> None:
    from data_pilot.metrics import analysis_dimension_values, filter_analysis_data

    data = sales_fixture()
    data.loc[3, "data_hora_compra"] = pd.NaT
    data.loc[3, "categoria"] = None
    assert "Sem categoria" in analysis_dimension_values(data, "Categoria")
    assert "Sem informação" in analysis_dimension_values(data, "Mês")
    selected = filter_analysis_data(data, {
        "Categoria": ["Sem categoria"], "Mês": ["Sem informação"],
        "Ano": ["Sem informação"], "Hora da compra": ["Sem informação"],
    })
    assert selected["id_pedido"].tolist() == ["C"]
    assert filter_analysis_data(data, {"Status": []}).empty

def test_detailed_analysis_multiple_values_compose_with_time_filters() -> None:
    from data_pilot.metrics import build_analysis_matrix, filter_analysis_data

    data = sales_fixture()
    selected = filter_analysis_data(data, {
        "Categoria": ["Casa", "Tech"],
        "Status": ["entregue", "cancelado"],
        "Mês": ["2024-01", "2024-02"],
        "Ano": ["2024"],
        "Hora da compra": ["0"],
    })
    matrix = build_analysis_matrix(selected, "Categoria", "Status", "Pedidos distintos")

    assert selected["id_pedido"].tolist() == ["A", "A", "B"]
    assert matrix.loc["Casa", "Total"] == 2
    assert matrix.loc["Casa", "entregue"] == 1
    assert matrix.loc["Casa", "cancelado"] == 1


def test_category_ranking_separates_missing_and_small_categories(monkeypatch) -> None:
    data = sales_fixture()
    data["id_item_pedido"] = 1
    assert rank_categories(data, "itens")["valor"].tolist() == [2]
    assert rank_categories(data, "taxa_cancelamento").empty

    monkeypatch.setattr("data_pilot.metrics.MIN_ORDERS_FOR_RATE", 2)
    rates = rank_categories(data, "taxa_cancelamento").set_index("categoria")
    assert rates["valor"].to_dict() == {"Casa": 0.5, "Tech": 0.0}

    data["categoria"] = data["categoria"].replace("Tech", "não informada")
    assert rank_categories(data, "pedidos", status=None)["categoria"].tolist() == ["Casa"]
