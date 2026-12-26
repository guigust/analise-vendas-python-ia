"""Métricas de negócio compartilhadas pelo painel e pelo chat."""

from __future__ import annotations

from typing import Any

import pandas as pd

from data_pilot.data import validate_sales_columns


DELIVERED_STATUS = "entregue"
CANCELED_STATUS = "cancelado"
UNAVAILABLE_STATUS = "indisponível"


def filter_sales(
    data: pd.DataFrame,
    status: str | None = DELIVERED_STATUS,
    categoria: str | None = None,
) -> pd.DataFrame:
    """Filtra uma cópia lógica da base por status e categoria.

    ``status=None`` representa todos os status. A categoria, quando informada,
    restringe o cálculo às linhas pertencentes à categoria selecionada.
    """

    validate_sales_columns(data)
    filtered = data

    if status is not None:
        filtered = filtered.loc[filtered["status_pedido"].eq(status)]

    if categoria is not None:
        filtered = filtered.loc[filtered["categoria"].eq(categoria)]

    return filtered


def _distinct_count(data: pd.DataFrame, column: str) -> int:
    """Conta valores distintos sem contar linhas de itens repetidas."""

    return int(data[column].nunique(dropna=True))


def calculate_revenue(
    data: pd.DataFrame,
    status: str | None = DELIVERED_STATUS,
    categoria: str | None = None,
) -> dict[str, float]:
    """Calcula receita de itens, frete e receita composta."""

    filtered = filter_sales(data, status=status, categoria=categoria)
    return {
        "receita_item": float(filtered["valor_item"].fillna(0).sum()),
        "receita_frete": float(filtered["valor_frete"].fillna(0).sum()),
        "receita_total": float(
            filtered["valor_item_com_frete"].fillna(0).sum()
        ),
    }


def count_orders(
    data: pd.DataFrame,
    status: str | None = DELIVERED_STATUS,
    categoria: str | None = None,
) -> int:
    """Conta pedidos distintos no recorte selecionado."""

    return _distinct_count(filter_sales(data, status, categoria), "id_pedido")


def count_customers(
    data: pd.DataFrame,
    status: str | None = DELIVERED_STATUS,
    categoria: str | None = None,
) -> int:
    """Conta clientes distintos no recorte selecionado."""

    return _distinct_count(filter_sales(data, status, categoria), "id_cliente")


def calculate_average_ticket(
    data: pd.DataFrame,
    status: str | None = DELIVERED_STATUS,
    categoria: str | None = None,
) -> float:
    """Calcula receita composta por pedido distinto."""

    orders = count_orders(data, status=status, categoria=categoria)
    if orders == 0:
        return 0.0

    return calculate_revenue(data, status=status, categoria=categoria)[
        "receita_total"
    ] / orders


def count_unavailable_orders(
    data: pd.DataFrame,
    categoria: str | None = None,
) -> int:
    """Conta pedidos indisponíveis sem tratá-los como cancelamentos."""

    return count_orders(
        data,
        status=UNAVAILABLE_STATUS,
        categoria=categoria,
    )


def calculate_cancellation_rate(data: pd.DataFrame) -> float:
    """Calcula cancelados dividido por todos os pedidos da base.

    O denominador inclui pedidos com ``status_desconhecido``. O numerador
    inclui somente pedidos classificados como ``cancelado``.
    """

    validate_sales_columns(data)
    total_orders = _distinct_count(data, "id_pedido")
    if total_orders == 0:
        return 0.0

    canceled_orders = _distinct_count(
        data.loc[data["status_pedido"].eq(CANCELED_STATUS)],
        "id_pedido",
    )
    return canceled_orders / total_orders


def orders_by_status(data: pd.DataFrame) -> dict[str, int]:
    """Retorna a distribuição de pedidos distintos por status."""

    validate_sales_columns(data)
    grouped = data.groupby("status_pedido", dropna=False)["id_pedido"].nunique()
    return {str(status): int(total) for status, total in grouped.items()}


def monthly_revenue(
    data: pd.DataFrame,
    status: str | None = DELIVERED_STATUS,
    categoria: str | None = None,
) -> pd.DataFrame:
    """Retorna a receita composta agrupada por mês de compra."""

    filtered = filter_sales(data, status=status, categoria=categoria).copy()
    filtered["data_hora_compra"] = pd.to_datetime(
        filtered["data_hora_compra"], errors="coerce"
    )
    filtered = filtered.loc[filtered["data_hora_compra"].notna()]
    filtered["mes_compra"] = filtered["data_hora_compra"].dt.to_period("M").astype(str)

    return (
        filtered.groupby("mes_compra", as_index=False)["valor_item_com_frete"]
        .sum()
        .rename(columns={"valor_item_com_frete": "receita_total"})
        .sort_values("mes_compra", ignore_index=True)
    )


def calculate_dashboard_metrics(
    data: pd.DataFrame,
    status: str | None = DELIVERED_STATUS,
    categoria: str | None = None,
) -> dict[str, Any]:
    """Agrupa os indicadores necessários aos cards do dashboard."""

    revenue = calculate_revenue(data, status=status, categoria=categoria)
    orders = count_orders(data, status=status, categoria=categoria)
    return {
        **revenue,
        "pedidos": orders,
        "clientes": count_customers(data, status=status, categoria=categoria),
        "ticket_medio": calculate_average_ticket(
            data, status=status, categoria=categoria
        ),
        "pedidos_unavailable": count_unavailable_orders(
            data, categoria=categoria
        ),
        "taxa_cancelamento": calculate_cancellation_rate(data),
    }
