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


def test_dashboard_metrics_bundle_uses_the_same_contract() -> None:
    data = sales_fixture()

    metrics = calculate_dashboard_metrics(data)

    assert metrics["pedidos"] == 1
    assert metrics["clientes"] == 1
    assert metrics["pedidos_unavailable"] == 1
    assert metrics["taxa_cancelamento"] == 1 / 4
