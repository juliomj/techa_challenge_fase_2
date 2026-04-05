terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

locals {
  bucket_name      = "tc-b3-batch-data-${var.bucket_suffix}"
  refined_s3_path  = "s3://${local.bucket_name}/${var.refined_prefix}"
  glue_script_path = "s3://${local.bucket_name}/${var.glue_script_s3_key}"
}
