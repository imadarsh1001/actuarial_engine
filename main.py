"""CLI entrypoint for running the Actuarial Claims and Premium Processing Engine."""

from pathlib import Path

from config.settings import PipelineConfig, configure_logging
from ingestion.csv_loader import CSVDataSource
from models.base_model import PortfolioKPIModel
from pipeline import ActuarialPipeline
from reporting.report_generator import ReportGenerator


def main() -> None:
    """Run the default portfolio KPI pipeline on sample policy and claims data."""
    configure_logging()
    base_dir = Path(__file__).resolve().parent

    config = PipelineConfig(
        valuation_date="2025-12-31",
        output_path=base_dir / "reports" / "actuarial.csv",
    )
    pipeline = ActuarialPipeline(
        policy_source=CSVDataSource(base_dir / "data" / "policies.csv"),
        claims_source=CSVDataSource(base_dir / "data" / "claims.csv"),
        model=PortfolioKPIModel(),
        config=config,
    )
    result = pipeline.run()
    ReportGenerator().export(result, config.output_path)
    print(result.to_string(index=False))


if __name__ == "__main__":
    main()
