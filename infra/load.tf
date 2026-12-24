# One workflow downloads the source files listed in config/files.yml, each file once.

locals {
  source = yamldecode(file("${path.module}/../config/files.yml"))

  files = flatten([
    for city, details in local.source.cities : [
      for version in details.versions : [
        for kind in ["listings", "calendar"] : {
          city    = city
          folder  = details.folder
          version = version
          kind    = kind
        }
      ]
    ]
  ])
}

# Secret used to replace the host ids. It is generated during apply and written to AWS only:
# an ephemeral value is stored neither in the Terraform state nor in the plan.
# Never increase the version: hosts would get new keys and could not be followed over time.
ephemeral "aws_secretsmanager_random_password" "host_key" {
  password_length     = 64
  exclude_punctuation = true
}

resource "aws_ssm_parameter" "host_key" {
  name             = "/airbnb-ten-cities/host-key"
  description      = "Secret that turns host ids into stable pseudonyms"
  type             = "SecureString"
  value_wo         = ephemeral.aws_secretsmanager_random_password.host_key.random_password
  value_wo_version = 1
}

# Download function

data "archive_file" "download" {
  type        = "zip"
  source_dir  = "${path.module}/../src/download"
  output_path = "${path.module}/.build/download.zip"
  excludes    = ["__pycache__"]
}

data "aws_iam_policy_document" "lambda_trust" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

data "aws_iam_policy_document" "download" {
  statement {
    sid       = "SeeWhatIsStored"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.landing.arn]
  }

  statement {
    sid       = "StoreFiles"
    actions   = ["s3:GetObject", "s3:PutObject"]
    resources = ["${aws_s3_bucket.landing.arn}/landing/*"]
  }

  statement {
    sid       = "ReadHostKey"
    actions   = ["ssm:GetParameter"]
    resources = [aws_ssm_parameter.host_key.arn]
  }

  statement {
    sid       = "WriteLogs"
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.download.arn}:*"]
  }
}

resource "aws_iam_role" "download" {
  name               = "airbnb-ten-cities-download"
  description        = "Lets the download function write to the landing folder"
  assume_role_policy = data.aws_iam_policy_document.lambda_trust.json
}

resource "aws_iam_role_policy" "download" {
  name   = "download"
  role   = aws_iam_role.download.id
  policy = data.aws_iam_policy_document.download.json
}

resource "aws_cloudwatch_log_group" "download" {
  name              = "/aws/lambda/airbnb-ten-cities-download"
  retention_in_days = 30
}

resource "aws_lambda_function" "download" {
  function_name    = "airbnb-ten-cities-download"
  description      = "Stores one source file, without the personal data"
  role             = aws_iam_role.download.arn
  runtime          = "python3.12"
  architectures    = ["arm64"]
  handler          = "handler.handler"
  filename         = data.archive_file.download.output_path
  source_code_hash = data.archive_file.download.output_base64sha256
  memory_size      = 1769 # the smallest size with a full processor
  timeout          = 600

  environment {
    variables = {
      BUCKET             = aws_s3_bucket.landing.bucket
      HOST_KEY_PARAMETER = aws_ssm_parameter.host_key.name
      SOURCE_URL         = local.source.base_url
    }
  }

  depends_on = [aws_cloudwatch_log_group.download, aws_iam_role_policy.download]
}

# Workflow

data "aws_iam_policy_document" "workflow_trust" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["states.amazonaws.com"]
    }
  }
}

data "aws_iam_policy_document" "workflow" {
  statement {
    actions   = ["lambda:InvokeFunction"]
    resources = [aws_lambda_function.download.arn]
  }
}

resource "aws_iam_role" "workflow" {
  name               = "airbnb-ten-cities-workflow"
  description        = "Lets the workflow call the download function"
  assume_role_policy = data.aws_iam_policy_document.workflow_trust.json
}

resource "aws_iam_role_policy" "workflow" {
  name   = "call-download"
  role   = aws_iam_role.workflow.id
  policy = data.aws_iam_policy_document.workflow.json
}

resource "aws_sfn_state_machine" "load" {
  name     = "airbnb-ten-cities-load"
  role_arn = aws_iam_role.workflow.arn

  # Started with {} it loads every file of config/files.yml.
  # Started with {"files": [...]} it loads only those.
  definition = jsonencode({
    Comment       = "Store each source file once"
    QueryLanguage = "JSONata"
    StartAt       = "FilesGiven"
    States = {
      FilesGiven = {
        Type    = "Choice"
        Choices = [{ Condition = "{% $exists($states.input.files) %}", Next = "EachFile" }]
        Default = "AllFiles"
      }
      AllFiles = {
        Type   = "Pass"
        Output = { files = local.files }
        Next   = "EachFile"
      }
      EachFile = {
        Type           = "Map"
        Items          = "{% $states.input.files %}"
        MaxConcurrency = 5
        ItemProcessor = {
          ProcessorConfig = { Mode = "INLINE" }
          StartAt         = "Download"
          States = {
            Download = {
              Type     = "Task"
              Resource = "arn:aws:states:::lambda:invoke"
              Arguments = {
                FunctionName = aws_lambda_function.download.arn
                Payload      = "{% $states.input %}"
              }
              Output = "{% $states.result.Payload %}"
              Retry = [{
                ErrorEquals = [
                  "DownloadInterrupted",
                  "Lambda.ServiceException",
                  "Lambda.AWSLambdaException",
                  "Lambda.SdkClientException",
                  "Lambda.TooManyRequestsException",
                ]
                IntervalSeconds = 10
                MaxAttempts     = 3
                BackoffRate     = 3
                JitterStrategy  = "FULL"
              }]
              Catch = [{
                ErrorEquals = ["States.ALL"]
                Output = {
                  city    = "{% $states.input.city %}"
                  version = "{% $states.input.version %}"
                  kind    = "{% $states.input.kind %}"
                  status  = "failed"
                  error   = "{% $states.errorOutput.Error %}"
                }
                Next = "Failed"
              }]
              End = true
            }
            Failed = { Type = "Pass", End = true }
          }
        }
        Next = "EverythingStored"
      }
      EverythingStored = {
        Type    = "Choice"
        Choices = [{ Condition = "{% $count($states.input[status = 'failed']) = 0 %}", Next = "Done" }]
        Default = "FilesMissing"
      }
      Done = { Type = "Succeed" }
      FilesMissing = {
        Type  = "Fail"
        Error = "FilesMissing"
        Cause = "{% $join($states.input[status = 'failed'].(city & ' ' & version & ' ' & kind & ': ' & error), ', ') %}"
      }
    }
  })
}
