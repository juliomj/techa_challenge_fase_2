"""AWS Glue ETL job for B3 raw -> refined transformation (daily + monthly aggregate)."""

from __future__ import annotations

from pyspark.context import SparkContext
from pyspark.sql import functions as F
from pyspark.sql import types as T
from pyspark.sql.window import Window

from awsglue.context import GlueContext
from awsglue.dynamicframe import DynamicFrame
from awsglue.job import Job
from awsglue.utils import getResolvedOptions

import sys


args = getResolvedOptions(
    sys.argv,
    [
        "JOB_NAME",
        "RAW_S3_PATH",
        "REFINED_S3_PATH",
        "GLUE_DATABASE",
        "GLUE_TABLE",
        "PROCESS_DATE",
    ],
)

sc = SparkContext()
glue_context = GlueContext(sc)
spark = glue_context.spark_session
job = Job(glue_context)
job.init(args["JOB_NAME"], args)

raw_s3_path = args["RAW_S3_PATH"].rstrip("/")
refined_s3_path = args["REFINED_S3_PATH"].rstrip("/")
database = args["GLUE_DATABASE"]
glue_table_daily = args["GLUE_TABLE"]
process_date = args["PROCESS_DATE"]
glue_table_monthly = f"{glue_table_daily}_monthly"

raw_schema = T.StructType(
    [
        T.StructField("ticker", T.StringType(), True),
        T.StructField("date", T.DateType(), True),
        T.StructField("open", T.DoubleType(), True),
        T.StructField("high", T.DoubleType(), True),
        T.StructField("low", T.DoubleType(), True),
        T.StructField("close", T.DoubleType(), True),
        T.StructField("adj_close", T.DoubleType(), True),
        T.StructField("volume", T.LongType(), True),
        T.StructField("ingestion_date", T.StringType(), True),
        T.StructField("source", T.StringType(), True),
    ]
)

# 1) Read raw parquet and enforce schema
raw_df = spark.read.schema(raw_schema).parquet(raw_s3_path)

# 2) Clean nulls / duplicates
clean_df = (
    raw_df.filter(F.col("ticker").isNotNull() & F.col("date").isNotNull())
    .dropDuplicates(["ticker", "date", "ingestion_date"])
    .withColumn("ingestion_date", F.to_date("ingestion_date"))
)

# 3) Rename mandatory columns (at least two required by challenge)
renamed_df = (
    clean_df.withColumnRenamed("date", "reference_date")
    .withColumnRenamed("open", "opening_price")
    .withColumnRenamed("high", "highest_price")
    .withColumnRenamed("low", "lowest_price")
    .withColumnRenamed("close", "closing_price")
    .withColumnRenamed("adj_close", "adjusted_closing_price")
    .withColumnRenamed("volume", "traded_volume")
)

# 4) Time-based calculations: price diff, pct change, moving avg 7d
w_ticker_date = Window.partitionBy("ticker").orderBy("reference_date")
w_7d = Window.partitionBy("ticker").orderBy("reference_date").rowsBetween(-6, 0)

enriched_df = (
    renamed_df.withColumn("prev_close", F.lag("closing_price", 1).over(w_ticker_date))
    .withColumn("price_diff_prev_day", F.col("closing_price") - F.col("prev_close"))
    .withColumn(
        "pct_change_prev_day",
        F.when(F.col("prev_close").isNull() | (F.col("prev_close") == 0), None).otherwise(
            (F.col("price_diff_prev_day") / F.col("prev_close")) * 100
        ),
    )
    .withColumn("moving_avg_7d", F.avg("closing_price").over(w_7d))
    .withColumn("year", F.year("reference_date"))
    .withColumn("month", F.month("reference_date"))
    .drop("prev_close")
)

# 5) Monthly aggregation to satisfy grouping/summarization requirement
monthly_df = (
    enriched_df.groupBy("ticker", "year", "month")
    .agg(
        F.avg("closing_price").alias("avg_monthly_close"),
        F.max("highest_price").alias("max_monthly_high"),
        F.min("lowest_price").alias("min_monthly_low"),
        F.sum("traded_volume").alias("sum_monthly_volume"),
    )
    .withColumn("process_date", F.lit(process_date))
)

# 6) Write refined daily partitioned by date + ticker
refined_daily_path = f"{refined_s3_path}/daily"
(
    enriched_df.repartition("ticker", "year", "month")
    .write.mode("append")
    .format("parquet")
    .partitionBy("ticker", "year", "month")
    .save(refined_daily_path)
)

# 7) Write refined monthly partitioned by ticker/year/month
refined_monthly_path = f"{refined_s3_path}/monthly"
(
    monthly_df.repartition("ticker", "year", "month")
    .write.mode("append")
    .format("parquet")
    .partitionBy("ticker", "year", "month")
    .save(refined_monthly_path)
)

# 8) Update Glue Catalog automatically via sink
sink_daily = glue_context.getSink(
    connection_type="s3",
    path=refined_daily_path,
    enableUpdateCatalog=True,
    updateBehavior="UPDATE_IN_DATABASE",
    partitionKeys=["ticker", "year", "month"],
)
sink_daily.setCatalogInfo(catalogDatabase=database, catalogTableName=glue_table_daily)
sink_daily.setFormat("glueparquet")
sink_daily.writeFrame(DynamicFrame.fromDF(enriched_df, glue_context, "dyf_daily"))

sink_monthly = glue_context.getSink(
    connection_type="s3",
    path=refined_monthly_path,
    enableUpdateCatalog=True,
    updateBehavior="UPDATE_IN_DATABASE",
    partitionKeys=["ticker", "year", "month"],
)
sink_monthly.setCatalogInfo(catalogDatabase=database, catalogTableName=glue_table_monthly)
sink_monthly.setFormat("glueparquet")
sink_monthly.writeFrame(DynamicFrame.fromDF(monthly_df, glue_context, "dyf_monthly"))

job.commit()
