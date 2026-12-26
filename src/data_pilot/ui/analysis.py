"""Análise cruzada com matriz e heatmap baseados nas mesmas agregações."""

from __future__ import annotations

from html import escape
from math import log1p

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from data_pilot.metrics import ANALYSIS_DIMENSIONS, ANALYSIS_METRICS, build_analysis_matrix
from data_pilot.ui.dashboard import STATUS_LABELS, _load_dashboard_data

ANALYSIS_STYLES = """
<style>
    .dp-analysis-note {
        padding: 14px 18px;
        border: 1px solid #dbe5fb;
        border-radius: 14px;
        background: #eff4ff;
        color: #34456c;
        margin-bottom: 18px;
    }
    .dp-analysis-cards {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 16px;
        margin: 18px 0;
    }
    .dp-analysis-card {
        box-sizing: border-box;
        min-width: 0;
        min-height: 96px;
        padding: 18px;
        border: 1px solid #e4e9f2;
        border-radius: 16px;
        background: #ffffff;
        box-shadow: 0 12px 32px rgba(36, 58, 102, .08);
    }
    .dp-analysis-card span { display: block; color: #667085; font-size: 12px; }
    .dp-analysis-card strong {
        display: block;
        margin-top: 10px;
        font-size: clamp(16px, 2vw, 21px);
        color: #172033;
        overflow-wrap: anywhere;
    }
    @media (max-width: 1000px) {
        .dp-analysis-cards { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    @media (max-width: 1100px) {
        [data-testid="stHorizontalBlock"]:has([data-testid="stDataFrame"]) {
            flex-direction: column;
        }
        [data-testid="stHorizontalBlock"]:has([data-testid="stDataFrame"]) > [data-testid="stColumn"] {
            width: 100% !important;
            flex: 1 1 auto !important;
            min-width: 0 !important;
        }
        [data-testid="stForm"] [data-testid="stHorizontalBlock"] {
            flex-wrap: wrap;
        }
        [data-testid="stForm"] [data-testid="stColumn"] {
            flex: 1 1 calc(50% - 16px) !important;
            width: auto !important;
            min-width: 0 !important;
        }
    }
    @media (max-width: 600px) {
        .dp-analysis-cards { grid-template-columns: minmax(0, 1fr); }
        [data-testid="stForm"] [data-testid="stColumn"] {
            flex-basis: 100% !important;
        }
    }
</style>
"""


def _label_dimension(matrix: pd.DataFrame, rows: str, columns: str) -> pd.DataFrame:
    """Traduz status para exibição, sem alterar a matriz numérica de origem."""

    labeled = matrix.copy()
    if rows == "Status":
        labeled.index = labeled.index.map(lambda value: STATUS_LABELS.get(value, value))
    if columns == "Status":
        labeled.columns = [STATUS_LABELS.get(value, value) for value in labeled.columns]
    labeled.index.name = rows
    labeled.columns.name = columns
    return labeled


def _render_context(rows: str, columns: str, metric: str) -> None:
    cards = (
        ("Dimensão das linhas", rows),
        ("Dimensão das colunas", columns),
        ("Métrica", metric),
        ("Recorte", "Todos os status"),
    )
    markup = "".join(
        '<article class="dp-analysis-card">'
        f'<span>{escape(label)}</span><strong>{escape(value)}</strong></article>'
        for label, value in cards
    )
    st.markdown(f'<div class="dp-analysis-cards">{markup}</div>', unsafe_allow_html=True)


def _render_heatmap(matrix: pd.DataFrame, metric: str) -> None:
    # O total permanece na tabela; nas cores ocultá-lo evita que domine as células.
    cells = matrix.drop(columns="Total") if matrix.shape[1] > 1 else matrix
    if cells.empty:
        st.info("Nenhum registro para mostrar no heatmap.")
        return
    top = matrix.sort_values("Total", ascending=False).head(10).index
    cells = cells.loc[top]
    intensity = cells.map(lambda value: log1p(max(float(value), 0)))
    figure = go.Figure(go.Heatmap(
        z=intensity.to_numpy(),
        x=cells.columns.tolist(),
        y=cells.index.tolist(),
        customdata=cells.to_numpy(),
        colorscale=[[0, "#f0f3ff"], [0.5, "#9daaff"], [1, "#315efb"]],
        showscale=False,
        hovertemplate="%{y} · %{x}<br>Valor: %{customdata:,.2f}<extra></extra>",
    ))
    figure.update_layout(
        height=420,
        margin={"l": 10, "r": 8, "t": 10, "b": 70},
        xaxis={"side": "bottom", "automargin": True},
        yaxis={"autorange": "reversed", "automargin": True},
    )
    st.plotly_chart(figure, width="stretch", key="analysis_heatmap")
    if len(matrix) > len(cells):
        st.caption(f"Heatmap: {len(cells)} maiores linhas por total; matriz: todas as {len(matrix)} linhas.")
    else:
        st.caption(f"Escala de cor logarítmica; valores reais no cursor. Métrica: {metric}.")


def _render_extra_chart(matrix: pd.DataFrame, rows: str, columns: str, visualization: str) -> None:
    if visualization == "Sem gráfico adicional" or matrix.empty:
        return
    values = matrix.drop(columns="Total") if matrix.shape[1] > 1 else matrix
    long = values.rename_axis(index=rows, columns=columns).stack().rename("valor").reset_index()
    st.subheader("Visualização adicional")
    if visualization == "Linha":
        chart = px.line(long, x=rows, y="valor", color=columns, markers=True)
    else:
        chart = px.bar(long, x=rows, y="valor", color=columns,
                       barmode="stack" if visualization == "Barras empilhadas" else "group")
    chart.update_layout(height=360, margin={"l": 10, "r": 10, "t": 20, "b": 20})
    st.plotly_chart(chart, width="stretch", key="analysis_extra_chart")


def render_analysis() -> None:
    """Mostra análise operacional completa, sem substituir matriz pelo heatmap."""

    st.markdown(ANALYSIS_STYLES, unsafe_allow_html=True)
    st.markdown(
        '<div class="dp-analysis-note"><strong>Análise cruzada:</strong> escolha dimensões, '
        'métrica e um gráfico adicional para comparar os dados. A matriz e o heatmap '
        'permanecem visíveis.</div>', unsafe_allow_html=True
    )
    data = _load_dashboard_data()
    with st.form("analysis_controls"):
        fields = st.columns(4, gap="small")
        with fields[0]:
            rows = st.selectbox("Linhas", ANALYSIS_DIMENSIONS)
        with fields[1]:
            columns = st.selectbox("Colunas", ("Status", "Categoria", "Ano", "Sem coluna"))
        with fields[2]:
            metric = st.selectbox("Métrica", ANALYSIS_METRICS)
        with fields[3]:
            visualization = st.selectbox("Visualização adicional", (
                "Sem gráfico adicional", "Barras empilhadas", "Barras", "Linha"
            ))
        st.form_submit_button("Gerar análise")

    if rows == columns:
        st.warning("Selecione dimensões diferentes para linhas e colunas.")
        return
    if metric in {"Receita composta", "Ticket médio"}:
        st.caption(
            "Receita composta inclui item + frete no recorte. Status diferentes de "
            "Entregue não são vendas concluídas."
        )
    matrix = build_analysis_matrix(data, rows, columns, metric)
    labeled = _label_dimension(matrix, rows, columns)
    _render_context(rows, columns, metric)

    with st.container(key="analysis_results"):
        table_column, heatmap_column = st.columns([1.2, 1], gap="medium")
        with table_column, st.container(border=True, height=575):
            title_metric = "Pedidos" if metric == "Pedidos distintos" else metric
            st.markdown(f"### {title_metric} por {rows.lower()} e {columns.lower()}")
            st.caption("Matriz analítica completa; totais por linha recalculados sobre pedidos distintos.")
            st.dataframe(labeled, width="stretch", height=440)
        with heatmap_column, st.container(border=True, height=575):
            st.markdown("### Intensidade da métrica")
            st.caption("Heatmap calculado a partir das mesmas células da matriz.")
            _render_heatmap(labeled, metric)
    _render_extra_chart(labeled, rows, columns, visualization)
