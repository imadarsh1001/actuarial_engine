"""Vectorized policy processing for earned exposure and earned premium."""

import pandas as pd

from core.exceptions import DataValidationError
from validation.data_validator import DataValidator


class PolicyProcessor:
    """Validate policy records and compute earned exposure and premium."""

    REQUIRED_COLUMNS = {
        "policy_id",
        "product",
        "start_date",
        "end_date",
        "written_premium",
    }

    def __init__(self, valuation_date: str) -> None:
        self._valuation_date = pd.Timestamp(valuation_date)
        if pd.isna(self._valuation_date):
            raise ValueError("Invalid valuation date")

    def process(self, data: pd.DataFrame) -> pd.DataFrame:
        """Validate policies and calculate earned exposure and premium."""
        df = data.copy()
        DataValidator.require_columns(df, self.REQUIRED_COLUMNS)
        DataValidator.require_unique(df, "policy_id")
        df["policy_id"] = df["policy_id"].astype("string")
        DataValidator.require_non_negative(df, ["written_premium"])

        if (
            df["product"].isna().any()
            or (df["product"].astype("string").str.strip() == "").any()
        ):
            raise DataValidationError("Missing values in product")

        for col in ("start_date", "end_date"):
            df[col] = pd.to_datetime(df[col], errors="coerce")
            if df[col].isna().any():
                raise DataValidationError(f"Invalid dates in {col}")

        policy_days = (df["end_date"] - df["start_date"]).dt.days
        if (policy_days <= 0).any():
            raise DataValidationError("Policy end_date must be after start_date")

        earned_days = (
            (self._valuation_date - df["start_date"]).dt.days + 1
        ).clip(lower=0, upper=policy_days)

        df["policy_days"] = policy_days
        df["earned_days"] = earned_days
        df["earned_exposure"] = earned_days / 365.0
        df["earned_premium"] = df["written_premium"] * (earned_days / policy_days)
        df["unearned_premium"] = df["written_premium"] - df["earned_premium"]
        return df
