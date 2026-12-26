
"""Autenticação simulada para o protótipo didático do Data Pilot."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_USERS_PATH = PROJECT_ROOT / "data" / "mock_users.json"


def load_users(path: Path | str = DEFAULT_USERS_PATH) -> list[dict[str, Any]]:
    """Carrega a lista de usuários fictícios do protótipo."""

    users_path = Path(path)
    payload = json.loads(users_path.read_text(encoding="utf-8"))
    users = payload.get("users")

    if not isinstance(users, list):
        raise ValueError("O arquivo de usuários deve conter uma lista em 'users'.")

    return [user for user in users if isinstance(user, dict)]


def authenticate(username: str, password: str) -> dict[str, Any] | None:
    """Retorna o usuário ativo quando as credenciais simuladas são válidas."""

    normalized_username = username.strip()

    for user in load_users():
        if (
            user.get("active") is True
            and user.get("username") == normalized_username
            and user.get("password") == password
        ):
            return user.copy()

    return None
