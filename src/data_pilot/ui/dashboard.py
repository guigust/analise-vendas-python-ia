"""Dashboard administrativo com métricas reais da base operacional."""

from __future__ import annotations

from html import escape

import pandas as pd
import plotly.express as px
import streamlit as st

from data_pilot.data import load_sales_data
from data_pilot.metrics import (
    DELIVERED_STATUS,
    FilterValue,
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

    .dp-dashboard-cards {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        grid-auto-rows: 1fr;
        gap: 16px;
        margin-bottom: 18px;
    }

    .dp-dashboard-card {
        box-sizing: border-box;
        min-width: 0;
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
        overflow-wrap: anywhere;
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
        box-sizing: border-box;
        height: 440px;
        overflow-y: auto;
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

    .dp-status-list { display: grid; gap: 13px; }
    .dp-status-row {
        display: grid;
        grid-template-columns: 1fr auto;
        gap: 8px;
        color: #172033;
        font-size: 13px;
    }
    .dp-status-track {
        grid-column: 1 / -1;
        height: 7px;
        overflow: hidden;
        border-radius: 999px;
        background: #edf0f6;
    }
    .dp-status-fill {
        height: 100%;
        border-radius: inherit;
        background: #315efb;
    }
    .dp-status-row--cancelado .dp-status-fill { background: #d94b63; }
    .dp-status-row--indisponível .dp-status-fill { background: #d88913; }

    @media (max-width: 1100px) {
        [data-testid="stHorizontalBlock"]:has(.dp-status-list) {
            flex-direction: column;
        }
        [data-testid="stHorizontalBlock"]:has(.dp-status-list) > [data-testid="stColumn"] {
            width: 100% !important;
            flex: 1 1 auto !important;
            min-width: 0 !important;
        }
    }

    @media (max-width: 1100px) {
        .dp-dashboard-cards {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
    }

    @media (max-width: 600px) {
        .dp-dashboard-cards {
            grid-template-columns: minmax(0, 1fr);
        }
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


def _card_markup(label: str, value: str, note: str, variant: str = "") -> str:
    """Monta o HTML de um card do dashboard."""

    return (
        f'<article class="dp-dashboard-card {escape(variant)}">'
        f'<div class="dp-dashboard-card__label">{escape(label)}</div>'
        f'<div class="dp-dashboard-card__value">{escape(value)}</div>'
        f'<div class="dp-dashboard-card__note">{escape(note)}</div>'
        '</article>'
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

    labels = ["Todos os status", "Entregue"]
    values: dict[str, str | None] = {"Todos os status": None, "Entregue": DELIVERED_STATUS}
    for status in ordered:
        label = STATUS_LABELS.get(status, status)
        if label not in labels:
            labels.append(label)
            values[label] = status
    return labels, values


def _keep_all_exclusive(key: str, all_label: str) -> None:
    """Impede combinar a opção total com opções individuais."""

    if all_label in st.session_state[key]:
        st.session_state[key] = [all_label]


def _render_filters(data: pd.DataFrame) -> tuple[FilterValue, FilterValue]:
    """Renderiza os filtros do protótipo e retorna o recorte escolhido."""

    status_labels, status_values = _status_options(data)
    categories = ["Todas as categorias"] + sorted(
        str(value) for value in data["categoria"].dropna().unique()
    )

    columns = st.columns([1, 1, 1], gap="medium")
    with columns[0]:
        selected_status_labels = st.multiselect(
            "Status do pedido", status_labels, default=["Entregue"],
            key="dashboard_status_selection", select_all=False,
            on_change=_keep_all_exclusive,
            args=("dashboard_status_selection", "Todos os status"),
        )
    with columns[1]:
        selected_categories = st.multiselect(
            "Categoria", categories, default=["Todas as categorias"],
            key="dashboard_category_selection", select_all=False,
            on_change=_keep_all_exclusive,
            args=("dashboard_category_selection", "Todas as categorias"),
        )
    with columns[2]:
        st.markdown("<div style='height: 28px'></div>", unsafe_allow_html=True)
        apply_filters = st.button("Aplicar filtros", type="primary", width="stretch")

    if apply_filters:
        st.session_state["dashboard_applied_status"] = selected_status_labels
        st.session_state["dashboard_applied_categories"] = selected_categories
    applied_status = st.session_state.get("dashboard_applied_status", ["Entregue"])
    applied_categories = st.session_state.get("dashboard_applied_categories", ["Todas as categorias"])
    status_values_selected = [status_values[label] for label in applied_status]
    selected_status = (
        None if not status_values_selected or None in status_values_selected
        else status_values_selected
    )
    selected_category = (
        None if not applied_categories or "Todas as categorias" in applied_categories
        else applied_categories
    )
    return selected_status, selected_category


def _render_cards(metrics: dict[str, float | int]) -> None:
    """Renderiza os cards principais e os indicadores complementares."""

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
    cards.extend(
        [
            ("Receita de itens", _format_compact_currency(float(metrics["receita_item"])), "Sem frete", ""),
            ("Receita de frete", _format_compact_currency(float(metrics["receita_frete"])), "Frete dos itens", ""),
            ("Clientes distintos", _format_number(int(metrics["clientes"])), "No recorte", ""),
        ]
    )
    st.markdown(
        '<div class="dp-dashboard-cards">'
        + "".join(_card_markup(*card) for card in cards)
        + "</div>",
        unsafe_allow_html=True,
    )


def _render_status_list(distribution: dict[str, int]) -> None:
    """Mantém a lista operacional de status do protótipo."""

    maximum = max(distribution.values(), default=0)
    rows = []
    for status, count in sorted(distribution.items(), key=lambda item: -item[1]):
        width = 100 * count / maximum if maximum else 0
        rows.append(
            f'<div class="dp-status-row dp-status-row--{escape(status)}">'
            f'<span>{escape(STATUS_LABELS.get(status, status))}</span>'
            f'<strong>{_format_number(count)}</strong>'
            '<div class="dp-status-track">'
            f'<div class="dp-status-fill" style="width:{width:.1f}%"></div>'
            '</div></div>'
        )
    content = "".join(rows) if rows else "Nenhum pedido no recorte."
    st.markdown(
        '<article class="dp-dashboard-panel">'
        '<h2 class="dp-dashboard-panel__title">Pedidos por status</h2>'
        '<p class="dp-dashboard-panel__subtitle">Leitura operacional da base.</p>'
        f'<div class="dp-status-list">{content}</div></article>',
        unsafe_allow_html=True,
    )


def _render_charts(
    data: pd.DataFrame,
    status: FilterValue,
    categoria: FilterValue,
) -> None:
    """Renderiza receita mensal e distribuição operacional por status."""

    with st.container(key="dashboard_charts"):
        chart_column, status_column = st.columns([1.7, 1], gap="medium")
        with chart_column:
            monthly = monthly_revenue(data, status=status, categoria=categoria)
            if "Sem data" in monthly["mes_compra"].values:
                st.caption("Sem data: receita de pedidos sem data de compra, incluída no total do recorte.")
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
            with st.container(border=True, height=440):
                st.plotly_chart(chart, width="stretch")

        status_data = filter_sales(data, status=status, categoria=categoria)
        distribution = orders_by_status(status_data)
        with status_column:
            _render_status_list(distribution)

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
        title="Pedidos por status — gráfico adicional",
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
    if status is None or set(status) != {DELIVERED_STATUS}:
        st.markdown(
            "A receita composta representa os valores no recorte selecionado; "
            "status diferentes de Entregue não são vendas concluídas."
        )
    _render_cards(metrics)
    _render_charts(data, status=status, categoria=categoria)
