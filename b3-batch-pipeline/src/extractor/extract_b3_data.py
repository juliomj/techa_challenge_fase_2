#!/usr/bin/env python3
"""Extract daily B3 market data using yfinance and persist to Parquet/S3 raw layer.

Example:
python src/extractor/extract_b3_data.py \
  --ticker PETR4.SA \
  --start-date 2024-01-01 \
  --end-date 2024-12-31 \
  --bucket tc-b3-batch-data-123456 \
  --prefix raw/b3_quotes \
  --upload-s3
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import boto3
import pandas as pd
import yfinance as yf
from tenacity import retry, stop_after_attempt, wait_exponential

sys.path.append(str(Path(__file__).resolve().parents[1]))

from utils.config import DataLakeConfig
from utils.logger import get_logger


logger = get_logger("extract_b3_data")


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=10), reraise=True)
def fetch_quotes(ticker: str, start_date: str, end_date: str) -> pd.DataFrame:
    """Fetch data from yfinance with retry for transient network failures."""
    logger.info("Fetching data from yfinance | ticker=%s | start=%s | end=%s", ticker, start_date, end_date)
    df = yf.download(
        tickers=ticker,
        start=start_date,
        end=end_date,
        interval="1d",
        auto_adjust=False,
        progress=False,
        threads=False,
    )
    if df.empty:
        raise ValueError(f"No data returned for ticker={ticker} in period {start_date}..{end_date}")
    return df


def normalize_dataframe(df: pd.DataFrame, ticker: str, source: str, ingestion_date: str) -> pd.DataFrame:
    """Normalize the schema for the raw layer."""
    df_norm = df.reset_index().rename(
        columns={
            "Date": "date",
            "Open": "open",
            "High": "high",
            "Low": "low",
            "Close": "close",
            "Adj Close": "adj_close",
            "Volume": "volume",
        }
    )

    required_cols = ["date", "open", "high", "low", "close", "adj_close", "volume"]
    missing = [c for c in required_cols if c not in df_norm.columns]
    if missing:
        raise ValueError(f"Missing expected columns in source dataframe: {missing}")

    df_norm["ticker"] = ticker
    df_norm["source"] = source
    df_norm["ingestion_date"] = ingestion_date

    # Types
    df_norm["date"] = pd.to_datetime(df_norm["date"], utc=True).dt.date
    float_cols = ["open", "high", "low", "close", "adj_close"]
    for col in float_cols:
        df_norm[col] = pd.to_numeric(df_norm[col], errors="coerce").astype("float64")
    df_norm["volume"] = pd.to_numeric(df_norm["volume"], errors="coerce").fillna(0).astype("int64")

    df_norm = df_norm[
        [
            "ticker",
            "date",
            "open",
            "high",
            "low",
            "close",
            "adj_close",
            "volume",
            "ingestion_date",
            "source",
        ]
    ]

    return df_norm


def write_local_parquet(df: pd.DataFrame, output_dir: str, ticker: str, ingestion_date: str) -> Path:
    """Write local parquet in a raw-like partitioned structure."""
    safe_ticker = ticker.replace(".", "_")
    partition_path = Path(output_dir) / f"ingestion_date={ingestion_date}"
    partition_path.mkdir(parents=True, exist_ok=True)
    file_path = partition_path / f"{safe_ticker}_{ingestion_date}.parquet"
    df.to_parquet(file_path, engine="pyarrow", index=False)
    logger.info("Local parquet generated at: %s", file_path)
    return file_path


def upload_to_s3(local_file_path: Path, bucket: str, s3_key: str, region: str) -> None:
    """Upload generated parquet to S3."""
    s3_client = boto3.client("s3", region_name=region)
    logger.info("Uploading parquet to s3://%s/%s", bucket, s3_key)
    s3_client.upload_file(str(local_file_path), bucket, s3_key)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="B3 daily extractor to raw parquet")
    parser.add_argument("--ticker", required=True, help="Ticker in .SA format, ex: PETR4.SA")
    parser.add_argument("--start-date", required=True, help="Start date YYYY-MM-DD")
    parser.add_argument("--end-date", required=True, help="End date YYYY-MM-DD (exclusive in yfinance)")
    parser.add_argument("--bucket", required=False, help="Target S3 bucket")
    parser.add_argument("--prefix", default=DataLakeConfig().raw_prefix, help="Raw S3 prefix")
    parser.add_argument("--output-dir", default="./tmp/raw", help="Local parquet output directory")
    parser.add_argument("--region", default="sa-east-1", help="AWS region")
    parser.add_argument("--upload-s3", action="store_true", help="Upload generated parquet to S3")
    return parser.parse_args()


def validate_dates(start_date: str, end_date: str) -> None:
    s = datetime.strptime(start_date, "%Y-%m-%d")
    e = datetime.strptime(end_date, "%Y-%m-%d")
    if e <= s:
        raise ValueError("end-date must be greater than start-date")


def main() -> None:
    args = parse_args()
    ingestion_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    source_name = DataLakeConfig().source_name

    try:
        validate_dates(args.start_date, args.end_date)

        if args.upload_s3 and not args.bucket:
            raise ValueError("--bucket is required when using --upload-s3")

        raw_df = fetch_quotes(args.ticker, args.start_date, args.end_date)
        norm_df = normalize_dataframe(raw_df, args.ticker, source_name, ingestion_date)
        local_file = write_local_parquet(norm_df, args.output_dir, args.ticker, ingestion_date)

        if args.upload_s3:
            s3_key = (
                f"{args.prefix}/"
                f"ticker={args.ticker}/"
                f"ingestion_date={ingestion_date}/"
                f"{local_file.name}"
            )
            upload_to_s3(local_file, args.bucket, s3_key, args.region)
            logger.info("Upload completed successfully")

        logger.info("Extraction completed | rows=%d", len(norm_df))

    except Exception as exc:
        logger.exception("Extraction failed: %s", exc)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
