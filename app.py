
"""Ponto de entrada do protótipo Data Pilot."""

import streamlit as st

from data_pilot.ui.login import is_authenticated, render_authenticated_view, render_login


def main() -> None:
    """Exibe a tela de login ou a confirmação da sessão autenticada."""

    st.set_page_config(page_title="Data Pilot — Login", page_icon="📊")

    if is_authenticated():
        render_authenticated_view()
    else:
        render_login()


if __name__ == "__main__":
    main()
