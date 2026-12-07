"""Tests for actuarial models, data sources, and end-to-end pipeline."""

import sqlite3

import pandas as pd
import pytest

from config.settings import PipelineConfig
from ingestion.base import InMemoryDataSource
from ingestion.sql_loader import SQLDataSource
from models.base_model import PortfolioKPIModel
from models.pricing_model import TechnicalPricingModel
from models.reserving_model import ReservingModel
from pipeline import ActuarialPipeline


def _sample_policies() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "policy_id": ["P001", "P002", "P003", "P004"],
            "product": ["Motor", "Motor", "Health", "Health"],
            "start_date": ["2025-01-01", "2025-07-01", "2025-01-01", "2025-01-01"],
            "end_date": ["2026-01-01", "2026-07-01", "2026-01-01", "2026-01-01"],
            "written_premium": [12000, 24000, 18000, 30000],
        }
    )


def _sample_claims() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "claim_id": ["C001", "C002", "C003", "C004"],
            "policy_id": ["P001", "P001", "P002", "P003"],
            "loss_date": ["2025-03-01", "2025-06-01", "2025-08-01", "2025-04-01"],
            "paid_amount": [5000, 3000, 4000, 8000],
            "outstanding": [2000, 1000, 500, 2000],
        }
    )


def test_zero_denominator() -> None:
    result = PortfolioKPIModel._safe_divide(
        pd.Series([100, 200]),
        pd.Series([0, 100]),
    )
    assert pd.isna(result.iloc[0])
    assert result.iloc[1] == 2


def test_pipeline_multiple_claims_no_premium_duplication() -> None:
    policies = _sample_policies().iloc[[0]]
    claims = _sample_claims().iloc[[0, 1]]

    pipeline = ActuarialPipeline(
        policy_source=InMemoryDataSource(policies),
        claims_source=InMemoryDataSource(claims),
        model=PortfolioKPIModel(),
        config=PipelineConfig("2025-12-31"),
    )
    result = pipeline.run().iloc[0]

    assert result["earned_premium"] == pytest.approx(12000.0)
    assert result["claims"] == pytest.approx(11000.0)
    assert result["claim_count"] == 2
    assert result["loss_ratio"] == pytest.approx(11000 / 12000)


def test_pipeline_portfolio_kpis_sample_dataset() -> None:
    pipeline = ActuarialPipeline(
        policy_source=InMemoryDataSource(_sample_policies()),
        claims_source=InMemoryDataSource(_sample_claims()),
        model=PortfolioKPIModel(),
        config=PipelineConfig("2025-12-31"),
    )
    df = pipeline.run().set_index("product")

    assert df.loc["Health", "earned_premium"] == pytest.approx(48000.0)
    assert df.loc["Health", "exposure"] == pytest.approx(2.0)
    assert df.loc["Health", "claim_count"] == 1
    assert df.loc["Health", "claims"] == pytest.approx(10000.0)
    assert df.loc["Health", "loss_ratio"] == pytest.approx(10000 / 48000)

    expected_motor_ep = 12000 + 24000 * 184 / 365
    expected_motor_exp = 1.0 + 184 / 365
    assert df.loc["Motor", "earned_premium"] == pytest.approx(expected_motor_ep)
    assert df.loc["Motor", "exposure"] == pytest.approx(expected_motor_exp)
    assert df.loc["Motor", "claim_count"] == 3
    assert df.loc["Motor", "claims"] == pytest.approx(15500.0)


def test_technical_pricing_model() -> None:
    pipeline = ActuarialPipeline(
        policy_source=InMemoryDataSource(_sample_policies()),
        claims_source=InMemoryDataSource(_sample_claims()),
        model=TechnicalPricingModel(
            inflation=0.08,
            expense_ratio=0.20,
            profit_margin=0.05,
        ),
        config=PipelineConfig("2025-12-31"),
    )
    df = pipeline.run().set_index("product")

    health_pp = 5000.0
    assert df.loc["Health", "projected_pure_premium"] == pytest.approx(
        health_pp * 1.08
    )
    assert df.loc["Health", "technical_premium"] == pytest.approx(
        health_pp * 1.08 / 0.75
    )


def test_reserving_model() -> None:
    pipeline = ActuarialPipeline(
        policy_source=InMemoryDataSource(_sample_policies()),
        claims_source=InMemoryDataSource(_sample_claims()),
        model=ReservingModel(expected_loss_ratio=0.65, unreported_factor=0.15),
        config=PipelineConfig("2025-12-31"),
    )
    df = pipeline.run().set_index("product")

    expected_ibnr = 48000 * 0.65 * 0.15
    assert df.loc["Health", "ibnr_reserve"] == pytest.approx(expected_ibnr)
    assert df.loc["Health", "ultimate_claims"] == pytest.approx(
        10000 + expected_ibnr
    )


def test_sql_data_source_integration() -> None:
    conn = sqlite3.connect(":memory:")
    try:
        _sample_policies().to_sql("policies", conn, index=False)
        _sample_claims().to_sql("claims", conn, index=False)

        pipeline = ActuarialPipeline(
            policy_source=SQLDataSource("SELECT * FROM policies", conn),
            claims_source=SQLDataSource("SELECT * FROM claims", conn),
            model=PortfolioKPIModel(),
            config=PipelineConfig("2025-12-31"),
        )
        df = pipeline.run().set_index("product")
        assert df.loc["Health", "claims"] == pytest.approx(10000.0)
    finally:
        conn.close()
