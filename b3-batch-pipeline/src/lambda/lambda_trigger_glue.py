"""Lambda triggered by S3 PUT events to start AWS Glue ETL job.

Environment variables expected:
- GLUE_JOB_NAME
- RAW_PREFIX (default: raw/b3_quotes)
- GLUE_DATABASE (default: b3_analytics_db)
- GLUE_TABLE (default: b3_refined_daily)
- REFINED_S3_PATH (example: s3://my-bucket/refined/b3_quotes_daily)
"""

from __future__ import annotations

import json
import logging
import os
import urllib.parse
from datetime import datetime, timezone

import boto3


logger = logging.getLogger()
logger.setLevel(logging.INFO)

glue_client = boto3.client("glue")


def _is_raw_object(key: str, raw_prefix: str) -> bool:
    normalized_prefix = raw_prefix.strip("/") + "/"
    return key.startswith(normalized_prefix) and key.endswith(".parquet")


def lambda_handler(event, context):
    glue_job_name = os.environ["GLUE_JOB_NAME"]
    raw_prefix = os.getenv("RAW_PREFIX", "raw/b3_quotes")
    glue_database = os.getenv("GLUE_DATABASE", "b3_analytics_db")
    glue_table = os.getenv("GLUE_TABLE", "b3_refined_daily")
    refined_s3_path = os.environ["REFINED_S3_PATH"]

    logger.info("Received event: %s", json.dumps(event))

    records = event.get("Records", [])
    if not records:
        return {
            "statusCode": 400,
            "body": json.dumps({"message": "No records found in event."}),
        }

    started_runs = []

    try:
        for record in records:
            bucket = record["s3"]["bucket"]["name"]
            key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])

            if not _is_raw_object(key, raw_prefix):
                logger.info("Ignoring non-raw object | key=%s", key)
                continue

            process_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            raw_s3_path = f"s3://{bucket}/{raw_prefix}"

            args = {
                "--RAW_S3_PATH": raw_s3_path,
                "--REFINED_S3_PATH": refined_s3_path,
                "--GLUE_DATABASE": glue_database,
                "--GLUE_TABLE": glue_table,
                "--PROCESS_DATE": process_date,
            }

            response = glue_client.start_job_run(
                JobName=glue_job_name,
                Arguments=args,
            )
            run_id = response["JobRunId"]
            started_runs.append({"bucket": bucket, "key": key, "job_run_id": run_id})
            logger.info("Glue job started | run_id=%s | key=%s", run_id, key)

        return {
            "statusCode": 200,
            "body": json.dumps(
                {
                    "message": "Lambda executed successfully.",
                    "started_runs": started_runs,
                    "total_records": len(records),
                }
            ),
        }

    except Exception as exc:
        logger.exception("Failed to process S3 event and start Glue job: %s", exc)
        return {
            "statusCode": 500,
            "body": json.dumps(
                {
                    "message": "Error while starting Glue job.",
                    "error": str(exc),
                }
            ),
        }


# Minimal IAM permissions for this Lambda execution role:
# - glue:StartJobRun on specific Glue job ARN
# - logs:CreateLogGroup, logs:CreateLogStream, logs:PutLogEvents
# Optional (if needed for validations):
# - s3:GetObject on raw prefix
