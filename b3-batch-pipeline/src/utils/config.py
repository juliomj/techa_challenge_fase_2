"""Configuration helpers for the B3 batch pipeline."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class AWSConfig:
    """Centralized AWS configuration used by scripts and Lambda."""

    region: str = os.getenv("AWS_REGION", "sa-east-1")
    glue_database: str = os.getenv("GLUE_DATABASE", "b3_analytics_db")
    glue_table_daily: str = os.getenv("GLUE_TABLE", "b3_refined_daily")
    glue_table_monthly: str = os.getenv("GLUE_MONTHLY_TABLE", "b3_refined_daily_monthly")


@dataclass(frozen=True)
class DataLakeConfig:
    """Data lake paths and naming conventions."""

    raw_prefix: str = os.getenv("RAW_PREFIX", "raw/b3_quotes")
    refined_prefix: str = os.getenv("REFINED_PREFIX", "refined/b3_quotes")
    refined_monthly_prefix: str = os.getenv("REFINED_MONTHLY_PREFIX", "refined/b3_quotes/monthly")
    source_name: str = os.getenv("SOURCE_NAME", "yfinance")
