variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "sa-east-1"
}

variable "project_name" {
  description = "Project name prefix"
  type        = string
  default     = "tc-b3-batch"
}

variable "bucket_suffix" {
  description = "Unique suffix for bucket naming"
  type        = string
}

variable "glue_database_name" {
  description = "Glue catalog database"
  type        = string
  default     = "b3_analytics_db"
}

variable "glue_job_name" {
  description = "Glue ETL job name"
  type        = string
  default     = "tc-b3-refined-job"
}

variable "lambda_function_name" {
  description = "Lambda name"
  type        = string
  default     = "tc-b3-start-glue-job"
}

variable "raw_prefix" {
  description = "Raw prefix in S3"
  type        = string
  default     = "raw/b3_quotes"
}

variable "refined_prefix" {
  description = "Refined prefix in S3"
  type        = string
  default     = "refined/b3_quotes"
}

variable "lambda_zip_path" {
  description = "Path to Lambda deployment zip"
  type        = string
  default     = "../../dist/lambda_trigger_glue.zip"
}

variable "glue_script_s3_key" {
  description = "Glue script key under scripts/"
  type        = string
  default     = "scripts/glue/glue_etl_b3_refined.py"
}

variable "athena_results_prefix" {
  description = "Athena query results prefix"
  type        = string
  default     = "athena/results/"
}
