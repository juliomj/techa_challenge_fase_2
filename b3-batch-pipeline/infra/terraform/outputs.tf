output "bucket_name" {
  value = aws_s3_bucket.data_lake.bucket
}

output "lambda_name" {
  value = aws_lambda_function.start_glue.function_name
}

output "glue_job_name" {
  value = aws_glue_job.b3_refined_job.name
}

output "glue_database" {
  value = aws_glue_catalog_database.b3_database.name
}

output "athena_workgroup" {
  value = aws_athena_workgroup.b3_workgroup.name
}
