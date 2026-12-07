"""Schema and business-rule validators for actuarial datasets."""

import numpy as np
import pandas as pd

from core.exceptions import DataValidationError


class DataValidator:
    """Stateless validation helpers that fail fast on bad financial data."""

    @staticmethod
    def require_columns(df: pd.DataFrame, columns: set[str]) -> None:
        """Ensure all required columns are present in the DataFrame."""
        missing = columns - set(df.columns)
        if missing:
            raise DataValidationError(f"Missing columns: {sorted(missing)}")

    @staticmethod
    def require_unique(df: pd.DataFrame, column: str) -> None:
        """Ensure a key column contains no missing, blank, or duplicate values."""
        series = df[column]
        if series.isna().any() or (series.astype("string").str.strip() == "").any():
            raise DataValidationError(f"Missing values in {column}")
        if series.duplicated().any():
            raise DataValidationError(f"Duplicate values in {column}")

    @staticmethod
    def require_non_negative(df: pd.DataFrame, columns: list[str]) -> None:
        """Coerce numeric columns and reject NaN, infinite, or negative values."""
        for column in columns:
            values = pd.to_numeric(df[column], errors="coerce")
            invalid = values.isna() | ~np.isfinite(values) | (values < 0)
            if invalid.any():
                raise DataValidationError(f"Invalid values in {column}")
            df[column] = values
