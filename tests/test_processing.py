"""Tests for PolicyProcessor and ClaimsProcessor."""

import pandas as pd
import pytest

from core.exceptions import DataValidationError
from processing.claims_processor import ClaimsProcessor
from processing.policy_processor import PolicyProcessor


def test_earned_premium_full_year() -> None:
    policies = pd.DataFrame(
        {
            "policy_id": ["P001"],
            "product": ["Motor"],
            "start_date": ["2025-01-01"],
            "end_date": ["2026-01-01"],
            "written_premium": [12000],
        }
    )
    result = PolicyProcessor("2025-12-31").process(policies)
    assert result["earned_premium"].iloc[0] == pytest.approx(12000.0)
    assert result["earned_exposure"].iloc[0] == pytest.approx(1.0)
    assert result["unearned_premium"].iloc[0] == pytest.approx(0.0)


def test_earned_premium_partial_year() -> None:
    policies = pd.DataFrame(
        {
            "policy_id": ["P002"],
            "product": ["Motor"],
            "start_date": ["2025-07-01"],
            "end_date": ["2026-07-01"],
            "written_premium": [24000],
        }
    )
    result = PolicyProcessor("2025-12-31").process(policies)
    assert result["earned_days"].iloc[0] == 184
    assert result["earned_exposure"].iloc[0] == pytest.approx(184 / 365)
    assert result["earned_premium"].iloc[0] == pytest.approx(24000 * 184 / 365)


def test_policy_end_before_start_rejected() -> None:
    policies = pd.DataFrame(
        {
            "policy_id": ["P001"],
            "product": ["Motor"],
            "start_date": ["2025-07-01"],
            "end_date": ["2025-01-01"],
            "written_premium": [12000],
        }
    )
    with pytest.raises(DataValidationError, match="end_date"):
        PolicyProcessor("2025-12-31").process(policies)


def test_claims_unknown_policy_rejected() -> None:
    policies = PolicyProcessor("2025-12-31").process(
        pd.DataFrame(
            {
                "policy_id": ["P001"],
                "product": ["Motor"],
                "start_date": ["2025-01-01"],
                "end_date": ["2026-01-01"],
                "written_premium": [12000],
            }
        )
    )
    claims = pd.DataFrame(
        {
            "claim_id": ["C999"],
            "policy_id": ["P999"],
            "loss_date": ["2025-03-01"],
            "paid_amount": [1000],
            "outstanding": [500],
        }
    )
    with pytest.raises(DataValidationError, match="unknown policy"):
        ClaimsProcessor("2025-12-31").process(claims, policies)


def test_claims_outside_coverage_rejected() -> None:
    policies = PolicyProcessor("2025-12-31").process(
        pd.DataFrame(
            {
                "policy_id": ["P001"],
                "product": ["Motor"],
                "start_date": ["2025-01-01"],
                "end_date": ["2026-01-01"],
                "written_premium": [12000],
            }
        )
    )
    claims = pd.DataFrame(
        {
            "claim_id": ["C001"],
            "policy_id": ["P001"],
            "loss_date": ["2024-12-31"],
            "paid_amount": [1000],
            "outstanding": [500],
        }
    )
    with pytest.raises(DataValidationError, match="outside policy coverage"):
        ClaimsProcessor("2025-12-31").process(claims, policies)


def test_blank_product_rejected() -> None:
    policies = pd.DataFrame(
        {
            "policy_id": ["P001"],
            "product": ["   "],
            "start_date": ["2025-01-01"],
            "end_date": ["2026-01-01"],
            "written_premium": [12000],
        }
    )
    with pytest.raises(DataValidationError, match="product"):
        PolicyProcessor("2025-12-31").process(policies)


def test_mixed_id_dtypes_match_cleanly() -> None:
    policies = PolicyProcessor("2025-12-31").process(
        pd.DataFrame(
            {
                "policy_id": pd.Series(["101"], dtype="string"),
                "product": ["Motor"],
                "start_date": ["2025-01-01"],
                "end_date": ["2026-01-01"],
                "written_premium": [12000],
            }
        )
    )
    claims = pd.DataFrame(
        {
            "claim_id": [1],
            "policy_id": [101],
            "loss_date": ["2025-03-01"],
            "paid_amount": [5000],
            "outstanding": [2000],
        }
    )
    result = ClaimsProcessor("2025-12-31").process(claims, policies)
    assert result["policy_id"].iloc[0] == "101"
    assert result["incurred_claims"].iloc[0] == pytest.approx(7000.0)
