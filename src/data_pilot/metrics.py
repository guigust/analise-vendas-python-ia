"""Métricas de negócio compartilhadas pelo painel e pelo chat."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import pandas as pd

from data_pilot.data import validate_sales_columns


DELIVERED_STATUS = "entregue"
CANCELED_STATUS = "cancelado"
UNAVAILABLE_STATUS = "indisponível"
FilterValue = str | Sequence[str] | None


def filter_sales(
    data: pd.DataFrame,
    status: FilterValue = DELIVERED_STATUS,
    categoria: FilterValue = None,
) -> pd.DataFrame:
    """Filtra uma cópia lógica da base por status e categoria.

    ``status=None`` representa todos os status. A categoria, quando informada,
    restringe o cálculo às linhas pertencentes à categoria selecionada.
    """

    validate_sales_columns(data)
    filtered = data

    if status is not None:
        mask = (
            filtered["status_pedido"].eq(status)
            if isinstance(status, str)
            else filtered["status_pedido"].isin(status)
        )
        filtered = filtered.loc[mask]

    if categoria is not None:
        mask = (
            filtered["categoria"].eq(categoria)
            if isinstance(categoria, str)
            else filtered["categoria"].isin(categoria)
        )
        filtered = filtered.loc[mask]

    return filtered


def _distinct_count(data: pd.DataFrame, column: str) -> int:
    """Conta valores distintos sem contar linhas de itens repetidas."""

    return int(data[column].nunique(dropna=True))


def calculate_revenue(
    data: pd.DataFrame,
    status: FilterValue = DELIVERED_STATUS,
    categoria: FilterValue = None,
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
    status: FilterValue = DELIVERED_STATUS,
    categoria: FilterValue = None,
) -> int:
    """Conta pedidos distintos no recorte selecionado."""

    return _distinct_count(filter_sales(data, status, categoria), "id_pedido")


def count_customers(
    data: pd.DataFrame,
    status: FilterValue = DELIVERED_STATUS,
    categoria: FilterValue = None,
) -> int:
    """Conta clientes distintos no recorte selecionado."""

    return _distinct_count(filter_sales(data, status, categoria), "id_cliente")


def calculate_average_ticket(
    data: pd.DataFrame,
    status: FilterValue = DELIVERED_STATUS,
    categoria: FilterValue = None,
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
    categoria: FilterValue = None,
    status: FilterValue = None,
) -> int:
    """Conta pedidos indisponíveis no recorte de status e categoria."""

    filtered = filter_sales(data, status=status, categoria=categoria)
    return _distinct_count(
        filtered.loc[filtered["status_pedido"].eq(UNAVAILABLE_STATUS)],
        "id_pedido",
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
    status: FilterValue = DELIVERED_STATUS,
    categoria: FilterValue = None,
) -> pd.DataFrame:
    """Retorna a receita composta agrupada por mês de compra."""

    filtered = filter_sales(data, status=status, categoria=categoria).copy()
    filtered["data_hora_compra"] = pd.to_datetime(
        filtered["data_hora_compra"], errors="coerce"
    )
    filtered["mes_compra"] = (
        filtered["data_hora_compra"].dt.to_period("M").astype("string").fillna("Sem data")
    )

    return (
        filtered.groupby("mes_compra", as_index=False)["valor_item_com_frete"]
        .sum()
        .rename(columns={"valor_item_com_frete": "receita_total"})
        .sort_values("mes_compra", ignore_index=True)
    )


MISSING_CATEGORY = "não informada"
MIN_ORDERS_FOR_RATE = 100
CATEGORY_RANKING_CRITERIA = (
    "itens", "receita_item", "preco_medio_item", "pedidos", "taxa_cancelamento"
)


def rank_categories(
    data: pd.DataFrame, criterion: str, status: FilterValue = DELIVERED_STATUS
) -> pd.DataFrame:
    """Ordena as categorias identificadas do maior para o menor valor.

    A taxa de cancelamento ignora ``status``, pois usa todos os pedidos da
    categoria no denominador, e exige ``MIN_ORDERS_FOR_RATE`` pedidos para que
    poucas ocorrências não liderem o resultado. Itens sem categoria informada
    ficam fora da ordenação.
    """

    if criterion not in CATEGORY_RANKING_CRITERIA:
        raise ValueError(f"Critério de ranking desconhecido: {criterion}.")

    is_rate = criterion == "taxa_cancelamento"
    selected = filter_sales(data, status=None if is_rate else status)
    selected = selected.loc[
        selected["categoria"].notna() & selected["categoria"].ne(MISSING_CATEGORY)
    ]
    grouped = selected.groupby("categoria")
    ranking = pd.DataFrame({"pedidos": grouped["id_pedido"].nunique()})
    if is_rate:
        canceled = selected.loc[selected["status_pedido"].eq(CANCELED_STATUS)]
        ranking["cancelados"] = (
            canceled.groupby("categoria")["id_pedido"].nunique()
            .reindex(ranking.index, fill_value=0)
        )
        ranking["valor"] = ranking["cancelados"] / ranking["pedidos"]
        ranking = ranking.loc[ranking["pedidos"].ge(MIN_ORDERS_FOR_RATE)]
    elif criterion == "itens":
        ranking["valor"] = grouped["id_item_pedido"].count()
    elif criterion == "receita_item":
        ranking["valor"] = grouped["valor_item"].sum()
    elif criterion == "preco_medio_item":
        ranking["valor"] = grouped["valor_item"].mean()
        ranking = ranking.dropna(subset=["valor"])
    else:
        ranking["valor"] = ranking["pedidos"]

    return ranking.reset_index().sort_values(
        ["valor", "categoria"], ascending=[False, True], ignore_index=True
    )


ANALYSIS_DIMENSIONS = ("Categoria", "Status", "Mês", "Ano", "Hora da compra")
TOTAL_ROW_OPTION = "Total da linha"
ANALYSIS_METRICS = (
    "Pedidos distintos", "Receita composta", "Itens", "Clientes distintos", "Ticket médio"
)

def _analysis_dimensions(data: pd.DataFrame) -> dict[str, pd.Series]:
    """Deriva os mesmos valores para filtros e eixos da matriz."""

    dates = pd.to_datetime(data["data_hora_compra"], errors="coerce")
    return {
        "Categoria": data["categoria"].astype("string").fillna("Sem categoria"),
        "Status": data["status_pedido"].astype("string").fillna("status_desconhecido"),
        "Mês": dates.dt.to_period("M").astype("string").fillna("Sem informação"),
        "Ano": dates.dt.year.astype("Int64").astype("string").fillna("Sem informação"),
        "Hora da compra": dates.dt.hour.astype("Int64").astype("string").fillna("Sem informação"),
    }

def analysis_dimension_values(data: pd.DataFrame, dimension: str) -> list[str]:
    """Retorna valores disponíveis para selecionar em uma dimensão."""

    validate_sales_columns(data)
    if dimension not in ANALYSIS_DIMENSIONS:
        raise ValueError("Dimensão de análise desconhecida.")
    return sorted(_analysis_dimensions(data)[dimension].unique().tolist())

def filter_analysis_data(
    data: pd.DataFrame, selections: Mapping[str, Sequence[str]]
) -> pd.DataFrame:
    """Aplica os valores selecionados às linhas antes de qualquer agregação.

    Uma dimensão ausente do mapeamento representa todos os seus valores;
    uma seleção explícita vazia não representa todos os registros.
    """

    validate_sales_columns(data)
    unknown = set(selections).difference(ANALYSIS_DIMENSIONS)
    if unknown:
        raise ValueError(f"Dimensões de análise desconhecidas: {sorted(unknown)}")
    dimensions = _analysis_dimensions(data)
    mask = pd.Series(True, index=data.index)
    for dimension, values in selections.items():
        mask &= dimensions[dimension].isin(values)
    return data.loc[mask].copy()


def _analysis_group_values(
    data: pd.DataFrame, keys: list[str], metric: str
) -> pd.Series:
    """Agrega por grupo sem multiplicar pedidos pela quantidade de itens."""

    grouped = data.groupby(keys, observed=True, sort=True)
    if metric == "Pedidos distintos":
        return grouped["id_pedido"].nunique()
    if metric == "Clientes distintos":
        return grouped["id_cliente"].nunique()
    if metric == "Itens":
        return grouped["id_item_pedido"].count()
    revenue = grouped["valor_item_com_frete"].sum()
    if metric == "Receita composta":
        return revenue
    orders = grouped["id_pedido"].nunique()
    return (revenue / orders.where(orders.ne(0))).fillna(0)


def build_analysis_matrix(
    data: pd.DataFrame, row_dimension: str, column_dimension: str, metric: str
) -> pd.DataFrame:
    """Matriz cruzada; totais de linhas são recalculados, nunca somados."""

    validate_sales_columns(data)
    if row_dimension not in ANALYSIS_DIMENSIONS or column_dimension not in (
        *ANALYSIS_DIMENSIONS, TOTAL_ROW_OPTION
    ):
        raise ValueError("Dimensão de análise desconhecida.")
    if row_dimension == column_dimension:
        raise ValueError("Selecione dimensões diferentes para linhas e colunas.")
    if metric not in ANALYSIS_METRICS:
        raise ValueError("Métrica de análise desconhecida.")
    if data.empty:
        return pd.DataFrame(columns=["Total"]).rename_axis(index=row_dimension)

    dimensions = _analysis_dimensions(data)
    prepared = data.copy()
    prepared["_analysis_row"] = dimensions[row_dimension]
    prepared["_analysis_column"] = (
        "Total" if column_dimension == TOTAL_ROW_OPTION else dimensions[column_dimension]
    )

    values = _analysis_group_values(prepared, ["_analysis_row", "_analysis_column"], metric)
    matrix = values.unstack(fill_value=0)
    totals = _analysis_group_values(prepared, ["_analysis_row"], metric)
    if column_dimension != TOTAL_ROW_OPTION:
        matrix["Total"] = totals.reindex(matrix.index).fillna(0)
    matrix.index.name = row_dimension
    matrix.columns.name = column_dimension
    return matrix


def calculate_dashboard_metrics(
    data: pd.DataFrame,
    status: FilterValue = DELIVERED_STATUS,
    categoria: FilterValue = None,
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
            data, categoria=categoria, status=status
        ),
        "taxa_cancelamento": calculate_cancellation_rate(data),
    }
