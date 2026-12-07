"""Reserving actuarial model for IBNR and ultimate claims projection."""

import pandas as pd

from core.interfaces import ActuarialModel
from models.base_model import PortfolioKPIModel


class ReservingModel(ActuarialModel):
    """Bornhuetter-Ferguson-style reserving model computing IBNR and ultimate loss ratio."""

    def __init__(
        self,
        expected_loss_ratio: float = 0.65,
        unreported_factor: float = 0.15,
    ) -> None:
        if expected_loss_ratio < 0:
            raise ValueError("Invalid expected loss ratio")
        if not 0 <= unreported_factor <= 1:
            raise ValueError("Unreported factor must be between 0 and 1")

        self._expected_loss_ratio = expected_loss_ratio
        self._unreported_factor = unreported_factor

    def calculate(self, data: pd.DataFrame) -> pd.DataFrame:
        """Compute portfolio KPIs alongside IBNR reserves and ultimate claims."""
        result = PortfolioKPIModel().calculate(data)
        expected_claims = result["earned_premium"] * self._expected_loss_ratio
        result["ibnr_reserve"] = expected_claims * self._unreported_factor
        result["ultimate_claims"] = result["claims"] + result["ibnr_reserve"]
        result["ultimate_loss_ratio"] = PortfolioKPIModel._safe_divide(
            result["ultimate_claims"], result["earned_premium"]
        )
        return result
