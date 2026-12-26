
"""Tela e estado do login simulado do protótipo."""

from __future__ import annotations

from typing import Any

import streamlit as st

from data_pilot.auth.mock_auth import authenticate
from data_pilot.auth.permissions import get_permissions


SESSION_USER_KEY = "authenticated_user"

LOGIN_STYLES = """
<style>
    :root {
        --dp-bg-dark: #13203a;
        --dp-primary: #315efb;
        --dp-primary-dark: #2448c7;
        --dp-muted: #667085;
        --dp-line: #e4e9f2;
        --dp-warning-bg: #fff8e8;
        --dp-warning-text: #855b14;
    }

    .stApp {
        background: linear-gradient(135deg, var(--dp-bg-dark), var(--dp-primary));
    }

    .block-container {
        max-width: 440px;
        padding-top: 10vh;
        padding-bottom: 10vh;
    }

    div[data-testid="stForm"] {
        padding: 32px;
        border: 0;
        border-radius: 20px;
        background: #fff;
        box-shadow: 0 24px 60px rgba(8, 20, 55, .25);
    }

    .dp-login-brand {
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 12px;
    }

    .dp-brand-mark {
        display: grid;
        width: 42px;
        height: 42px;
        place-items: center;
        border-radius: 12px;
        color: #fff;
        background: var(--dp-primary);
        font-weight: 800;
    }

    .dp-login-title {
        margin: 0;
        color: #172033;
        font-size: 25px;
        letter-spacing: -.04em;
    }

    .dp-login-subtitle,
    .dp-login-description {
        color: var(--dp-muted);
        font-size: 13px;
        line-height: 1.5;
    }

    .dp-login-description {
        margin: 0 0 22px;
    }

    div[data-testid="stForm"] label {
        color: var(--dp-muted);
        font-size: 12px;
        font-weight: 700;
    }

    div[data-testid="stForm"] input {
        border-color: var(--dp-line);
        border-radius: 9px;
    }

    div[data-testid="stForm"] button[kind="primaryFormSubmit"] {
        width: 100%;
        border-radius: 9px;
        background: var(--dp-primary);
        font-weight: 700;
    }

    .dp-mock-note {
        margin-top: 18px;
        padding: 12px;
        border-radius: 10px;
        color: var(--dp-warning-text);
        background: var(--dp-warning-bg);
        font-size: 11px;
        line-height: 1.45;
    }

    @media (max-width: 520px) {
        .block-container {
            padding: 24px 16px;
        }

        div[data-testid="stForm"] {
            padding: 24px;
        }
    }
</style>
"""


def is_authenticated() -> bool:
    """Informa se existe um usuário autenticado na sessão atual."""

    return st.session_state.get(SESSION_USER_KEY) is not None


def get_authenticated_user() -> dict[str, Any] | None:
    """Obtém o usuário autenticado na sessão atual."""

    user = st.session_state.get(SESSION_USER_KEY)
    return user if isinstance(user, dict) else None


def logout() -> None:
    """Encerra a sessão simulada do usuário."""

    st.session_state.pop(SESSION_USER_KEY, None)


def render_login() -> None:
    """Renderiza o formulário de login e processa suas credenciais."""

    st.markdown(LOGIN_STYLES, unsafe_allow_html=True)

    with st.form("login_form"):
        st.markdown(
            """
            <div class="dp-login-brand">
                <div class="dp-brand-mark">DP</div>
                <div>
                    <h1 class="dp-login-title">Data Pilot</h1>
                    <div class="dp-login-subtitle">Área de análise de vendas</div>
                </div>
            </div>
            <p class="dp-login-description">
                Protótipo de autenticação e controle de acesso.
                Nenhuma credencial real é utilizada nesta tela.
            </p>
            """,
            unsafe_allow_html=True,
        )
        username = st.text_input(
            "Usuário",
            autocomplete="username",
        )
        password = st.text_input(
            "Senha",
            type="password",
            autocomplete="current-password",
        )
        submitted = st.form_submit_button("Entrar no protótipo", type="primary")

        st.markdown(
            """
            <div class="dp-mock-note">
                <strong>Ambiente de protótipo:</strong>
                os perfis simulam permissões de navegação. A segurança real
                será definida somente na implementação do backend.
            </div>
            """,
            unsafe_allow_html=True,
        )

    if not submitted:
        return

    if not username.strip() or not password:
        st.error("Informe o usuário e a senha.")
        return

    user = authenticate(username, password)
    if user is None:
        st.error("Usuário ou senha inválidos.")
        return

    st.session_state[SESSION_USER_KEY] = user
    st.rerun()


def render_authenticated_view() -> None:
    """Renderiza somente a confirmação de acesso até a próxima etapa."""

    user = get_authenticated_user()
    if user is None:
        return

    st.title("Data Pilot")
    st.success(f"Login realizado. Bem-vindo(a), {user.get('name', user['username'])}!")
    st.write(f"Perfil: **{user.get('profile', 'não informado')}**")
    st.write("Permissões do perfil:")
    st.write(", ".join(get_permissions(user)) or "Nenhuma permissão cadastrada.")

    if st.button("Sair"):
        logout()
        st.rerun()
