"""Technical pricing actuarial model."""

import pandas as pd

from core.interfaces import ActuarialModel
from models.base_model import PortfolioKPIModel


class TechnicalPricingModel(ActuarialModel):
    """Project pure premium with inflation, expense, and profit loadings."""

    def __init__(
        self,
        inflation: float = 0.08,
        expense_ratio: float = 0.20,
        profit_margin: float = 0.05,
    ) -> None:
        if inflation <= -1:
            raise ValueError("Invalid inflation")
        if expense_ratio < 0 or profit_margin < 0 or expense_ratio + profit_margin >= 1:
            raise ValueError("Invalid pricing assumptions")

        self._inflation = inflation
        self._expense_ratio = expense_ratio
        self._profit_margin = profit_margin

    def calculate(self, data: pd.DataFrame) -> pd.DataFrame:
        """Calculate portfolio KPIs plus projected and technical premiums."""
        result = PortfolioKPIModel().calculate(data)
        result["projected_pure_premium"] = result["pure_premium"] * (
            1 + self._inflation
        )
        result["technical_premium"] = result["projected_pure_premium"] / (
            1 - self._expense_ratio - self._profit_margin
        )
        return result
