"""Tests for schema and business-rule validation."""

import numpy as np
import pandas as pd
import pytest

from core.exceptions import DataValidationError
from validation.data_validator import DataValidator


def test_missing_columns_rejected() -> None:
    df = pd.DataFrame({"policy_id": ["P001"]})
    with pytest.raises(DataValidationError, match="Missing columns"):
        DataValidator.require_columns(df, {"policy_id", "product"})


def test_duplicate_policy_rejected() -> None:
    df = pd.DataFrame({"policy_id": ["P001", "P001"]})
    with pytest.raises(DataValidationError, match="Duplicate values"):
        DataValidator.require_unique(df, "policy_id")


def test_missing_key_rejected() -> None:
    df = pd.DataFrame({"policy_id": ["P001", None]})
    with pytest.raises(DataValidationError, match="Missing values"):
        DataValidator.require_unique(df, "policy_id")


@pytest.mark.parametrize("blank_id", ["", "   "])
def test_blank_key_rejected(blank_id: str) -> None:
    df = pd.DataFrame({"policy_id": ["P001", blank_id]})
    with pytest.raises(DataValidationError, match="Missing values"):
        DataValidator.require_unique(df, "policy_id")


@pytest.mark.parametrize("bad_value", [-100, "invalid", np.inf, None])
def test_non_negative_rejects_invalid_values(bad_value: object) -> None:
    df = pd.DataFrame({"written_premium": [1000, bad_value]})
    with pytest.raises(DataValidationError, match="Invalid values"):
        DataValidator.require_non_negative(df, ["written_premium"])
