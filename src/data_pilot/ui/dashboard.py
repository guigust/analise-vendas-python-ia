"""Dashboard administrativo com métricas reais da base operacional."""

from __future__ import annotations

from html import escape

import pandas as pd
import plotly.express as px
import streamlit as st

from data_pilot.data import load_sales_data
from data_pilot.metrics import (
    DELIVERED_STATUS,
    UNAVAILABLE_STATUS,
    calculate_dashboard_metrics,
    filter_sales,
    monthly_revenue,
    orders_by_status,
)


STATUS_LABELS = {
    "entregue": "Entregue",
    "cancelado": "Cancelado",
    "indisponível": "Indisponível",
    "em processamento": "Em processamento",
    "enviado": "Enviado",
    "faturado": "Faturado",
    "aprovado": "Aprovado",
    "criado": "Criado",
    "status_desconhecido": "Status desconhecido",
}

DASHBOARD_STYLES = """
<style>
    .dp-dashboard-filters,
    .dp-dashboard-panel,
    .dp-dashboard-card {
        border: 1px solid #e4e9f2;
        border-radius: 16px;
        background: #ffffff;
        box-shadow: 0 12px 32px rgba(36, 58, 102, .08);
    }

    .dp-dashboard-filters {
        padding: 18px;
        margin-bottom: 18px;
    }

    .dp-dashboard-card {
        min-height: 132px;
        padding: 18px;
    }

    .dp-dashboard-card__label {
        color: #667085;
        font-size: 12px;
        font-weight: 700;
    }

    .dp-dashboard-card__value {
        margin-top: 12px;
        color: #172033;
        font-size: clamp(20px, 2.5vw, 29px);
        font-weight: 800;
        letter-spacing: -.04em;
    }

    .dp-dashboard-card__note {
        margin-top: 8px;
        color: #667085;
        font-size: 11px;
    }

    .dp-dashboard-card--success .dp-dashboard-card__value {
        color: #159570;
    }

    .dp-dashboard-card--warning .dp-dashboard-card__value {
        color: #d88913;
    }

    .dp-dashboard-panel {
        min-height: 360px;
        padding: 20px;
    }

    .dp-dashboard-panel__title {
        margin: 0;
        color: #172033;
        font-size: 17px;
        font-weight: 700;
    }

    .dp-dashboard-panel__subtitle {
        margin: 5px 0 18px;
        color: #667085;
        font-size: 12px;
    }

    .dp-dashboard-secondary {
        margin: 18px 0;
    }
</style>
"""


@st.cache_data(show_spinner=False)
def _load_dashboard_data() -> pd.DataFrame:
    """Carrega e padroniza a base uma vez por sessão/cache do Streamlit."""

    return load_sales_data()


def _format_currency(value: float) -> str:
    """Formata valores monetários no padrão brasileiro."""

    formatted = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


def _format_compact_currency(value: float) -> str:
    """Formata valores grandes de forma compacta para cards."""

    if abs(value) >= 1_000_000:
        return f"R$ {value / 1_000_000:.1f} mi".replace(".", ",")
    if abs(value) >= 1_000:
        return f"R$ {value / 1_000:.1f} mil".replace(".", ",")
    return _format_currency(value)


def _format_number(value: int | float) -> str:
    """Formata inteiros com separador de milhares brasileiro."""

    return f"{value:,.0f}".replace(",", ".")


def _render_card(label: str, value: str, note: str, variant: str = "") -> None:
    """Renderiza um card visual do dashboard."""

    st.markdown(
        f"""
        <article class="dp-dashboard-card {escape(variant)}">
            <div class="dp-dashboard-card__label">{escape(label)}</div>
            <div class="dp-dashboard-card__value">{escape(value)}</div>
            <div class="dp-dashboard-card__note">{escape(note)}</div>
        </article>
        """,
        unsafe_allow_html=True,
    )


def _status_options(data: pd.DataFrame) -> tuple[list[str], dict[str, str | None]]:
    """Monta opções visíveis mantendo o status padrão do protótipo."""

    known = [
        DELIVERED_STATUS,
        "cancelado",
        UNAVAILABLE_STATUS,
        "em processamento",
        "status_desconhecido",
        "enviado",
        "faturado",
        "aprovado",
        "criado",
    ]
    available = set(data["status_pedido"].dropna().unique())
    ordered = [status for status in known if status in available]
    ordered.extend(sorted(available.difference(ordered)))

    labels = ["Entregue", "Todos os status"]
    values: dict[str, str | None] = {"Entregue": DELIVERED_STATUS, "Todos os status": None}
    for status in ordered:
        label = STATUS_LABELS.get(status, status)
        if label not in labels:
            labels.append(label)
            values[label] = status
    return labels, values


def _render_filters(data: pd.DataFrame) -> tuple[str | None, str | None]:
    """Renderiza os filtros do protótipo e retorna o recorte escolhido."""

    status_labels, status_values = _status_options(data)
    categories = ["Todas as categorias"] + sorted(
        str(value) for value in data["categoria"].dropna().unique()
    )

    with st.form("dashboard_filters"):
        columns = st.columns([1, 1, 1], gap="medium")
        with columns[0]:
            selected_status_label = st.selectbox(
                "Status do pedido",
                status_labels,
                index=0,
            )
        with columns[1]:
            selected_category = st.selectbox("Categoria", categories, index=0)
        with columns[2]:
            st.markdown("<div style='height: 28px'></div>", unsafe_allow_html=True)
            st.form_submit_button("Aplicar filtros", type="primary", width="stretch")

    selected_status = status_values[selected_status_label]
    selected_category_value = (
        None if selected_category == "Todas as categorias" else selected_category
    )
    return selected_status, selected_category_value


def _render_cards(metrics: dict[str, float | int]) -> None:
    """Renderiza os cards principais e os indicadores complementares."""

    primary = st.columns(4, gap="medium")
    cards = [
        (
            "Receita composta",
            _format_compact_currency(float(metrics["receita_total"])),
            "Item + frete",
            "dp-dashboard-card--success",
        ),
        (
            "Pedidos",
            _format_number(int(metrics["pedidos"])),
            "Pedidos no recorte",
            "",
        ),
        (
            "Ticket médio",
            _format_currency(float(metrics["ticket_medio"])),
            "Receita por pedido",
            "",
        ),
        (
            "Exceções",
            _format_number(int(metrics["pedidos_unavailable"])),
            "Pedidos indisponíveis",
            "dp-dashboard-card--warning",
        ),
    ]
    for column, card in zip(primary, cards, strict=True):
        with column:
            _render_card(*card)

    secondary = st.columns(3, gap="medium")
    secondary_cards = [
        ("Receita de itens", _format_compact_currency(float(metrics["receita_item"])), "Sem frete"),
        ("Receita de frete", _format_compact_currency(float(metrics["receita_frete"])), "Frete dos itens"),
        ("Clientes distintos", _format_number(int(metrics["clientes"])), "No recorte"),
    ]
    for column, card in zip(secondary, secondary_cards, strict=True):
        with column:
            _render_card(*card)


def _render_charts(
    data: pd.DataFrame,
    status: str | None,
    categoria: str | None,
) -> None:
    """Renderiza receita mensal e distribuição operacional por status."""

    chart_column, status_column = st.columns([1.7, 1], gap="medium")
    with chart_column:
        monthly = monthly_revenue(data, status=status, categoria=categoria)
        chart = px.bar(
            monthly,
            x="mes_compra",
            y="receita_total",
            labels={"mes_compra": "Mês da compra", "receita_total": "Receita composta"},
            title="Receita mensal",
        )
        chart.update_layout(
            height=300,
            margin={"l": 10, "r": 10, "t": 45, "b": 10},
            showlegend=False,
        )
        st.plotly_chart(chart, width="stretch")

    with status_column:
        status_data = filter_sales(data, status=None, categoria=categoria)
        distribution = orders_by_status(status_data)
        chart_data = pd.DataFrame(
            {
                "status": [STATUS_LABELS.get(key, key) for key in distribution],
                "pedidos": list(distribution.values()),
            }
        ).sort_values("pedidos", ascending=True)
        chart = px.bar(
            chart_data,
            x="pedidos",
            y="status",
            orientation="h",
            labels={"pedidos": "Pedidos distintos", "status": "Status"},
            title="Pedidos por status",
            color="status",
            text="pedidos",
        )
        chart.update_traces(textposition="outside", cliponaxis=False)
        chart.update_layout(
            height=300,
            margin={"l": 10, "r": 45, "t": 45, "b": 10},
            showlegend=False,
        )
        st.plotly_chart(chart, width="stretch")


def render_dashboard() -> None:
    """Renderiza o dashboard administrativo com dados e métricas reais."""

    st.markdown(DASHBOARD_STYLES, unsafe_allow_html=True)
    data = _load_dashboard_data()
    status, categoria = _render_filters(data)
    metrics = calculate_dashboard_metrics(data, status=status, categoria=categoria)
    _render_cards(metrics)
    _render_charts(data, status=status, categoria=categoria)
