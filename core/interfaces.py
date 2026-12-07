"""Abstract interfaces for data ingestion and actuarial calculation models."""

from abc import ABC, abstractmethod

import pandas as pd


class DataSource(ABC):
    """Contract for all policy and claims data loaders."""

    @abstractmethod
    def load(self) -> pd.DataFrame:
        """Load and return raw records as a DataFrame."""


class ActuarialModel(ABC):
    """Strategy interface for actuarial KPI, pricing, and reserving models."""

    @abstractmethod
    def calculate(self, data: pd.DataFrame) -> pd.DataFrame:
        """Compute actuarial metrics from merged policy and claims data."""
