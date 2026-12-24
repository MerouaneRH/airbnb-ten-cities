output "bucket" {
  value = aws_s3_bucket.landing.bucket
}

output "github_role_arn" {
  value = aws_iam_role.github_reader.arn
}

output "workflow_arn" {
  value = aws_sfn_state_machine.load.arn
}

output "host_key_parameter" {
  value = aws_ssm_parameter.host_key.name
}
