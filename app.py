
"""Ponto de entrada da aplicação Data Pilot."""

import streamlit as st

from data_pilot.ui.login import is_authenticated, render_authenticated_view, render_login


def main() -> None:
    """Exibe a tela de login ou o shell interno autenticado."""

    st.set_page_config(
        page_title="Data Pilot",
        page_icon="📊",
        layout="wide",
    )

    if is_authenticated():
        render_authenticated_view()
    else:
        render_login()


if __name__ == "__main__":
    main()
