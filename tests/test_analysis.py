"""Testes da análise cruzada com visualizações sempre presentes."""

from pathlib import Path

from streamlit.testing.v1 import AppTest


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
