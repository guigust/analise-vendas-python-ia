"""Testes da análise cruzada com visualizações sempre presentes."""
from base64 import b64decode
from pathlib import Path

import numpy as np

from plotly.io import from_json
from streamlit.testing.v1 import AppTest

from data_pilot.metrics import build_analysis_matrix, filter_analysis_data
from data_pilot.ui.dashboard import _load_dashboard_data


def _open_analysis() -> AppTest:
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(app_path).run(timeout=60)
    app.text_input[0].input("admin")
    app.text_input[1].input("demo123")
    app.button[0].click().run(timeout=60)
    next(button for button in app.button if button.label == "Análise cruzada").click().run(timeout=60)
    return app


def test_analysis_preserves_matrix_and_heatmap_side_by_side() -> None:
    app = _open_analysis()

    assert not app.exception
    assert [widget.label for widget in app.selectbox] == [
        "Linhas", "Colunas", "Métrica", "Visualização adicional"
    ]
    assert len(app.dataframe) == 1
    assert len(app.get("plotly_chart")) == 1
    assert not any("Análise cruzada:</strong> escolha dimensões" in widget.value for widget in app.markdown)
    assert any('class="dp-analysis-cards"' in widget.value for widget in app.markdown)
    assert any("Pedidos por categoria e status" in widget.value for widget in app.markdown)
    assert any("Intensidade da métrica" in widget.value for widget in app.markdown)


def test_analysis_extra_chart_does_not_replace_matrix_or_heatmap() -> None:
    app = _open_analysis()
    app.selectbox[3].set_value("Barras empilhadas")
    next(button for button in app.button if button.label == "Gerar análise").click().run(timeout=60)

    assert not app.exception
    assert len(app.dataframe) == 1
    assert len(app.get("plotly_chart")) == 2


def test_detailed_analysis_filters_matrix_and_keeps_simple_mode() -> None:
    app = _open_analysis()
    app.radio[0].set_value("Detalhada").run(timeout=60)
    assert {widget.label for widget in app.multiselect} == {
        "Categoria", "Status", "Mês", "Ano", "Hora da compra"
    }
    category = "cama mesa banho"
    assert category in next(widget for widget in app.multiselect if widget.label == "Categoria").proto.options
    next(widget for widget in app.multiselect if widget.label == "Categoria").set_value([category])
    next(widget for widget in app.multiselect if widget.label == "Status").set_value(["entregue"])
    next(button for button in app.button if button.label == "Gerar análise").click().run(timeout=60)

    expected = build_analysis_matrix(
        filter_analysis_data(_load_dashboard_data(), {
            "Categoria": [category], "Status": ["entregue"]
        }), "Categoria", "Status", "Pedidos distintos"
    )
    assert not app.exception
    assert len(app.dataframe) == 1
    assert app.dataframe[0].value.loc[category, "Total"] == expected.loc[category, "Total"]
    assert len(app.get("plotly_chart")) == 1
    heatmap = from_json(app.get("plotly_chart")[0].proto.spec)
    assert list(heatmap.data[0].y) == [category]
    assert list(heatmap.data[0].x) == ["Entregue"]
    assert any("Categoria: cama mesa banho" in widget.value for widget in app.markdown)

    app.radio[0].set_value("Simples").run(timeout=60)
    assert not app.multiselect
    assert len(app.dataframe) == 1
    assert len(app.dataframe[0].value) > 1


def test_detailed_analysis_empty_intersection_has_clear_state() -> None:
    app = _open_analysis()
    app.radio[0].set_value("Detalhada").run(timeout=60)
    next(widget for widget in app.multiselect if widget.label == "Categoria").set_value(["cama mesa banho"])
    next(widget for widget in app.multiselect if widget.label == "Status").set_value(["cancelado"])
    next(widget for widget in app.multiselect if widget.label == "Mês").set_value(["2016-09"])
    next(button for button in app.button if button.label == "Gerar análise").click().run(timeout=60)

    assert not app.exception
    assert any("Nenhum registro" in item.value for item in app.info)
    assert not app.dataframe
    assert not app.get("plotly_chart")


def test_categorical_extra_chart_uses_horizontal_bars_with_room_for_every_row() -> None:
    app = _open_analysis()
    app.selectbox[3].set_value("Barras empilhadas")
    next(button for button in app.button if button.label == "Gerar análise").click().run(timeout=60)

    assert not app.exception
    figure = from_json(app.get("plotly_chart")[1].proto.spec)
    matrix = app.dataframe[0].value
    assert all(trace.orientation == "h" for trace in figure.data)
    assert set().union(*(set(trace.y) for trace in figure.data)) == set(matrix.index)
    assert figure.layout.height > 360
    assert figure.layout.yaxis.autorange == "reversed"
    assert all(trace.texttemplate == "%{x:,.0f}" for trace in figure.data)
    assert list(figure.layout.yaxis.categoryarray) == matrix["Total"].sort_values(
        ascending=False, kind="mergesort"
    ).index.tolist()
    assert figure.layout.showlegend is False
    legend = next(widget.value for widget in app.markdown if 'class="dp-chart-legend"' in widget.value)
    assert all(f"background:{trace.marker.color}" in legend for trace in figure.data)
    assert not any(str(trace.marker.color).startswith("#00000") for trace in figure.data)
    assert len(app.dataframe) == 1
    assert len(app.get("plotly_chart")) == 2


def test_temporal_extra_chart_keeps_time_on_x_with_readable_ticks() -> None:
    app = _open_analysis()
    app.selectbox[0].set_value("Mês")
    app.selectbox[3].set_value("Linha")
    next(button for button in app.button if button.label == "Gerar análise").click().run(timeout=60)

    assert not app.exception
    figure = from_json(app.get("plotly_chart")[1].proto.spec)
    assert figure.layout.xaxis.tickangle == -45
    assert figure.layout.xaxis.automargin
    assert set().union(*(set(trace.x) for trace in figure.data)) == set(app.dataframe[0].value.index)


def test_grouped_bars_follow_detailed_category_selection_without_truncating() -> None:
    app = _open_analysis()
    app.radio[0].set_value("Detalhada").run(timeout=60)
    categories = ["cama mesa banho", "beleza saude"]
    next(widget for widget in app.multiselect if widget.label == "Categoria").set_value(categories)
    app.selectbox[3].set_value("Barras")
    next(button for button in app.button if button.label == "Gerar análise").click().run(timeout=60)

    assert not app.exception
    figure = from_json(app.get("plotly_chart")[1].proto.spec)
    assert figure.layout.barmode == "group"
    assert all(trace.orientation == "h" for trace in figure.data)
    assert set().union(*(set(trace.y) for trace in figure.data)) == set(categories)
    assert set(app.dataframe[0].value.index) == set(categories)
    assert list(figure.layout.yaxis.categoryarray) == app.dataframe[0].value["Total"].sort_values(
        ascending=False, kind="mergesort"
    ).index.tolist()


def test_total_per_row_shows_category_values_without_dummy_series() -> None:
    app = _open_analysis()
    next(widget for widget in app.selectbox if widget.label == "Colunas").set_value("Total da linha")
    next(widget for widget in app.selectbox if widget.label == "Métrica").set_value("Receita composta")
    next(widget for widget in app.selectbox if widget.label == "Visualização adicional").set_value("Barras")
    next(button for button in app.button if button.label == "Gerar análise").click().run(timeout=60)

    assert not app.exception
    assert "Total da linha" in next(
        widget.value for widget in app.markdown if 'class="dp-analysis-cards"' in widget.value
    )
    matrix = app.dataframe[0].value
    assert matrix.columns.tolist() == ["Total"]
    figure = from_json(app.get("plotly_chart")[1].proto.spec)
    assert len(figure.data) == 1
    assert figure.data[0].orientation == "h"
    assert set(figure.data[0].y) == set(matrix.index)
    numeric_values = np.frombuffer(
        b64decode(figure.data[0].x["bdata"]), dtype=figure.data[0].x["dtype"]
    )
    assert dict(zip(figure.data[0].y, numeric_values)) == matrix["Total"].to_dict()
    assert list(figure.layout.yaxis.categoryarray) == matrix["Total"].sort_values(
        ascending=False, kind="mergesort"
    ).index.tolist()
    assert figure.data[0].texttemplate == "%{x:,.2f}"
    assert "Receita composta" in figure.data[0].hovertemplate
    assert "Sem coluna" not in figure.to_json()
    assert "Total da linha" not in figure.to_json()


def test_total_per_row_line_uses_metric_not_a_fake_series() -> None:
    app = _open_analysis()
    next(widget for widget in app.selectbox if widget.label == "Linhas").set_value("Mês")
    next(widget for widget in app.selectbox if widget.label == "Colunas").set_value("Total da linha")
    next(widget for widget in app.selectbox if widget.label == "Visualização adicional").set_value("Linha")
    next(button for button in app.button if button.label == "Gerar análise").click().run(timeout=60)

    assert not app.exception
    figure = from_json(app.get("plotly_chart")[1].proto.spec)
    assert len(figure.data) == 1
    assert figure.layout.showlegend is False
    assert "Pedidos distintos" in figure.data[0].hovertemplate
    assert set(figure.data[0].x) == set(app.dataframe[0].value.index)
    assert "Sem coluna" not in figure.to_json()
    assert "Total da linha" not in figure.to_json()


def test_total_per_row_percentage_is_share_of_displayed_values() -> None:
    app = _open_analysis()
    next(widget for widget in app.selectbox if widget.label == "Colunas").set_value("Total da linha")
    next(widget for widget in app.selectbox if widget.label == "Métrica").set_value("Receita composta")
    next(widget for widget in app.selectbox if widget.label == "Visualização adicional").set_value("Barras")
    next(button for button in app.button if button.label == "Gerar análise").click().run(timeout=60)
    next(widget for widget in app.radio if widget.label == "Valores no gráfico adicional").set_value(
        "Percentual"
    ).run(timeout=60)

    assert not app.exception
    matrix = app.dataframe[0].value
    figure = from_json(app.get("plotly_chart")[1].proto.spec)
    trace = figure.data[0]
    displayed = np.frombuffer(b64decode(trace.x["bdata"]), dtype=trace.x["dtype"])
    expected = matrix["Total"].loc[list(trace.y)] / matrix["Total"].sum() * 100
    np.testing.assert_allclose(displayed, expected.to_numpy())
    np.testing.assert_allclose(displayed.sum(), 100)
    assert trace.texttemplate == "%{x:.1f}%"
    assert figure.layout.xaxis.range[1] >= displayed.max() * 1.3
    assert "Valor absoluto" in trace.hovertemplate
    assert figure.layout.xaxis.title.text == "Participação (%)"
    assert matrix["Total"].sum() != 100


def test_stacked_percentage_uses_all_plotted_cells_not_row_totals() -> None:
    app = _open_analysis()
    next(widget for widget in app.selectbox if widget.label == "Visualização adicional").set_value(
        "Barras empilhadas"
    )
    next(button for button in app.button if button.label == "Gerar análise").click().run(timeout=60)
    next(widget for widget in app.radio if widget.label == "Valores no gráfico adicional").set_value(
        "Percentual"
    ).run(timeout=60)

    assert not app.exception
    matrix = app.dataframe[0].value
    figure = from_json(app.get("plotly_chart")[1].proto.spec)
    cells = matrix.drop(columns="Total")
    denominator = cells.to_numpy().sum()
    percentages = []
    for trace in figure.data:
        values = np.frombuffer(b64decode(trace.x["bdata"]), dtype=trace.x["dtype"])
        np.testing.assert_allclose(values, cells.loc[list(trace.y), trace.name] / denominator * 100)
        percentages.extend(values)
        assert "Valor absoluto" in trace.hovertemplate
    np.testing.assert_allclose(sum(percentages), 100)
    assert figure.layout.xaxis.title.text == "Participação (%)"
    assert list(figure.layout.yaxis.categoryarray) == matrix["Total"].sort_values(
        ascending=False, kind="mergesort"
    ).index.tolist()


def test_ticket_average_cannot_be_switched_to_percentage() -> None:
    app = _open_analysis()
    next(widget for widget in app.selectbox if widget.label == "Métrica").set_value("Ticket médio")
    next(widget for widget in app.selectbox if widget.label == "Visualização adicional").set_value(
        "Barras"
    )
    next(button for button in app.button if button.label == "Gerar análise").click().run(timeout=60)

    assert not app.exception
    mode = next(widget for widget in app.radio if widget.label == "Valores no gráfico adicional")
    assert mode.options == ["Valor absoluto"]
    assert any("Ticket médio é uma média" in widget.value for widget in app.caption)
    figure = from_json(app.get("plotly_chart")[1].proto.spec)
    assert figure.layout.xaxis.title.text == "Ticket médio"


def test_temporal_line_percentage_preserves_absolute_hover() -> None:
    app = _open_analysis()
    next(widget for widget in app.selectbox if widget.label == "Linhas").set_value("Mês")
    next(widget for widget in app.selectbox if widget.label == "Colunas").set_value("Total da linha")
    next(widget for widget in app.selectbox if widget.label == "Visualização adicional").set_value(
        "Linha"
    )
    next(button for button in app.button if button.label == "Gerar análise").click().run(timeout=60)
    next(widget for widget in app.radio if widget.label == "Valores no gráfico adicional").set_value(
        "Percentual"
    ).run(timeout=60)

    assert not app.exception
    figure = from_json(app.get("plotly_chart")[1].proto.spec)
    assert len(figure.data) == 1
    trace = figure.data[0]
    percentages = np.frombuffer(b64decode(trace.y["bdata"]), dtype=trace.y["dtype"])
    np.testing.assert_allclose(percentages.sum(), 100)
    assert figure.layout.yaxis.title.text == "Participação (%)"
    assert "Valor absoluto" in trace.hovertemplate


def test_switching_to_ticket_average_resets_percentage_mode() -> None:
    app = _open_analysis()
    next(widget for widget in app.selectbox if widget.label == "Visualização adicional").set_value(
        "Barras"
    )
    next(button for button in app.button if button.label == "Gerar análise").click().run(timeout=60)
    next(widget for widget in app.radio if widget.label == "Valores no gráfico adicional").set_value(
        "Percentual"
    ).run(timeout=60)
    next(widget for widget in app.selectbox if widget.label == "Métrica").set_value("Ticket médio")
    next(button for button in app.button if button.label == "Gerar análise").click().run(timeout=60)

    assert not app.exception
    mode = next(widget for widget in app.radio if widget.label == "Valores no gráfico adicional")
    assert mode.options == ["Valor absoluto"]
    assert mode.value == "Valor absoluto"
    figure = from_json(app.get("plotly_chart")[1].proto.spec)
    assert figure.layout.xaxis.title.text == "Ticket médio"
