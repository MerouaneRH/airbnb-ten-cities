variable "region" {
  description = "AWS region of the project"
  type        = string
  default     = "eu-west-3"
}

variable "profile" {
  description = "Local AWS CLI profile, opened with `aws login`"
  type        = string
  default     = "airbnb"
}

variable "github_subject" {
  description = <<-EOT
    Identity that GitHub Actions presents to AWS, for the main branch only.
    Repositories created after 2026-07-15 use the format with ids:
    repo:OWNER@OWNER_ID/REPO@REPO_ID:ref:refs/heads/main
  EOT
  type        = string

  validation {
    condition     = can(regex("^repo:[^*]+@[0-9]+/[^*]+@[0-9]+:ref:refs/heads/main$", var.github_subject))
    error_message = "Expected repo:OWNER@OWNER_ID/REPO@REPO_ID:ref:refs/heads/main, without a wildcard."
  }
}

variable "alert_email" {
  description = "Address that receives the budget alert, kept in the ignored terraform.tfvars"
  type        = string
  sensitive   = true
}

variable "monthly_budget_usd" {
  description = "Monthly amount that triggers the alert"
  type        = number
  default     = 5
}
