"""End-to-end actuarial pipeline orchestration using dependency injection."""

import numpy as np
import pandas as pd

from config.settings import PipelineConfig, get_logger
from core.exceptions import DataValidationError
from core.interfaces import ActuarialModel, DataSource
from processing.claims_processor import ClaimsProcessor
from processing.policy_processor import PolicyProcessor

logger = get_logger(__name__)


class ActuarialPipeline:
    """Orchestrate ingestion, validation, processing, reconciliation, and modelling."""

    _CLAIM_COLUMNS = [
        "claim_count",
        "paid_claims",
        "outstanding",
        "incurred_claims",
    ]

    def __init__(
        self,
        policy_source: DataSource,
        claims_source: DataSource,
        model: ActuarialModel,
        config: PipelineConfig,
    ) -> None:
        self._policy_source = policy_source
        self._claims_source = claims_source
        self._model = model
        self._config = config

    def run(self) -> pd.DataFrame:
        """Execute the full actuarial processing pipeline."""
        try:
            logger.info(
                "Starting actuarial pipeline for valuation_date=%s",
                self._config.valuation_date,
            )
            policies_raw = self._policy_source.load()
            claims_raw = self._claims_source.load()

            policies = PolicyProcessor(self._config.valuation_date).process(
                policies_raw
            )
            claims = ClaimsProcessor(self._config.valuation_date).process(
                claims_raw, policies
            )

            merged = policies.merge(
                claims,
                on="policy_id",
                how="left",
                validate="one_to_one",
            )
            merged[self._CLAIM_COLUMNS] = merged[self._CLAIM_COLUMNS].fillna(0)
            merged["claim_count"] = merged["claim_count"].astype("int64")

            self._reconcile(policies, claims, merged)
            result = self._model.calculate(merged)
            logger.info("Pipeline completed successfully")
            return result
        except Exception:
            logger.exception("Pipeline failed")
            raise

    @staticmethod
    def _reconcile(
        policies: pd.DataFrame,
        claims: pd.DataFrame,
        merged: pd.DataFrame,
    ) -> None:
        """Verify no premiums or claims were duplicated or dropped during merge."""
        checks = [
            (policies["earned_premium"].sum(), merged["earned_premium"].sum()),
            (claims["incurred_claims"].sum(), merged["incurred_claims"].sum()),
            (claims["claim_count"].sum(), merged["claim_count"].sum()),
        ]
        for expected, actual in checks:
            if not np.isclose(expected, actual, rtol=0, atol=0.01):
                raise DataValidationError("Financial reconciliation failed")
        logger.info("Reconciliation successful")
