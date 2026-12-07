"""SQL database adapter implementing the DataSource interface."""

from collections.abc import Mapping
from typing import Any

import pandas as pd

from config.settings import get_logger
from core.exceptions import DataLoadError
from core.interfaces import DataSource

logger = get_logger(__name__)


class SQLDataSource(DataSource):
    """Load policy or claims records using a SQL query and DB connection."""

    def __init__(
        self,
        query: str,
        connection: Any,
        params: Mapping[str, Any] | tuple[Any, ...] | None = None,
    ) -> None:
        self._query = query
        self._connection = connection
        self._params = params

    def load(self) -> pd.DataFrame:
        try:
            logger.info("Executing SQL query for data ingestion")
            df = pd.read_sql_query(
                self._query,
                self._connection,
                params=self._params,
            )
            for col in ("policy_id", "claim_id"):
                if col in df.columns:
                    df[col] = df[col].astype("string")
            return df
        except Exception as exc:
            raise DataLoadError("Unable to load data from SQL source") from exc
