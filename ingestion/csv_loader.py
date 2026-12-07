"""File-based data source adapters (CSV and Parquet)."""

from pathlib import Path

import pandas as pd

from config.settings import get_logger
from core.exceptions import DataLoadError
from core.interfaces import DataSource

logger = get_logger(__name__)

_ID_DTYPES = {
    "policy_id": "string",
    "claim_id": "string",
}


class CSVDataSource(DataSource):
    """Load policy or claims records from a CSV file."""

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)

    def load(self) -> pd.DataFrame:
        try:
            logger.info("Loading CSV: %s", self._path)
            return pd.read_csv(self._path, dtype=_ID_DTYPES)
        except Exception as exc:
            raise DataLoadError(f"Unable to load {self._path}") from exc


class ParquetDataSource(DataSource):
    """Load policy or claims records from a Parquet file."""

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)

    def load(self) -> pd.DataFrame:
        try:
            logger.info("Loading Parquet: %s", self._path)
            df = pd.read_parquet(self._path)
            for col, dtype in _ID_DTYPES.items():
                if col in df.columns:
                    df[col] = df[col].astype(dtype)
            return df
        except Exception as exc:
            raise DataLoadError(f"Unable to load {self._path}") from exc
