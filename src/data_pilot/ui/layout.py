"""Shell interno e navegação da aplicação Data Pilot."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import streamlit as st

from data_pilot.auth.permissions import has_permission


INTERNAL_PAGE_KEY = "internal_page"

NAVIGATION_ITEMS = (
    (
        "dashboard",
        "Dashboard",
        "Visão geral das vendas",
        "Painel inicial para acompanhar pedidos, valores e status.",
    ),
    (
        "analysis",
        "Análise cruzada",
        "Análise cruzada",
        "Cruze dimensões, métricas e visualizações para investigar os dados.",
    ),
    (
        "chat",
        "Conversa com os dados",
        "Conversa com os dados",
        "Perguntas em linguagem natural sobre as métricas calculadas.",
    ),
)

PROFILE_DESCRIPTIONS = {
    "admin": "Acesso completo ao sistema",
    "analyst": "Dashboard e análise cruzada",
    "viewer": "Somente visualização do dashboard",
}

INTERNAL_STYLES = """
<style>
    :root {
        --dp-bg: #f4f7fb;
        --dp-surface: #ffffff;
        --dp-text: #172033;
        --dp-muted: #667085;
        --dp-line: #e4e9f2;
        --dp-primary: #315efb;
        --dp-primary-dark: #2448c7;
        --dp-sidebar: #13203a;
        --dp-sidebar-text: #c8d3f2;
        --dp-success-bg: #e7f8f1;
        --dp-success-text: #137656;
    }

    .stApp {
        background: var(--dp-bg);
        color: var(--dp-text);
    }

    section[data-testid="stSidebar"] {
        background: var(--dp-sidebar);
    }

    section[data-testid="stSidebar"] * {
        color: var(--dp-sidebar-text);
    }

    section[data-testid="stSidebar"] .stButton > button {
        border: 0;
        border-radius: 10px;
        color: var(--dp-sidebar-text);
        background: transparent;
        text-align: left;
    }

    section[data-testid="stSidebar"] .stButton > button:hover,
    section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
        color: #ffffff;
        background: rgba(92, 123, 255, .24);
    }

    section[data-testid="stSidebar"] .stButton > button[kind="secondary"] {
        color: var(--dp-sidebar-text);
        background: transparent;
    }

    .dp-shell-brand {
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 8px 10px 18px;
    }

    .dp-shell-mark {
        display: grid;
        width: 42px;
        height: 42px;
        place-items: center;
        border-radius: 12px;
        color: #ffffff;
        background: var(--dp-primary);
        font-weight: 800;
    }

    .dp-shell-brand strong {
        display: block;
        color: #ffffff;
        font-size: 17px;
    }

    .dp-shell-brand small {
        color: #aebbe0;
        font-size: 11px;
    }

    .dp-sidebar-heading {
        margin: 12px 10px 6px;
        color: #aebbe0;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: .08em;
        text-transform: uppercase;
    }

    .dp-sidebar-profile {
        margin-top: 24px;
        padding: 12px;
        border: 1px solid rgba(255, 255, 255, .12);
        border-radius: 11px;
        background: rgba(255, 255, 255, .08);
        color: #dbe3ff;
        font-size: 12px;
    }

    .dp-sidebar-profile strong {
        display: block;
        color: #ffffff;
    }

    .dp-shell-topbar {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        gap: 20px;
        margin-bottom: 24px;
    }

    .dp-eyebrow {
        margin: 0 0 6px;
        color: var(--dp-primary);
        font-size: 12px;
        font-weight: 800;
        letter-spacing: .08em;
        text-transform: uppercase;
    }

    .dp-shell-title {
        margin: 0;
        color: var(--dp-text);
        font-size: clamp(25px, 3vw, 34px);
        letter-spacing: -.04em;
    }

    .dp-shell-subtitle {
        margin: 8px 0 0;
        color: var(--dp-muted);
    }

    .dp-status-pill {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 9px 12px;
        border-radius: 999px;
        color: var(--dp-success-text);
        background: var(--dp-success-bg);
        font-size: 12px;
        font-weight: 700;
        white-space: nowrap;
    }

    .dp-status-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: #16a071;
    }

    .dp-reserved-panel {
        padding: 28px;
        border: 1px solid var(--dp-line);
        border-radius: 16px;
        background: var(--dp-surface);
        box-shadow: 0 12px 32px rgba(36, 58, 102, .08);
    }

    .dp-reserved-panel h2 {
        margin: 0;
        color: var(--dp-text);
        font-size: 20px;
    }

    .dp-reserved-panel p {
        margin: 10px 0 0;
        color: var(--dp-muted);
        line-height: 1.5;
    }

    @media (max-width: 680px) {
        .dp-shell-topbar {
            display: block;
        }

        .dp-status-pill {
            margin-top: 14px;
        }
    }
</style>
"""


def _allowed_navigation(user: Mapping[str, Any]) -> list[tuple[str, str, str, str]]:
    """Retorna somente as áreas permitidas para o usuário autenticado."""

    return [
        item for item in NAVIGATION_ITEMS if has_permission(user, item[0])
    ]


def _render_sidebar(user: Mapping[str, Any], allowed_items: list[tuple[str, str, str, str]]) -> None:
    """Renderiza marca, navegação, perfil e logout na sidebar."""

    from data_pilot.ui.login import logout

    current_page = st.session_state[INTERNAL_PAGE_KEY]

    with st.sidebar:
        st.markdown(
            """
            <div class="dp-shell-brand">
                <div class="dp-shell-mark">DP</div>
                <div>
                    <strong>Data Pilot</strong>
                    <small>Análise de vendas</small>
                </div>
            </div>
            <div class="dp-sidebar-heading">Navegação principal</div>
            """,
            unsafe_allow_html=True,
        )

        for page_key, label, _, _ in allowed_items:
            button_type = "primary" if page_key == current_page else "secondary"
            if st.button(
                label,
                key=f"internal_nav_{page_key}",
                type=button_type,
                width="stretch",
            ):
                st.session_state[INTERNAL_PAGE_KEY] = page_key
                st.rerun()

        profile = str(user.get("profile", ""))
        name = str(user.get("name", user.get("username", "Usuário")))
        description = PROFILE_DESCRIPTIONS.get(profile, "Acesso configurado")
        st.markdown(
            f"""
            <div class="dp-sidebar-profile">
                <strong>{name}</strong>
                <span>{description}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Sair", key="internal_logout", width="stretch"):
            logout()
            st.session_state.pop(INTERNAL_PAGE_KEY, None)
            st.rerun()


def _render_reserved_page(page: tuple[str, str, str, str]) -> None:
    """Exibe a área autorizada sem inventar métricas ou conteúdo de negócio."""

    _, _, title, subtitle = page
    st.markdown(
        f"""
        <section class="dp-reserved-panel">
            <h2>{title}</h2>
            <p>{subtitle}</p>
            <p>Esta área está reservada para a próxima etapa de implementação.</p>
        </section>
        """,
        unsafe_allow_html=True,
    )


def render_internal_shell(user: Mapping[str, Any] | None) -> None:
    """Renderiza o shell interno respeitando as permissões do usuário."""

    if user is None:
        return

    allowed_items = _allowed_navigation(user)
    if not allowed_items:
        st.error("Nenhuma área está disponível para este perfil.")
        return

    allowed_keys = {item[0] for item in allowed_items}
    current_page = st.session_state.get(INTERNAL_PAGE_KEY)
    if current_page not in allowed_keys:
        current_page = allowed_items[0][0]
        st.session_state[INTERNAL_PAGE_KEY] = current_page

    active_page = next(item for item in allowed_items if item[0] == current_page)
    st.markdown(INTERNAL_STYLES, unsafe_allow_html=True)
    _render_sidebar(user, allowed_items)

    _, _, title, subtitle = active_page
    st.markdown(
        f"""
        <header class="dp-shell-topbar">
            <div>
                <p class="dp-eyebrow">Protótipo da aplicação</p>
                <h1 class="dp-shell-title">{title}</h1>
                <p class="dp-shell-subtitle">{subtitle}</p>
            </div>
            <div class="dp-status-pill">
                <span class="dp-status-dot"></span>
                Layout em construção
            </div>
        </header>
        """,
        unsafe_allow_html=True,
    )
    if active_page[0] == "dashboard":
        from data_pilot.ui.dashboard import render_dashboard

        render_dashboard()
    elif active_page[0] == "analysis":
        from data_pilot.ui.analysis import render_analysis

        render_analysis()
    else:
        _render_reserved_page(active_page)
