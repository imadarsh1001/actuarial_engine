"""Data ingestion adapters implementing the DataSource interface."""

from ingestion.base import DataSource, InMemoryDataSource
from ingestion.csv_loader import CSVDataSource, ParquetDataSource
from ingestion.sql_loader import SQLDataSource

__all__ = [
    "DataSource",
    "InMemoryDataSource",
    "CSVDataSource",
    "ParquetDataSource",
    "SQLDataSource",
]
