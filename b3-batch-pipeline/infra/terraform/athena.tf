resource "aws_athena_workgroup" "b3_workgroup" {
  name = "tc-b3-athena-wg"

  configuration {
    enforce_workgroup_configuration    = false
    publish_cloudwatch_metrics_enabled = true

    result_configuration {
      output_location = "s3://${local.bucket_name}/${var.athena_results_prefix}"
    }
  }
}
