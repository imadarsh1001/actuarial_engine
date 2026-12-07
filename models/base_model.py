"""Base portfolio KPI actuarial model."""

import numpy as np
import pandas as pd

from core.interfaces import ActuarialModel


class PortfolioKPIModel(ActuarialModel):
    """Calculate core actuarial KPIs grouped by insurance product."""

    @staticmethod
    def _safe_divide(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
        """Divide two series, returning NaN where denominator is zero."""
        return numerator.div(denominator.replace(0, np.nan))

    def calculate(self, data: pd.DataFrame) -> pd.DataFrame:
        """Aggregate financial metrics and compute frequency, severity, loss ratio, and pure premium."""
        result = data.groupby("product", as_index=False).agg(
            earned_premium=("earned_premium", "sum"),
            exposure=("earned_exposure", "sum"),
            claims=("incurred_claims", "sum"),
            claim_count=("claim_count", "sum"),
            paid_claims=("paid_claims", "sum"),
            outstanding=("outstanding", "sum"),
        )
        result["frequency"] = self._safe_divide(
            result["claim_count"], result["exposure"]
        )
        result["severity"] = self._safe_divide(
            result["claims"], result["claim_count"]
        )
        result["loss_ratio"] = self._safe_divide(
            result["claims"], result["earned_premium"]
        )
        result["pure_premium"] = self._safe_divide(
            result["claims"], result["exposure"]
        )
        return result
