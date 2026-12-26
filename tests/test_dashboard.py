"""Testes da jornada visual/estrutural do dashboard administrativo."""

import json
from base64 import b64decode
from pathlib import Path

import numpy as np
import pytest
from plotly.io import from_json
from streamlit.testing.v1 import AppTest

from data_pilot.metrics import calculate_revenue, monthly_revenue
from data_pilot.ui.dashboard import _load_dashboard_data


def test_admin_dashboard_renders_filters_cards_and_charts() -> None:
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(app_path).run(timeout=60)
    app.text_input[0].input("admin")
    app.text_input[1].input("demo123")
    app.button[0].click().run(timeout=60)

    assert not app.exception
    assert [widget.label for widget in app.multiselect] == [
        "Status do pedido",
        "Categoria",
    ]
    assert app.multiselect[0].value == ["Entregue"]
    assert app.multiselect[1].value == ["Todas as categorias"]
    assert app.multiselect[0].proto.options[0] == "Todos os status"
    assert app.multiselect[1].proto.options[0] == "Todas as categorias"
    assert "Aplicar filtros" in [widget.label for widget in app.button]
    assert len(app.get("plotly_chart")) == 2
    assert any('class="dp-status-list"' in widget.value for widget in app.markdown)
    assert any("Receita composta" in widget.value for widget in app.markdown)
    assert any("Pedidos indisponíveis" in widget.value for widget in app.markdown)
    card_grids = [
        widget.value for widget in app.markdown
        if '<div class="dp-dashboard-cards">' in widget.value
    ]
    assert len(card_grids) == 1
    assert card_grids[0].count('<article class="dp-dashboard-card') == 7
    assert card_grids[0].count("</article><article") == 6
    assert "Clientes distintos" in card_grids[0]

    app.multiselect[0].set_value(["Todos os status", "Entregue"]).run(timeout=60)
    assert app.multiselect[0].value == ["Todos os status"]
    app.multiselect[1].set_value(["Todas as categorias", "Casa e decoração"]).run(timeout=60)
    assert app.multiselect[1].value == ["Todas as categorias"]
    app.button[0].click().run(timeout=60)

    assert not app.exception
    assert len(app.get("plotly_chart")) == 2

def test_dashboard_multiple_statuses_show_recorte_context() -> None:
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(app_path).run(timeout=60)
    app.text_input[0].input("admin")
    app.text_input[1].input("demo123")
    app.button[0].click().run(timeout=60)

    selected_statuses = [
        label for label in app.multiselect[0].proto.options
        if label not in {"Todos os status", "Indisponível"}
    ]
    app.multiselect[0].set_value(selected_statuses).run(timeout=60)
    app.button[0].click().run(timeout=60)

    assert not app.exception
    assert app.multiselect[0].value == selected_statuses
    card_html = next(
        widget.value for widget in app.markdown
        if '<div class="dp-dashboard-cards">' in widget.value
    )
    assert '<div class="dp-dashboard-card__value">0</div><div class="dp-dashboard-card__note">Pedidos indisponíveis</div>' in card_html
    status_chart = json.loads(app.get("plotly_chart")[1].proto.spec)
    assert "Indisponível" not in str(status_chart)
    status_list = next(widget.value for widget in app.markdown if 'class="dp-status-list"' in widget.value)
    assert "Indisponível" not in status_list
    categories = list(app.multiselect[1].proto.options[1:3])
    app.multiselect[1].set_value(categories).run(timeout=60)
    app.button[0].click().run(timeout=60)
    assert app.multiselect[1].value == categories
    assert app.session_state["dashboard_applied_categories"] == categories
    assert any("recorte selecionado" in widget.value for widget in app.markdown)


def test_monthly_chart_reacts_to_applied_status_and_category() -> None:
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(app_path).run(timeout=60)
    app.text_input[0].input("admin")
    app.text_input[1].input("demo123")
    app.button[0].click().run(timeout=60)

    initial = from_json(app.get("plotly_chart")[0].proto.spec)
    app.multiselect[0].set_value(["Entregue", "Cancelado"]).run(timeout=60)
    category = "cama mesa banho"
    assert category in app.multiselect[1].proto.options
    app.multiselect[1].set_value([category]).run(timeout=60)
    next(button for button in app.button if button.label == "Aplicar filtros").click().run(timeout=60)

    data = _load_dashboard_data()
    expected = monthly_revenue(
        data, status=["entregue", "cancelado"], categoria=[category]
    )
    card_revenue = calculate_revenue(
        data, status=["entregue", "cancelado"], categoria=[category]
    )["receita_total"]
    chart = from_json(app.get("plotly_chart")[0].proto.spec)
    chart_values = np.frombuffer(
        b64decode(chart.data[0].y["bdata"]), dtype=chart.data[0].y["dtype"]
    )
    initial_values = np.frombuffer(
        b64decode(initial.data[0].y["bdata"]), dtype=initial.data[0].y["dtype"]
    )
    assert not app.exception
    assert list(chart.data[0].x) == expected["mes_compra"].tolist()
    assert chart_values.tolist() == pytest.approx(expected["receita_total"].tolist())
    assert chart_values.sum() == pytest.approx(card_revenue)
    assert chart_values.sum() != pytest.approx(initial_values.sum())
