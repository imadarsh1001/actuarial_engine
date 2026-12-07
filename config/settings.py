"""Centralized logging and immutable pipeline configuration."""

from dataclasses import dataclass
import logging
from pathlib import Path

import pandas as pd


def configure_logging(level: int = logging.INFO) -> None:
    """Configure root logging format and level for the actuarial engine."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def get_logger(name: str = "actuarial_engine") -> logging.Logger:
    """Return a module logger after ensuring logging is configured."""
    if not logging.getLogger().handlers:
        configure_logging()
    return logging.getLogger(name)


@dataclass(frozen=True)
class PipelineConfig:
    """Immutable configuration for a single actuarial pipeline run."""

    valuation_date: str
    output_path: Path = Path("reports/actuarial_report.csv")

    def __post_init__(self) -> None:
        date = pd.Timestamp(self.valuation_date)
        if pd.isna(date):
            raise ValueError("Invalid valuation date")
