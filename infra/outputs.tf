output "bucket" {
  value = aws_s3_bucket.landing.bucket
}

output "github_role_arn" {
  value = aws_iam_role.github_reader.arn
}
