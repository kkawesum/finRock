# Financial Data Pipeline

A modular, extensible financial market data ingestion and ETL framework built with Python 3.9, HTTPX, Pydantic, Tenacity and Apache Parquet.

![Python](https://img.shields.io/badge/Python-3.9-blue) ![Architecture](https://img.shields.io/badge/Architecture-Modular_ETL-orange) ![Storage](https://img.shields.io/badge/Storage-JSON%20%7C%20Parquet-green) ![Testing](https://img.shields.io/badge/Testing-Pytest-blue)

## Table of contents

- [Overview](#overview)
- [Problem statement](#problem-statement)
- [Project objectives](#project-objectives)
- [Technology stack](#technology-stack)
- [System architecture](#system-architecture)
- [Architecture decisions](#architecture-decisions)
- [Repository structure](#repository-structure)
- [Getting started](#getting-started)
- [Pipeline execution](#pipeline-execution)
- [Data contracts and quality](#data-contracts-and-quality)
- [Error handling and resilience](#error-handling-and-resilience)
- [Testing](#testing)
- [Security and observability](#security-and-observability)
- [Overall result](#overall-result)
- [Limitations and roadmap](#limitations-and-roadmap)

## Overview

Financial Data Pipeline demonstrates how external financial REST APIs can be integrated into a structured data engineering workflow. It retrieves daily stock market data from Alpha Vantage, preserves the original API payload, validates individual records, quarantines invalid data and converts valid records into typed, compressed Parquet files suitable for downstream analytics.

The project is designed as a local-first foundation for a cloud-based data lake and warehouse. Its modular components separate API communication, extraction, transformation, validation and storage, allowing each responsibility to evolve independently.

**Implementation scope:** The current reference implementation covers local batch ingestion and transformation. AWS, Snowflake, PySpark and Airflow are target integrations, not completed features. Live API execution and test results must be verified in the deployed environment.

## Problem statement

Financial APIs introduce challenges that go beyond making an HTTP request:

- External services can fail, time out or impose request quotas.
- A successful HTTP response may contain a provider-specific error instead of data.
- Nested JSON is inconvenient for analytical queries.
- Invalid prices and inconsistent types can undermine downstream reporting.
- Financial values require predictable decimal precision.
- Tight coupling between source APIs and storage makes adding new providers expensive.
- Failures must be observable without exposing credentials.

The pipeline addresses these challenges through reusable client abstractions, bounded retries, explicit data contracts, raw-data preservation and structured logging.

## Project objectives

1. Build a reusable API integration foundation rather than a one-off extraction script.
2. Separate source-specific logic from generic HTTP communication.
3. Preserve raw source data for audit and potential replay.
4. Validate and normalize financial records before analytical consumption.
5. Isolate invalid records without silently discarding them.
6. Store financial prices using decimal types and efficient columnar storage.
7. Make the code testable, configurable and ready for future cloud integration.

## Technology stack

| Technology | Role | Scope |
|---|---|---|
| Python 3.9 | Core application language | Current |
| Alpha Vantage | Daily stock price REST API | Current |
| HTTPX | HTTP requests, connection pooling and timeouts | Current |
| Pydantic v2 | Record validation and typed models | Current |
| Pydantic Settings | Environment-based configuration | Current |
| Tenacity | Bounded retry and exponential backoff with jitter | Current |
| Structlog | Structured JSON logging | Current |
| PyArrow | Explicit Arrow schemas and Parquet writing | Current |
| Pandas | Local analytical inspection | Current |
| JSON / Parquet / Snappy | Raw and processed storage formats | Current |
| Pytest / RESPX | Unit testing and HTTP mocking | Current test design |
| Git | Source control | Current |
| Amazon S3 / Boto3 | Cloud data lake storage | Planned |
| PySpark 3.5 / AWS Glue | Distributed transformations | Planned |
| DynamoDB | Durable ingestion checkpoints | Planned |
| Snowflake | Analytical warehouse | Planned |
| Apache Airflow | Scheduling and orchestration | Planned |
| Docker / Terraform | Packaging and infrastructure as code | Planned |
| CloudWatch / GitHub Actions | Monitoring and CI/CD | Planned |

## System architecture

### Current local architecture

```mermaid
flowchart TD
    A[Alpha Vantage REST API] --> B[BaseAPIClient / AlphaVantageClient]
    B --> C[StockExtractor]
    C --> D[Bronze: raw JSON]
    C --> E[StockTransformer]
    E --> F[Pydantic StockPrice validation]
    F -->|Valid records| G[ParquetLoader]
    F -->|Invalid records| H[Quarantine JSON]
    G --> I[Silver: typed Parquet]
    J[Settings] -.-> B
    K[Structured logging] -.-> C
    K -.-> E
```

The main application coordinates the components. Raw JSON is persisted before transformation; the current transformer consumes the in-memory API response rather than reading the Bronze files back from disk.

### Target cloud architecture

```mermaid
flowchart TD
    A[Financial APIs] --> B[Python ingestion workers]
    B --> C[S3 Bronze: raw JSON]
    C --> D[PySpark / AWS Glue]
    D --> E[S3 Silver: partitioned Parquet]
    D --> Q[Quarantine]
    E --> F[Snowflake staging]
    F --> G[Gold: fact and dimension tables]
    H[Airflow] -.-> B
    H -.-> D
    H -.-> F
    I[DynamoDB checkpoints] -.-> B
    J[Secrets Manager] -.-> B
    K[CloudWatch] -.-> B
```

This is a proposed architecture. Cloud resources, orchestration and warehouse tables are not provisioned by the current local code.

## Architecture decisions

| Decision | Rationale | Trade-off / limitation |
|---|---|---|
| Modular ETL layers | Isolate extraction, transformation and loading responsibilities | More modules than a simple script |
| Abstract base API client | Centralize common HTTP behavior and reuse it across providers | Inheritance can become restrictive for substantially different authentication schemes |
| Dependency injection | Pass configuration and clients explicitly; enable mocking | Requires explicit component wiring |
| Persistent HTTPX client | Reuse connections and configure timeouts centrally | Requires lifecycle management |
| Context manager | Close HTTP resources reliably | Client must be used within its intended lifecycle |
| Bounded exponential backoff with jitter | Recover from transient failures without aggressive retries | Adds latency; does not solve daily API quotas |
| Custom exception hierarchy | Distinguish authentication, quota, response and storage failures | Additional exception mapping is needed for full coverage |
| Lazy cached settings | Avoid import-time configuration initialization | Cached settings require reset when configuration changes in tests |
| Bronze/Silver separation | Preserve source payloads while producing clean analytical data | Extra storage and repeated snapshots |
| Hive-style raw partitions | Organize files by symbol and UTC ingestion date | Not equivalent to trading-date partitioning |
| Pydantic data contracts | Validate fields and cross-field price consistency | Per-record validation adds processing overhead |
| Decimal financial values | Avoid binary floating-point representation errors | Precision and scale must fit the target schema |
| Explicit Parquet schema | Maintain stable types and enable columnar analytics | Schema changes need deliberate migration |
| Quarantine invalid records | Preserve rejected data for investigation | Requires review and replay procedures |
| Atomic raw JSON rename | Reduce risk of readers seeing partially written JSON | Does not provide transactional guarantees across pipeline stages |
| Local-first development | Reduce cloud costs and simplify debugging | Does not validate distributed or cloud behavior |

### Design principles and patterns

The implementation applies the Single Responsibility Principle through separate clients, extractors, transformers and loaders. The base API client uses abstraction and inheritance to share transport behavior, while constructor injection reduces coupling and makes isolated tests possible. Context managers provide deterministic resource cleanup. Provider-specific behavior is isolated in `AlphaVantageClient`, which can be extended with additional providers without duplicating common transport logic.

These choices support maintainability and extensibility; they do not imply that every SOLID principle or design pattern is fully implemented. A future provider interface and composable authentication strategies could further reduce coupling.

## Repository structure

```text
financial-data-pipeline/
├── src/
│   ├── clients/
│   │   ├── base_client.py
│   │   └── alpha_vantage.py
│   ├── extractors/
│   │   └── stock_extractor.py
│   ├── transformers/
│   │   └── stock_transformer.py
│   ├── loaders/
│   │   ├── local_loader.py
│   │   └── parquet_loader.py
│   ├── models/
│   │   └── stock.py
│   ├── utils/
│   │   └── logger.py
│   ├── config.py
│   ├── exceptions.py
│   └── main.py
├── tests/
│   ├── unit/
│   │   ├── test_alpha_vantage.py
│   │   └── test_stock_transformer.py
│   └── integration/          # Reserved for future tests
├── data/
│   ├── raw/
│   ├── processed/
│   └── quarantine/
├── dags/                    # Planned orchestration
├── infrastructure/
│   └── terraform/           # Planned infrastructure
├── .github/workflows/       # Planned CI/CD
├── .env.example
├── .gitignore
├── requirements.txt
├── pyproject.toml
└── README.md
```

## Getting started

### Prerequisites

- Python 3.9 installed locally
- Git and pip
- Internet access for dependency installation and live API extraction
- An Alpha Vantage API key ([registration](https://www.alphavantage.co/support/#api-key))

> Python 3.9 reached end of life in October 2025. This repository targets it for learning and compatibility with an existing environment. Use a supported Python version for new production deployments.

### 1. Create and activate a virtual environment

After cloning or downloading the repository, navigate to its root.

```bash
cd financial-data-pipeline
python3.9 -m venv .venv
source .venv/bin/activate
python --version
```

On Windows PowerShell, use `py -3.9 -m venv .venv` and `.venv\Scripts\Activate.ps1`.

### 2. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

The reference dependency set is pinned for Python 3.9:

```text
httpx==0.28.1
pydantic==2.10.6
pydantic-settings==2.7.1
python-dotenv==1.0.1
tenacity==9.0.0
pandas==2.2.3
pyarrow==19.0.1
structlog==25.1.0
pytest==8.3.5
pytest-asyncio==0.25.3
respx==0.22.0
```

The complete dependency set has not been installation-tested here. Verify compatibility on the target OS and CPU architecture.

### 3. Configure the environment

```bash
cp .env.example .env
```

Edit `.env`:

```dotenv
API_KEY=your_actual_api_key
API_BASE_URL=https://www.alphavantage.co
API_TIMEOUT=30
API_MAX_RETRIES=3
STOCK_SYMBOLS=AAPL
RAW_DATA_PATH=data/raw
PROCESSED_DATA_PATH=data/processed
QUARANTINE_DATA_PATH=data/quarantine
LOG_LEVEL=INFO
ENVIRONMENT=development
```

| Variable | Purpose |
|---|---|
| API_KEY | Provider credential; never commit it |
| API_BASE_URL | Provider base URL |
| API_TIMEOUT | HTTP timeout in seconds |
| API_MAX_RETRIES | Additional retry attempts after the initial request |
| STOCK_SYMBOLS | Comma-separated stock symbols |
| RAW_DATA_PATH | Bronze output directory |
| PROCESSED_DATA_PATH | Silver output directory |
| QUARANTINE_DATA_PATH | Rejected record directory |
| LOG_LEVEL | Logging verbosity |
| ENVIRONMENT | Environment label |

Start with one symbol to conserve API quota. Endpoint access and provider quotas depend on the account plan.

## Pipeline execution

```bash
python -m src.main
```

For each configured symbol, the application retrieves the daily time series, writes raw JSON, validates and normalizes records, writes rejected records to quarantine and stores valid rows in Parquet. It reports a nonzero exit code when a symbol fails or has no valid records.

### Example output layout

```text
data/
├── raw/symbol=AAPL/year=2026/month=12/day=11/<run-file>.json
├── processed/stock_prices_<uuid>.parquet
└── quarantine/symbol=AAPL/year=2026/month=12/day=11/<run-file>.json
```

Quarantine files are created only when invalid records occur. The raw partition date is the UTC ingestion date, not the market trading date. Current Silver files are not partitioned by date or symbol.

### Inspect processed data

```python
from pathlib import Path
import pandas as pd

files = sorted(Path("data/processed").glob("*.parquet"))
if files:
    df = pd.read_parquet(files[0])
    print(df.head())
    print(df.dtypes)
    print(df.shape)
```

## Data contracts and quality

### Source payload (synthetic example)

```json
{
  "Time Series (Daily)": {
    "2026-12-10": {
      "1. open": "250.10",
      "2. high": "253.20",
      "3. low": "248.50",
      "4. close": "252.30",
      "5. volume": "45000000"
    }
  }
}
```

### Silver schema

| Column | Arrow type | Meaning |
|---|---|---|
| symbol | string | Stock ticker |
| trading_date | date32 | Market trading date |
| open_price | decimal128(20,8) | Opening price |
| high_price | decimal128(20,8) | Highest price |
| low_price | decimal128(20,8) | Lowest price |
| close_price | decimal128(20,8) | Closing price |
| volume | int64 | Trading volume |

Illustrative normalized row:

| symbol | trading_date | open_price | high_price | low_price | close_price | volume |
|---|---|---:|---:|---:|---:|---:|
| AAPL | 2026-12-10 | 250.10 | 253.20 | 248.50 | 252.30 | 45000000 |

Prices are synthetic examples, not actual market quotations.

### Validation rules

- Required fields must be present and convertible to their declared types.
- Prices must be positive; volume must be nonnegative.
- High price must be at least the opening, closing and low prices.
- Low price must not exceed the opening or closing prices.
- Invalid records are stored with their symbol, trading date, original record and rejection reason.

The intended business key is `(symbol, trading_date)`. The current pipeline does not enforce uniqueness across runs. Decimal precision/scale and int64 range should also be validated before Arrow conversion in a future hardening step.

## Error handling and resilience

| Failure | Current behavior |
|---|---|
| HTTP 401/403 | Raise authentication/permission error |
| HTTP 429 | Raise rate-limit error without automatic retry |
| HTTP 500/502/503/504 | Retry with exponential backoff and jitter |
| HTTPX transport failure | Retry within the configured attempt limit |
| Invalid JSON or unexpected response | Raise response error |
| Provider error in HTTP 200 response | Detect error, note or informational payload |
| Invalid stock record | Quarantine record; continue processing valid rows |
| Raw storage failure | Raise storage error |
| Other unexpected failures | Log error type and mark symbol failed |

With `API_MAX_RETRIES=3`, the reference client permits up to four total attempts. HTTP 429 handling intentionally avoids blindly retrying daily quota failures. `Retry-After` support and proactive rate limiting are planned.

## Testing

```bash
python -m pytest -v
```

The reference unit tests cover valid stock transformation, invalid stock transformation and a mocked Alpha Vantage response. RESPX intercepts HTTPX requests so the API test does not consume live API quota.

Expected result if the supplied tests pass: `3 passed`. This is an expectation, not a recorded test run.

Additional coverage should include transient failures, retry exhaustion, authentication errors, quota responses, malformed payloads, Parquet round trips, precision overflow, filesystem failures and end-to-end fixture-based runs.

## Security and observability

Configuration is externalized through environment variables. `SecretStr` masks the API key in normal settings representations, and `.env` is excluded from version control. HTTPS is used for the default provider endpoint. Application logs report event names, symbols, record counts, output paths and error types.

Because Alpha Vantage uses a query-string API key, HTTP debug/access logs and exception URLs may expose credentials. Configure log filtering or disable sensitive HTTP request logging before deployment. Secret masking alone does not protect request URLs.

Expected application events include `pipeline_started`, `stock_extraction_started`, `stock_extraction_completed`, `raw_data_saved`, `transformation_completed`, `processed_data_saved` and `pipeline_completed`. Failed symbols are reported at the end of the run.

Future monitoring should track request latency, retry counts, API quota consumption, valid/rejected row counts, data freshness, duplicate rates and end-to-end job duration. Cloud deployment should introduce least-privilege IAM, managed secrets and encryption controls.

## Overall result

The reference implementation delivers the design and code for a modular local ETL workflow that converts nested financial API responses into validated, typed analytical records while preserving original source data and isolating invalid records.

| Capability | Result in the reference implementation |
|---|---|
| API integration | Reusable HTTP client and Alpha Vantage adapter |
| Resilience | Timeouts, connection pooling and bounded transient retries |
| Raw data retention | JSON snapshots organized by symbol and ingestion date |
| Data quality | Typed validation and rejected-record quarantine |
| Analytical storage | Snappy-compressed Parquet with explicit decimal schema |
| Maintainability | Separated responsibilities and injected dependencies |
| Observability | Structured application events and failure exit status |
| Testability | Mocked API and transformation unit-test examples |

The resulting Silver dataset is designed to support historical price analysis, daily returns, moving averages, trading-volume analysis and volatility calculations. It also provides a foundation for future cloud data lake and warehouse integration.

No live ingestion success, throughput, storage savings, test pass rate or production SLA has been independently verified. The repository owner should record actual measurements after executing the pipeline. Suggested acceptance evidence includes a successful run, readable Parquet output, reconciled valid and invalid record counts, and passing automated tests.

## Limitations and roadmap

The current implementation is a sequential, local batch pipeline. It creates new snapshots on repeated runs and does not yet guarantee idempotency, persistent checkpoint recovery, exactly-once processing or transactional publication across outputs. It has no implemented pagination, distributed execution, automatic scheduling or cloud deployment. Alpha Vantage compact daily output is a bounded historical window rather than a full historical backfill.

| Milestone | Planned enhancement |
|---|---|
| 1. API hardening | Rate limiting, Retry-After, circuit breaker, response shape checks, secret-safe logging |
| 2. Extensible ingestion | Async HTTPX, bounded concurrency, pagination for providers that support it |
| 3. Cloud Bronze layer | S3 loader, metadata, encryption and replay from raw files |
| 4. Distributed Silver layer | PySpark transformations, deduplication and partitioned Parquet |
| 5. Incremental processing | Durable watermarks, overlap windows, checkpoints and idempotent writes |
| 6. Gold warehouse | Snowflake staging and MERGE, stock/date dimensions and daily-price fact table |
| 7. Orchestration | Airflow DAGs, retries, scheduling and backfills |
| 8. Deployment | Docker, Terraform, AWS IAM and managed secrets |
| 9. Operational readiness | CI/CD, integration tests, monitoring, alerting and performance benchmarks |

### Proposed warehouse model

```mermaid
erDiagram
    DIM_STOCK ||--o{ FACT_STOCK_PRICES : identifies
    DIM_DATE ||--o{ FACT_STOCK_PRICES : dates
    DIM_STOCK {
        int stock_id PK
        string symbol
        string company_name
        string sector
    }
    DIM_DATE {
        int date_id PK
        date full_date
    }
    FACT_STOCK_PRICES {
        int stock_id FK
        int date_id FK
        decimal open_price
        decimal high_price
        decimal low_price
        decimal close_price
        bigint volume
    }
```

The proposed fact table has one row per stock and trading date. Warehouse loading and dimension enrichment remain future work.

---

**Project focus:** API integration, Python software engineering, reliable ETL, financial data quality and extensible data platform architecture.
