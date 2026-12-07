"""Vectorized claims validation and policy-level aggregation."""

import pandas as pd

from core.exceptions import DataValidationError
from validation.data_validator import DataValidator


class ClaimsProcessor:
    """Validate claims and aggregate to policy grain prior to merging."""

    REQUIRED_COLUMNS = {
        "claim_id",
        "policy_id",
        "loss_date",
        "paid_amount",
        "outstanding",
    }

    def __init__(self, valuation_date: str) -> None:
        self._valuation_date = pd.Timestamp(valuation_date)
        if pd.isna(self._valuation_date):
            raise ValueError("Invalid valuation date")

    def process(self, data: pd.DataFrame, policies: pd.DataFrame) -> pd.DataFrame:
        """Validate claims against policies and aggregate incurred amounts."""
        df = data.copy()
        DataValidator.require_columns(df, self.REQUIRED_COLUMNS)
        DataValidator.require_unique(df, "claim_id")
        df["claim_id"] = df["claim_id"].astype("string")
        df["policy_id"] = df["policy_id"].astype("string")
        DataValidator.require_non_negative(df, ["paid_amount", "outstanding"])

        df["loss_date"] = pd.to_datetime(df["loss_date"], errors="coerce")
        if df["loss_date"].isna().any():
            raise DataValidationError("Invalid claim loss dates")

        if not df["policy_id"].isin(policies["policy_id"]).all():
            raise DataValidationError("Claims contain unknown policy IDs")

        df = df.merge(
            policies[["policy_id", "start_date", "end_date"]],
            on="policy_id",
            how="left",
            validate="many_to_one",
        )

        invalid_period = (df["loss_date"] < df["start_date"]) | (
            df["loss_date"] >= df["end_date"]
        )
        if invalid_period.any():
            raise DataValidationError("Claims outside policy coverage")

        cutoff = self._valuation_date + pd.Timedelta(days=1)
        df = df.loc[df["loss_date"] < cutoff].copy()
        df["incurred_claims"] = df["paid_amount"] + df["outstanding"]

        return df.groupby("policy_id", as_index=False).agg(
            claim_count=("claim_id", "count"),
            paid_claims=("paid_amount", "sum"),
            outstanding=("outstanding", "sum"),
            incurred_claims=("incurred_claims", "sum"),
        )
