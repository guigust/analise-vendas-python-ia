
"""Operações de permissão para o usuário autenticado."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def get_permissions(user: Mapping[str, Any] | None) -> list[str]:
    """Retorna as permissões do usuário sem expor a estrutura original."""

    if user is None:
        return []

    permissions = user.get("permissions", [])
    if not isinstance(permissions, list):
        return []

    return [permission for permission in permissions if isinstance(permission, str)]


def has_permission(user: Mapping[str, Any] | None, permission: str) -> bool:
    """Indica se o usuário possui uma permissão específica."""

    return permission in get_permissions(user)
