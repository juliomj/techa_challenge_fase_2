resource "aws_glue_catalog_database" "b3_database" {
  name = var.glue_database_name
}

resource "aws_glue_job" "b3_refined_job" {
  name     = var.glue_job_name
  role_arn = aws_iam_role.glue_role.arn

  command {
    script_location = local.glue_script_path
    python_version  = "3"
    name            = "glueetl"
  }

  glue_version      = "4.0"
  number_of_workers = 2
  worker_type       = "G.1X"
  timeout           = 30
  max_retries       = 1

  default_arguments = {
    "--job-language"                    = "python"
    "--enable-continuous-cloudwatch-log" = "true"
    "--enable-metrics"                  = "true"
    "--RAW_S3_PATH"                     = "s3://${local.bucket_name}/${var.raw_prefix}"
    "--REFINED_S3_PATH"                 = local.refined_s3_path
    "--GLUE_DATABASE"                   = var.glue_database_name
    "--GLUE_TABLE"                      = "b3_refined_daily"
    "--PROCESS_DATE"                    = "1970-01-01"
  }

  execution_property {
    max_concurrent_runs = 1
  }

  depends_on = [aws_s3_object.glue_script]
}
