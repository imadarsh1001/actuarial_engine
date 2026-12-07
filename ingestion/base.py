"""Base ingestion classes and in-memory adapter for testing."""

import pandas as pd

from core.interfaces import DataSource


class InMemoryDataSource(DataSource):
    """In-memory DataFrame data source for unit and integration tests."""

    def __init__(self, data: pd.DataFrame) -> None:
        self._data = data.copy()

    def load(self) -> pd.DataFrame:
        return self._data.copy()
