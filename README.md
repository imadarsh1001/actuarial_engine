# Actuarial Claims and Premium Processing Engine

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![pandas](https://img.shields.io/badge/pandas-2.2+-150458?logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![pytest](https://img.shields.io/badge/tests-22%20passed-2ea44f?logo=pytest&logoColor=white)](https://docs.pytest.org/)
[![Architecture](https://img.shields.io/badge/architecture-OOP%20%7C%20SOLID-blue)](#oop-concepts-implemented--why)

A modular, production-oriented **Actuarial Claims and Premium Processing Engine** built in Python using `pandas`, `numpy`, object-oriented design, SOLID principles, and `pytest`.

This project models a realistic general-insurance monthly valuation pipeline: ingesting policy and claims data from pluggable sources, enforcing strict schema and business-rule validation, computing vectorized earned exposure and earned premium, pre-aggregating claims to avoid premium duplication, reconciling financial totals, executing interchangeable actuarial models, and exporting reports atomically.

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Project Structure](#project-structure)
3. [Quickstart](#quickstart)
4. [Expected Actuarial Output](#expected-actuarial-output)
5. [OOP Concepts Implemented & Why](#oop-concepts-implemented--why)
6. [SOLID Principles & Design Patterns](#solid-principles--design-patterns)
7. [Key Actuarial & Data Engineering Details](#key-actuarial--data-engineering-details)
8. [Scaling & Production Considerations](#scaling--production-considerations)

---

## Architecture Overview

```mermaid
flowchart LR
    PS[Policy DataSource] --> PP[PolicyProcessor]
    CS[Claims DataSource] --> CP[ClaimsProcessor]
    PP --> M["Left Merge (one_to_one)<br/>+ Financial Reconciliation"]
    CP --> M
    M --> AM["ActuarialModel<br/>(PortfolioKPI / TechnicalPricing / Reserving)"]
    AM --> RG["ReportGenerator<br/>(Atomic CSV Export)"]
```

Each layer has a single, well-defined responsibility so data sources, validation rules, actuarial models, or output formats can change independently without rewriting the pipeline.

---

## Project Structure

```text
actuarial_engine/
├── config/
│   ├── __init__.py
│   └── settings.py             # Centralized logging + immutable PipelineConfig
├── core/
│   ├── __init__.py
│   ├── exceptions.py           # Custom exception hierarchy (ActuarialError)
│   └── interfaces.py           # Abstract interfaces (DataSource, ActuarialModel)
├── ingestion/
│   ├── __init__.py
│   ├── base.py                 # InMemoryDataSource (for isolated testing)
│   ├── csv_loader.py           # CSVDataSource and ParquetDataSource
│   └── sql_loader.py           # SQLDataSource (DB-API / SQLAlchemy compatible)
├── validation/
│   ├── __init__.py
│   └── data_validator.py       # Schema, uniqueness, and non-negativity checks
├── processing/
│   ├── __init__.py
│   ├── policy_processor.py     # Vectorized earned exposure & earned premium
│   └── claims_processor.py     # Coverage validation, cutoff & pre-aggregation
├── models/
│   ├── __init__.py
│   ├── base_model.py           # PortfolioKPIModel (frequency, severity, loss ratio)
│   ├── pricing_model.py        # TechnicalPricingModel (inflation & loadings)
│   └── reserving_model.py      # ReservingModel (IBNR & ultimate loss ratio)
├── reporting/
│   ├── __init__.py
│   └── report_generator.py     # Atomic CSV export via temporary file swap
├── data/
│   ├── policies.csv            # Sample policy dataset
│   └── claims.csv              # Sample claims dataset
├── tests/
│   ├── __init__.py
│   ├── test_validation.py      # Validation unit tests
│   ├── test_processing.py      # Policy & claims processing unit tests
│   └── test_models.py          # Model, SQL source & end-to-end pipeline tests
├── pipeline.py                 # ActuarialPipeline orchestrator (DI + reconciliation)
├── main.py                     # CLI entrypoint
├── requirements.txt
└── pyproject.toml
```

---

## Quickstart

### 1. Create a virtual environment and install dependencies

Using `uv` (recommended):

```powershell
cd actuarial_engine
uv venv .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
```

Or using standard `venv` and `pip`:

```powershell
cd actuarial_engine
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

> **Note for Windows users:** `pandas` is pinned to `>=2.2.0,<3.0.0` in `pyproject.toml` and `requirements.txt` to avoid Windows Application Control DLL blocking issues observed with `pandas 3.1.2`.

### 2. Run the automated test suite

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

### 3. Run the end-to-end pipeline

```powershell
.\.venv\Scripts\python.exe main.py
```

This runs `ActuarialPipeline` with `PortfolioKPIModel` as of `2025-12-31`, prints the product-level KPI table, and writes the report atomically to `reports/actuarial.csv`.

---

## Expected Actuarial Output

Running `main.py` on the sample datasets (`data/policies.csv` and `data/claims.csv`) as of `2025-12-31` produces:

| Product | Earned Premium | Exposure | Claim Count | Paid Claims | Outstanding | Incurred Claims | Frequency | Severity | Loss Ratio | Pure Premium |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Health** | 48,000.00 | 2.0000 | 1 | 8,000.00 | 2,000.00 | 10,000.00 | 0.5000 | 10,000.00 | 20.83% | 5,000.00 |
| **Motor** | 24,098.63 | 1.5041 | 3 | 12,000.00 | 3,500.00 | 15,500.00 | 1.9945 | 5,166.67 | 64.32% | 10,305.10 |

---

## OOP Concepts Implemented & Why

### 1. Abstraction
- **Where:** `DataSource` and `ActuarialModel` in `core/interfaces.py` (using Python's `abc.ABC` and `@abstractmethod`).
- **Why:** Enforces a strict contract for all data loaders (`load() -> pd.DataFrame`) and actuarial models (`calculate(data: pd.DataFrame) -> pd.DataFrame`). The pipeline depends only on these contracts rather than concrete file formats or specific formulas.

### 2. Encapsulation
- **Where:**
  - Private-by-convention attributes (`self._path`, `self._valuation_date`, `self._policy_source`, `self._claims_source`, `self._model`, `self._config`, `self._inflation`, `self._expense_ratio`, `self._profit_margin`, `self._expected_loss_ratio`, `self._unreported_factor`).
  - Internal helper methods such as `ActuarialPipeline._reconcile()` and `PortfolioKPIModel._safe_divide()`.
  - Immutable configuration via `@dataclass(frozen=True)` in `PipelineConfig` (`config/settings.py`), with `__post_init__` validation.
  - Defensive `.copy()` calls in `InMemoryDataSource`, `PolicyProcessor`, and `ClaimsProcessor`.
- **Why:** Prevents accidental mutation of pipeline configuration or input DataFrames, hides internal implementation details, and protects invariants (such as valid valuation dates and pricing assumptions).

### 3. Inheritance
- **Where:**
  - `DataLoadError(ActuarialError)` and `DataValidationError(ActuarialError)` in `core/exceptions.py`.
  - `CSVDataSource(DataSource)`, `ParquetDataSource(DataSource)`, `SQLDataSource(DataSource)`, and `InMemoryDataSource(DataSource)` in `ingestion/`.
  - `PortfolioKPIModel(ActuarialModel)`, `TechnicalPricingModel(ActuarialModel)`, and `ReservingModel(ActuarialModel)` in `models/`.
- **Why:** Groups related exceptions under a single catchable `ActuarialError` root and ensures every data source and model shares a uniform type and contract.

### 4. Polymorphism & Method Overriding
- **Where:**
  - Every `DataSource` subclass overrides `load()` for its backend (CSV, Parquet, SQL query, or in-memory DataFrame).
  - Every `ActuarialModel` subclass overrides `calculate()` to produce either portfolio KPIs, technical pricing premiums, or IBNR reserves.
- **Why:** `ActuarialPipeline.run()` calls `load()` and `calculate()` identically regardless of which concrete source or model is injected at runtime.

### 5. Composition & Dependency Injection
- **Where:** `ActuarialPipeline.__init__()` in `pipeline.py` receives `policy_source`, `claims_source`, `model`, and `config` from the caller rather than instantiating them internally. Similarly, `TechnicalPricingModel` and `ReservingModel` compose `PortfolioKPIModel` rather than duplicating KPI aggregation logic.
- **Why:** Avoids rigid inheritance hierarchies, decouples orchestration from I/O, and allows integration tests (`tests/test_models.py`) to swap `CSVDataSource` for `InMemoryDataSource` or an in-memory SQLite `SQLDataSource` with zero filesystem dependencies.

---

## SOLID Principles & Design Patterns

### SOLID Principles
- **Single Responsibility (SRP):** Ingestion (`ingestion/`), validation (`validation/`), policy/claims transformations (`processing/`), modelling (`models/`), orchestration (`pipeline.py`), and export (`reporting/`) live in separate modules.
- **Open/Closed (OCP):** New actuarial models (e.g., `ReservingModel`) or data loaders (e.g., `SQLDataSource`) can be added by implementing `ActuarialModel` or `DataSource` without modifying `ActuarialPipeline`.
- **Liskov Substitution (LSP):** Any `DataSource` implementation can replace another in `ActuarialPipeline` without altering pipeline behavior.
- **Interface Segregation (ISP):** `DataSource` and `ActuarialModel` are minimal single-method interfaces—loaders are not forced to know about actuarial calculations, and models are not forced to know about I/O.
- **Dependency Inversion (DIP):** High-level orchestration (`ActuarialPipeline`) depends on abstractions (`DataSource`, `ActuarialModel`), not low-level concrete adapters (`CSVDataSource`, `PortfolioKPIModel`).

### Design Patterns
- **Strategy Pattern:** `ActuarialModel` with `PortfolioKPIModel`, `TechnicalPricingModel`, and `ReservingModel`.
- **Adapter Pattern:** `CSVDataSource`, `ParquetDataSource`, `SQLDataSource`, and `InMemoryDataSource` adapt diverse backends to a uniform `DataSource.load()` interface.
- **Dependency Injection:** `ActuarialPipeline` receives all collaborators via its constructor.
- **Facade Pattern:** `ActuarialPipeline.run()` provides a single clean entry point coordinating loading, validation, processing, merging, reconciliation, and modelling.

---

## Key Actuarial & Data Engineering Details

### Earned Exposure & Earned Premium
In `PolicyProcessor` (`processing/policy_processor.py`), calculations are fully vectorized with `pandas` (avoiding slow `iterrows()` loops):

- $\text{Policy Days} = \text{End Date} - \text{Start Date}$
- $\text{Earned Days} = \text{clip}((\text{Valuation Date} - \text{Start Date}) + 1,\ 0,\ \text{Policy Days})$
- $\text{Earned Exposure} = \frac{\text{Earned Days}}{365}$
- $\text{Earned Premium} = \text{Written Premium} \times \frac{\text{Earned Days}}{\text{Policy Days}}$
- $\text{Unearned Premium} = \text{Written Premium} - \text{Earned Premium}$

### Preventing Premium Duplication (Join Cardinality)
Joining raw claims directly to policies creates a **one-to-many** fan-out: a policy with 2 claims duplicates its `earned_premium`, understating the loss ratio by half.

To prevent this:
1. `ClaimsProcessor` filters claims up to `valuation_date` and **pre-aggregates** `claim_count`, `paid_claims`, `outstanding`, and `incurred_claims` by `policy_id`.
2. `ActuarialPipeline` merges policies with aggregated claims using `validate="one_to_one"`.
3. `ActuarialPipeline._reconcile()` verifies that total `earned_premium`, `incurred_claims`, and `claim_count` match before and after the merge within `atol=0.01`.

### Safe Zero-Denominator Handling
`PortfolioKPIModel._safe_divide()` replaces `0` denominators with `NaN` so zero-exposure or zero-claim segments produce undefined (`NaN`) KPIs rather than misleading `0` or `inf` values.

### Atomic Report Export
`ReportGenerator.export()` (`reporting/report_generator.py`) writes to a `.tmp` file first and atomically swaps it into place with `Path.replace()`, cleaning up the temporary file in a `finally` block.

---

## Scaling & Production Considerations

While designed as a clean, runnable reference architecture, moving to a large-scale production environment (e.g., 100M+ records) would typically involve:
- **Compute & Storage:** Migrating from single-node `pandas` on CSVs to partitioned Parquet/Delta tables with Polars, DuckDB, or PySpark, and SQL pushdown where appropriate.
- **Point-in-Time Reserves:** Tracking historical claim transaction snapshots so reserves can be reconstructed accurately as of any past valuation date.
- **Policy Lifecycle & Precision:** Supporting endorsements, cancellations, mid-term adjustments, reinsurance recoveries, and fixed-point `Decimal` arithmetic for currency-exact accounting.
- **Observability & Lineage:** Adding run IDs, rejected-record quarantine tables, model assumption versioning, and automated alerting.
