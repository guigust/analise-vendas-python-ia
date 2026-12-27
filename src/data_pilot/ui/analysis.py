"""Análise cruzada com matriz e heatmap baseados nas mesmas agregações."""

from __future__ import annotations

from html import escape
from math import log1p
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from data_pilot.auth.permissions import has_permission
from data_pilot.chat import ChatError, create_client
from data_pilot.interpretation import interpret_analysis, summarize_analysis
from data_pilot.metrics import (
    ANALYSIS_DIMENSIONS,
    ANALYSIS_METRICS,
    TOTAL_ROW_OPTION,
    analysis_dimension_values,
    build_analysis_matrix,
    filter_analysis_data,
)
from data_pilot.ui.dashboard import STATUS_LABELS, _load_dashboard_data

INTERPRETATION_KEY = "analysis_interpretation"

ANALYSIS_STYLES = """
<style>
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
    .dp-chart-legend {
        display: flex;
        flex-wrap: wrap;
        gap: 8px 16px;
        margin: 6px 0 12px;
        color: #34456c;
        font-size: 11px;
    }
    .dp-chart-legend span { display: inline-flex; align-items: center; gap: 6px; }
    .dp-chart-legend i { width: 10px; height: 10px; flex: 0 0 10px; }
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
        .st-key-analysis_extra_multi text.bartext { display: none !important; }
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


def _render_context(rows: str, columns: str, metric: str, recorte: str) -> None:
    cards = (
        ("Dimensão das linhas", rows),
        ("Dimensão das colunas", columns),
        ("Métrica", metric),
        ("Recorte", recorte),
    )
    markup = "".join(
        '<article class="dp-analysis-card">'
        f'<span>{escape(label)}</span><strong>{escape(value)}</strong></article>'
        for label, value in cards
    )
    st.markdown(f'<div class="dp-analysis-cards">{markup}</div>', unsafe_allow_html=True)

def _render_active_filters(selections: dict[str, list[str]]) -> None:
    """Explicita o recorte efetivamente usado nas visualizações."""

    labels = [
        f"{dimension}: {', '.join(values)}"
        for dimension, values in selections.items() if values
    ]
    st.markdown("**Filtros aplicados:** " + (" · ".join(labels) if labels else "Todos"))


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


def _render_extra_chart(
    matrix: pd.DataFrame, rows: str, columns: str, metric: str, visualization: str,
    display_mode: str,
) -> None:
    if visualization == "Sem gráfico adicional" or matrix.empty:
        return
    single_total = columns == TOTAL_ROW_OPTION
    values = matrix.drop(columns="Total") if matrix.shape[1] > 1 else matrix
    categorical_bars = rows in {"Categoria", "Status"} and visualization != "Linha"
    if categorical_bars:
        values = values.loc[matrix["Total"].sort_values(ascending=False, kind="mergesort").index]
    if single_total:
        long = values.reset_index().rename(columns={"Total": "valor"})
        long.columns.name = None
    else:
        long = values.rename_axis(index=rows, columns=columns).stack().rename("valor").reset_index()
    percentage = display_mode == "Percentual"
    if percentage:
        long["valor_absoluto"] = long["valor"]
        total = float(long["valor"].sum())
        long["valor"] = long["valor"] * 100 / total if total > 0 else 0.0
        if total <= 0:
            st.caption("Total exibido igual a zero: percentual mostrado como 0%.")
    st.subheader("Visualização adicional")
    value_label = "Participação (%)" if percentage else metric
    custom_data = ["valor_absoluto"] if percentage else None
    if visualization == "Linha":
        chart = px.line(long, x=rows, y="valor", color=None if single_total else columns,
                        markers=True, labels={"valor": value_label}, custom_data=custom_data)
    elif categorical_bars:
        chart = px.bar(long, x="valor", y=rows, color=None if single_total else columns,
                       orientation="h", labels={"valor": value_label}, custom_data=custom_data,
                       color_discrete_sequence=px.colors.qualitative.Plotly,
                       barmode="stack" if visualization == "Barras empilhadas" else "group")
    else:
        chart = px.bar(long, x=rows, y="valor", color=None if single_total else columns,
                       labels={"valor": value_label}, custom_data=custom_data,
                       barmode="stack" if visualization == "Barras empilhadas" else "group")
    value_axis, category_axis = ("x", "y") if categorical_bars else ("y", "x")
    absolute_format = ",.2f" if metric in {"Receita composta", "Ticket médio"} else ",.0f"
    if single_total:
        chart.update_traces(
            hovertemplate=(
                f"<b>%{{{category_axis}}}</b><br>Participação: %{{{value_axis}:.2f}}%"
                f"<br>Valor absoluto: %{{customdata[0]:,.2f}}<extra></extra>"
                if percentage else
                f"<b>%{{{category_axis}}}</b><br>{escape(metric)}: "
                f"%{{{value_axis}:,.2f}}<extra></extra>"
            ),
            showlegend=False,
        )
        if visualization != "Linha":
            chart.update_traces(
                texttemplate=(f"%{{{value_axis}:.1f}}%" if percentage
                              else f"%{{{value_axis}:{absolute_format}}}"),
                textposition="outside",
                cliponaxis=False,
            )
        chart.update_layout(showlegend=False)
    elif percentage:
        chart.update_traces(
            hovertemplate=(f"<b>%{{{category_axis}}}</b><br>{escape(columns)}: "
                           f"%{{fullData.name}}<br>Participação: %{{{value_axis}:.2f}}%"
                           f"<br>Valor absoluto: %{{customdata[0]:,.2f}}<extra></extra>"),
        )
        if visualization != "Linha":
            chart.update_traces(
                texttemplate=f"%{{{value_axis}:.1f}}%", textposition="auto",
                cliponaxis=False,
            )
            chart.update_layout(uniformtext={"minsize": 10, "mode": "hide"})
    elif visualization != "Linha":
        chart.update_traces(
            texttemplate=f"%{{{value_axis}:{absolute_format}}}", textposition="auto",
            cliponaxis=False,
        )
        chart.update_layout(uniformtext={"minsize": 10, "mode": "hide"})
    if percentage:
        if categorical_bars:
            chart.update_xaxes(ticksuffix="%")
        else:
            chart.update_yaxes(ticksuffix="%")
    if categorical_bars:
        series = long[columns].nunique() if not single_total else 1
        row_height = max(38, min(series, 8) * 16) if visualization == "Barras" else 38
        chart_height = max(360, 90 + len(values) * row_height)
        chart.update_layout(
            height=chart_height, margin={"l": 10, "r": 10, "t": 20, "b": 20},
            showlegend=False,
            yaxis={"autorange": "reversed", "automargin": True,
                   "categoryorder": "array", "categoryarray": values.index.tolist()},
            xaxis={"automargin": True},
        )
        if single_total:
            chart.update_xaxes(range=[0, max(float(long["valor"].max()) * 1.35, 1.0)])
        if len(chart.data) > 1:
            legend = "".join(
                f'<span><i style="background:{escape(str(trace.marker.color), quote=True)}"></i>'
                f'{escape(str(trace.name))}</span>' for trace in chart.data
            )
            st.markdown(f'<div class="dp-chart-legend">{legend}</div>', unsafe_allow_html=True)
        if chart_height > 520:
            st.caption(f"Gráfico com {len(values)} linhas; role para ver todos os valores. A matriz permanece completa.")
        container_key = "analysis_extra_single" if single_total else "analysis_extra_multi"
        with st.container(height=min(chart_height + 20, 520), key=container_key):
            st.plotly_chart(chart, width="stretch", key="analysis_extra_chart")
    else:
        chart.update_layout(
            height=400, margin={"l": 10, "r": 10, "t": 20, "b": 65},
            xaxis={"tickangle": -45, "automargin": True, "nticks": 12},
        )
        st.plotly_chart(chart, width="stretch", key="analysis_extra_chart")


def _render_interpretation(summary: dict[str, Any]) -> None:
    """Oferece a leitura da matriz e a descarta quando o recorte muda."""

    with st.container(border=True, key="analysis_interpretation_panel"):
        st.markdown("### Interpretação")
        st.caption(
            "Envia ao OpenRouter somente a tabela agregada desta análise. "
            "Confira o texto com os valores da matriz."
        )
        for note in summary["observacoes"]:
            st.caption(note)
        if st.button("Interpretar com IA", key="analysis_interpret", type="primary"):
            st.session_state.pop(INTERPRETATION_KEY, None)
            try:
                with st.spinner("Interpretando a análise..."):
                    client, model = create_client()
                    text = interpret_analysis(summary, client, model)
            except ChatError as error:
                st.error(str(error))
            else:
                st.session_state[INTERPRETATION_KEY] = {"summary": summary, "text": text}

        saved = st.session_state.get(INTERPRETATION_KEY)
        if saved and saved["summary"] == summary:
            # O cifrão é escapado para que "R$" não seja interpretado como fórmula.
            st.markdown(saved["text"].replace("$", r"\$"))
        with st.expander("Dados enviados"):
            st.json(summary, expanded=False)


def render_analysis() -> None:
    """Mostra análise operacional completa, sem substituir matriz pelo heatmap."""

    st.markdown(ANALYSIS_STYLES, unsafe_allow_html=True)
    data = _load_dashboard_data()
    mode = st.radio("Modo de análise", ("Simples", "Detalhada"), horizontal=True)
    with st.form("analysis_controls"):
        fields = st.columns(4, gap="small")
        with fields[0]:
            rows = st.selectbox("Linhas", ANALYSIS_DIMENSIONS)
        with fields[1]:
            columns = st.selectbox("Colunas", ("Status", "Categoria", "Ano", TOTAL_ROW_OPTION))
        with fields[2]:
            metric = st.selectbox("Métrica", ANALYSIS_METRICS)
        with fields[3]:
            visualization = st.selectbox("Visualização adicional", (
                "Sem gráfico adicional", "Barras empilhadas", "Barras", "Linha"
            ))
        selections: dict[str, list[str]] = {}
        if mode == "Detalhada":
            st.caption("Selecione valores para restringir cada dimensão. Sem seleção = Todos.")
            filter_columns = st.columns(3, gap="small")
            for index, dimension in enumerate(ANALYSIS_DIMENSIONS):
                with filter_columns[index % 3]:
                    selections[dimension] = st.multiselect(
                        dimension, analysis_dimension_values(data, dimension),
                        default=[], placeholder="Todos", key=f"analysis_filter_{index}",
                    )
        st.form_submit_button("Gerar análise")

    if rows == columns:
        st.warning("Selecione dimensões diferentes para linhas e colunas.")
        return
    if metric in {"Receita composta", "Ticket médio"}:
        st.caption(
            "Receita composta inclui item + frete no recorte. Status diferentes de "
            "Entregue não são vendas concluídas."
        )
    active_selections = {dimension: values for dimension, values in selections.items() if values}
    selected_data = filter_analysis_data(data, active_selections) if mode == "Detalhada" else data
    if mode == "Detalhada":
        _render_active_filters(selections)
    if selected_data.empty:
        st.info("Nenhum registro corresponde aos filtros selecionados.")
        return
    matrix = build_analysis_matrix(selected_data, rows, columns, metric)
    labeled = _label_dimension(matrix, rows, columns)
    _render_context(rows, columns, metric, "Filtrado" if any(selections.values()) and mode == "Detalhada" else "Todos os status")

    with st.container(key="analysis_results"):
        table_column, heatmap_column = st.columns([1.2, 1], gap="medium")
        with table_column, st.container(border=True, height=575):
            title_metric = "Pedidos" if metric == "Pedidos distintos" else metric
            title = f"{title_metric} por {rows.lower()}"
            if columns != TOTAL_ROW_OPTION:
                title += f" e {columns.lower()}"
            st.markdown(f"### {title}")
            st.caption("Matriz analítica completa; totais por linha recalculados sobre pedidos distintos.")
            st.dataframe(labeled, width="stretch", height=440)
        with heatmap_column, st.container(border=True, height=575):
            st.markdown("### Intensidade da métrica")
            st.caption("Heatmap calculado a partir das mesmas células da matriz.")
            _render_heatmap(labeled, metric)
    from data_pilot.ui.login import get_authenticated_user

    if has_permission(get_authenticated_user(), "chat"):
        _render_interpretation(
            summarize_analysis(selected_data, matrix, metric, active_selections)
        )
    if visualization != "Sem gráfico adicional":
        display_modes = (("Valor absoluto",) if metric == "Ticket médio"
                         else ("Valor absoluto", "Percentual"))
        display_mode = st.radio("Valores no gráfico adicional", display_modes,
                                horizontal=True, key="analysis_chart_value_mode")
        if metric == "Ticket médio":
            st.caption("Ticket médio é uma média; percentual dos valores exibidos não se aplica.")
        elif display_mode == "Percentual":
            st.caption("Participação na soma das células exibidas no gráfico; pedidos e clientes "
                       "podem aparecer em mais de uma categoria. A matriz mantém valores absolutos.")
        _render_extra_chart(labeled, rows, columns, metric, visualization, display_mode)
