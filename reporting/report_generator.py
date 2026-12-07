"""Atomic CSV report generator."""

from pathlib import Path

import pandas as pd

from config.settings import get_logger

logger = get_logger(__name__)


class ReportGenerator:
    """Export actuarial results safely using a temporary file swap."""

    def export(self, data: pd.DataFrame, path: Path) -> None:
        """Write DataFrame to a temporary file before replacing destination."""
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = path.with_suffix(path.suffix + ".tmp")
        try:
            data.to_csv(temporary_path, index=False)
            temporary_path.replace(path)
        finally:
            temporary_path.unlink(missing_ok=True)
        logger.info("Report exported: %s", path)
