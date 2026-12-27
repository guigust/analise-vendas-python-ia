"""Leitura, validação e padronização da base operacional do Data Pilot."""

from __future__ import annotations

from pathlib import Path
from typing import Final

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SALES_PATH = PROJECT_ROOT / "data" / "processed" / "sales_clean.csv"
UNKNOWN_STATUS: Final = "status_desconhecido"

REQUIRED_COLUMNS: Final = frozenset(
    {
        "id_pedido",
        "id_item_pedido",
        "id_cliente",
        "status_pedido",
        "data_hora_compra",
        "dia_compra",
        "mes_compra",
        "ano_compra",
        "hora_compra",
        "id_produto",
        "categoria",
        "id_vendedor",
        "valor_item",
        "valor_frete",
        "valor_item_com_frete",
        "quantidade_derivada_pedido",
        "possui_item",
    }
)

STATUS_LABELS: Final = {
    "delivered": "entregue",
    "entregue": "entregue",
    "canceled": "cancelado",
    "cancelado": "cancelado",
    "unavailable": "indisponível",
    "indisponível": "indisponível",
    "shipped": "enviado",
    "enviado": "enviado",
    "invoiced": "faturado",
    "faturado": "faturado",
    "processing": "em processamento",
    "em processamento": "em processamento",
    "approved": "aprovado",
    "aprovado": "aprovado",
    "created": "criado",
    "criado": "criado",
}


def validate_sales_columns(data: pd.DataFrame) -> None:
    """Valida a presença das colunas do contrato da base operacional."""

    missing = sorted(REQUIRED_COLUMNS.difference(data.columns))
    if missing:
        raise ValueError(f"Colunas obrigatórias ausentes: {missing}")


def normalize_status(value: object) -> str:
    """Converte um status conhecido para o rótulo do produto.

    Valores nulos, vazios ou fora do mapeamento recebem
    ``status_desconhecido`` e não são convertidos em cancelamento.
    """

    if pd.isna(value):
        return UNKNOWN_STATUS

    normalized = str(value).strip().casefold()
    if not normalized:
        return UNKNOWN_STATUS

    return STATUS_LABELS.get(normalized, UNKNOWN_STATUS)


def standardize_sales_data(data: pd.DataFrame) -> pd.DataFrame:
    """Valida, remove linhas repetidas e padroniza uma cópia da base.

    Somente linhas idênticas em todas as colunas são removidas; itens
    diferentes do mesmo pedido são preservados.

    A coluna ``status_pedido_original`` preserva o valor recebido no arquivo
    de entrada. A coluna ``status_pedido`` passa a conter somente os rótulos
    reconhecidos ou ``status_desconhecido``.
    """

    validate_sales_columns(data)
    standardized = data.drop_duplicates(ignore_index=True)
    standardized["status_pedido_original"] = standardized["status_pedido"]
    standardized["status_pedido"] = standardized["status_pedido"].map(
        normalize_status
    )
    standardized["data_hora_compra"] = pd.to_datetime(
        standardized["data_hora_compra"], errors="coerce"
    )
    return standardized


def load_sales_data(path: Path | str = DEFAULT_SALES_PATH) -> pd.DataFrame:
    """Lê a base operacional e aplica a padronização do contrato."""

    sales_path = Path(path)
    if not sales_path.is_file():
        raise FileNotFoundError(f"Base de vendas não encontrada: {sales_path}")

    data = pd.read_csv(sales_path, sep=";", decimal=",")
    return standardize_sales_data(data)
