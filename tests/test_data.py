"""Testes do carregamento e da classificação de status da base."""

import pandas as pd
import pytest

from data_pilot.data import (
    REQUIRED_COLUMNS,
    UNKNOWN_STATUS,
    load_sales_data,
    normalize_status,
    standardize_sales_data,
    validate_sales_columns,
)


def make_sales_frame(statuses: list[object]) -> pd.DataFrame:
    """Cria uma base mínima com o contrato de colunas da aplicação."""

    data = {column: [None] * len(statuses) for column in REQUIRED_COLUMNS}
    data["id_pedido"] = [f"order-{index}" for index in range(len(statuses))]
    data["status_pedido"] = statuses
    data["data_hora_compra"] = ["2018-01-01 10:00:00"] * len(statuses)
    return pd.DataFrame(data)


def test_normalize_status_preserves_unknown_category() -> None:
    assert normalize_status("delivered") == "entregue"
    assert normalize_status("canceled") == "cancelado"
    assert normalize_status("status_futuro") == UNKNOWN_STATUS
    assert normalize_status(None) == UNKNOWN_STATUS
    assert normalize_status("  ") == UNKNOWN_STATUS


def test_standardize_sales_data_preserves_original_status_and_rows() -> None:
    data = make_sales_frame(["delivered", "status_futuro", None])

    standardized = standardize_sales_data(data)

    assert len(standardized) == len(data)
    assert standardized["status_pedido"].tolist() == [
        "entregue",
        UNKNOWN_STATUS,
        UNKNOWN_STATUS,
    ]
    assert standardized["status_pedido_original"].iloc[:2].tolist() == [
        "delivered",
        "status_futuro",
    ]
    assert pd.isna(standardized["status_pedido_original"].iloc[2])
    assert pd.api.types.is_datetime64_any_dtype(standardized["data_hora_compra"])


def test_standardize_sales_data_removes_only_identical_rows() -> None:
    data = make_sales_frame(["delivered", "delivered"])
    data["id_pedido"] = "order-0"
    data["id_item_pedido"] = [1, 2]
    repeated = pd.concat([data, data.iloc[[0]]], ignore_index=True)

    standardized = standardize_sales_data(repeated)

    assert standardized["id_item_pedido"].tolist() == [1, 2]
    assert len(repeated) == 3


def test_validate_sales_columns_rejects_incomplete_data() -> None:
    with pytest.raises(ValueError, match="id_pedido"):
        validate_sales_columns(pd.DataFrame({"status_pedido": ["delivered"]}))


def test_load_sales_data_reads_published_artifact() -> None:
    data = load_sales_data()

    assert len(data) == 113425
    assert not data.duplicated().any()
    assert "status_pedido_original" in data.columns
    assert data["status_pedido"].notna().all()
    assert pd.api.types.is_datetime64_any_dtype(data["data_hora_compra"])
