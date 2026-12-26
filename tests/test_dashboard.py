"""Testes da jornada visual/estrutural do dashboard administrativo."""

from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_admin_dashboard_renders_filters_cards_and_charts() -> None:
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(app_path).run(timeout=60)
    app.text_input[0].input("admin")
    app.text_input[1].input("demo123")
    app.button[0].click().run(timeout=60)

    assert not app.exception
    assert [widget.label for widget in app.selectbox] == [
        "Status do pedido",
        "Categoria",
    ]
    assert "Aplicar filtros" in [widget.label for widget in app.button]
    assert len(app.get("plotly_chart")) == 2
    assert any("Receita composta" in widget.value for widget in app.markdown)
    assert any("Pedidos indisponíveis" in widget.value for widget in app.markdown)

    app.selectbox[0].select("Todos os status")
    app.button[0].click().run(timeout=60)

    assert not app.exception
    assert len(app.get("plotly_chart")) == 2
