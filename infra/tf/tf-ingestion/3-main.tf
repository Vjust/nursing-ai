######################################################
############# S3 bucket for input PDFs ###############
######################################################

resource "aws_s3_bucket" "pdf_in" {
  bucket        = local.input_bucket_name
  force_destroy = true
}

# Block public access (recommended)
resource "aws_s3_bucket_public_access_block" "pdf_in" {
  bucket                  = aws_s3_bucket.pdf_in.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# not needed for now.
# resource "aws_s3_bucket_policy" "pdf_in_policy" {
#   bucket = aws_s3_bucket.pdf_in.id
#   policy = jsonencode({
#     Version = "2012-10-17",
#     Statement = [
#       {
#         Effect = "Allow",
#         Principal = {"AWS": "arn:aws:iam::062025572888:root"},
#         Action = [
#           "s3:ListBucket",      # List objects in bucket
#           "s3:GetObject",      # View/download objects
#           "s3:PutObject",      # Upload objects
#           "s3:DeleteObject"    # Delete objects
#         ],
#         Resource = [
#           aws_s3_bucket.pdf_in.arn,
#           "${aws_s3_bucket.pdf_in.arn}/*"
#         ]
#       }
#     ]
#   })
# }

# Default encryption
resource "aws_s3_bucket_server_side_encryption_configuration" "pdf_in" {
  bucket = aws_s3_bucket.pdf_in.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# **Enable S3 → EventBridge**
resource "aws_s3_bucket_notification" "pdf_in_eventbridge" {
  bucket = aws_s3_bucket.pdf_in.id

  eventbridge = true
}


######################################################
############### DynamoDB for metadata ################
######################################################

resource "aws_dynamodb_table" "ingestion_log" {
  name         = "${local.name}-ingestion-log"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "checksum"
  range_key    = "file_name"

  attribute {
    name = "checksum"
    type = "S"
  }

  attribute {
    name = "file_name"
    type = "S"
  }
}

resource "aws_dynamodb_table" "embedding_table" {
  name         = "${local.name}-embedding-table"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "embedding_id"

  attribute {
    name = "embedding_id"
    type = "S"
  }
}

resource "aws_dynamodb_table" "chatbot-config" {
  name         = "${local.name}-chatbot-config"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "config_type"
  range_key    = "config_name"

  attribute {
    name = "config_type"
    type = "S"
  }

  attribute {
    name = "config_name"
    type = "S"
  }
}

resource "aws_dynamodb_table" "chatbot-conversations" {
  name         = "${local.name}-chatbot-conversations"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "user_id"
  range_key    = "conversation_id"

  attribute {
    name = "user_id"
    type = "S"
  }

  attribute {
    name = "conversation_id"
    type = "S"
  }
}



######################################################
########## Step Functions IAM role + policy ##########
######################################################

resource "aws_iam_role" "sfn_role" {
  name = "${local.name}-sfn-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17",
    Statement = [
      {
        Action    = "sts:AssumeRole",
        Effect    = "Allow",
        Principal = { Service = "states.amazonaws.com" }
      }
    ]
  })
}

resource "aws_iam_role_policy" "sfn_policy" {
  name = "${local.name}-sfn-policy"
  role = aws_iam_role.sfn_role.id
  policy = jsonencode({
    Version = "2012-10-17",
    Statement = [
      {
        Effect = "Allow",
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ],
        Resource = "*"
      },
      {
        Effect = "Allow",
        Action = [
          "lambda:InvokeFunction",
          "textract:StartDocumentTextDetection",
          "textract:GetDocumentTextDetection",

          "s3:GetObject"
        ],
        Resource = "*"
      }
    ]
  })
}

resource "aws_sfn_state_machine" "ingestion_pipeline" {
  name     = "${local.name}-state-machine"
  role_arn = aws_iam_role.sfn_role.arn
  definition = templatefile("${path.module}/step-functions-definition.json", {
    S3DownloadFunction         = aws_lambda_function.s3_download.function_name
    DuplicateCheckFunction     = aws_lambda_function.duplicate_check.function_name
    DocumentExtractionFunction = aws_lambda_function.document_extraction.function_name
    DynamoDBLoggerFunction     = aws_lambda_function.dynamodb_logger.function_name
    AWS_Region                 = var.aws_region
    AWS_AccountId              = var.account_id
  })
}



####################################################################################
########## EventBridge rule: filter S3 ObjectCreated *.pdf and target SFN ##########
####################################################################################

# Event pattern notes:
# - S3 must have EventBridge notifications enabled (done above)
# - Matching on both prefix & suffix in a *single field* is an OR in EventBridge.
#   For AND semantics, use additional fields or filter in Step Functions/Lambda.

resource "aws_cloudwatch_event_rule" "s3_object_created_pdf" {
  name        = "${local.name}-s3-object-created-pdf"
  description = "Trigger SFN when a .pdf is uploaded to the input bucket"

  event_pattern = jsonencode({
    source      = ["aws.s3"],
    detail-type = ["Object Created"],
    detail = {
      bucket = { name = [aws_s3_bucket.pdf_in.bucket] },
      object = {
        key = [{ suffix = ".pdf" }]
      }
    }
  })
}

# EventBridge needs a role to call Step Functions StartExecution
resource "aws_iam_role" "eventbridge_invoke_sfn_role" {
  name = "${local.name}-events-invoke-sfn-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17",
    Statement = [{
      Effect    = "Allow",
      Action    = "sts:AssumeRole",
      Principal = { Service = "events.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy" "eventbridge_invoke_sfn_policy" {
  name = "${local.name}-events-invoke-sfn-policy"
  role = aws_iam_role.eventbridge_invoke_sfn_role.id
  policy = jsonencode({
    Version = "2012-10-17",
    Statement = [{
      Effect   = "Allow",
      Action   = ["states:StartExecution"],
      Resource = aws_sfn_state_machine.ingestion_pipeline.arn
    }]
  })
}

resource "aws_cloudwatch_event_target" "to_sfn" {
  rule      = aws_cloudwatch_event_rule.s3_object_created_pdf.name
  target_id = "StartPdfPipeline"
  arn       = aws_sfn_state_machine.ingestion_pipeline.arn
  role_arn  = aws_iam_role.eventbridge_invoke_sfn_role.arn
}

######################################################
############## Lambda: Shared IAM Role ###############
######################################################

resource "aws_iam_role" "lambda_exec" {
  name = "${local.name}-lambda-exec"
  assume_role_policy = jsonencode({
    Version = "2012-10-17",
    Statement = [
      {
        Action    = "sts:AssumeRole",
        Effect    = "Allow",
        Principal = { Service = "lambda.amazonaws.com" }
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "lambda_basic_execution" {
  role       = aws_iam_role.lambda_exec.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy" "lambda_extra_perms" {
  name = "${local.name}-lambda-extra"
  role = aws_iam_role.lambda_exec.id
  policy = jsonencode({
    Version = "2012-10-17",
    Statement = [
      {
        Effect = "Allow",
        Action = [
          "s3:GetObject",
          "s3:ListBucket",
          "s3:ListBucketVersions",
          "s3:ListBucketMultipartUploads",
          "s3:GetBucketLocation"
        ],
        Resource = [
          aws_s3_bucket.pdf_in.arn,
          "${aws_s3_bucket.pdf_in.arn}/*"
        ]
      },
      {
        Effect = "Allow",
        Action = [
          "secretsmanager:GetSecretValue"
        ],
        Resource = "*"
      },
      {
        Effect = "Allow",
        Action = [
          "textract:StartDocumentTextDetection",
          "textract:GetDocumentTextDetection"
        ],
        Resource = "*"
      },
      {
        Effect = "Allow",
        Action = [
          "dynamodb:DescribeTable",
          "dynamodb:PutItem",
          "dynamodb:Scan",
          "dynamodb:Query",
          "dynamodb:GetItem",
          "dynamodb:UpdateItem",
          "dynamodb:DeleteItem",
          "s3:GetObject",
          "s3:ListBucket"
        ],
        Resource = [aws_dynamodb_table.ingestion_log.arn,
          aws_dynamodb_table.embedding_table.arn
        ]
      },
      {
        "Effect" : "Allow",
        "Action" : [
          "ec2:CreateNetworkInterface",
          "ec2:DescribeNetworkInterfaces",
          "ec2:DeleteNetworkInterface"
        ],
        "Resource" : "*"
      },
      {
        Effect = "Allow",
        Action = [
          "es:ESHttpPut",
          "es:ESHttpPost",
          "es:ESHttpGet",
          "es:ESHttpDelete"
        ],
        Resource = "*" # Replace with your OpenSearch domain ARN for tighter security
      },
      {
        Effect = "Allow",
        Action = [
          "bedrock:InvokeModel"
        ],
        Resource = "*" # Update with specific Bedrock model ARN if available
      }
    ]
  })
}


######################################################
################# Lambda Functions ###################
######################################################



resource "aws_lambda_function" "s3_download" {
  filename      = data.archive_file.s3_download.output_path
  function_name = "${local.name}-s3-download"
  role          = aws_iam_role.lambda_exec.arn
  handler       = "s3_download.lambda_handler"
  runtime       = "python3.12"
  timeout       = 900
  memory_size   = 1024

  source_code_hash = data.archive_file.s3_download.output_base64sha256
  environment {
    variables = {
      LOG_LEVEL           = "INFO"
      S3_BUCKET_NAME      = aws_s3_bucket.pdf_in.bucket
      DYNAMODB_TABLE_NAME = aws_dynamodb_table.ingestion_log.name
    }
  }

}


resource "aws_lambda_function" "duplicate_check" {
  filename      = data.archive_file.duplicate_check.output_path
  function_name = "${local.name}-duplicate-check"
  role          = aws_iam_role.lambda_exec.arn
  handler       = "duplicate_check.lambda_handler"
  runtime       = "python3.12"
  timeout       = 300

  source_code_hash = data.archive_file.duplicate_check.output_base64sha256
  environment {
    variables = {
      LOG_LEVEL           = "INFO"
      DYNAMODB_TABLE_NAME = aws_dynamodb_table.ingestion_log.name
    }
  }
}



resource "aws_lambda_function" "dynamodb_logger" {
  filename         = data.archive_file.dynamodb_logger.output_path
  function_name    = "${local.name}-dynamodb-logger"
  role             = aws_iam_role.lambda_exec.arn
  handler          = "dynamodb_logger.lambda_handler"
  runtime          = "python3.12"
  timeout          = 60
  source_code_hash = data.archive_file.dynamodb_logger.output_base64sha256

  environment {
    variables = {
      LOG_LEVEL                = "INFO"
      INGESTION_LOG_TABLE_NAME = aws_dynamodb_table.ingestion_log.name
    }
  }

}

# resource "aws_lambda_function" "opensearch_upload" {
#   filename         = data.archive_file.opensearch_upload.output_path
#   function_name    = "${local.name}-opensearch-upload"
#   role             = aws_iam_role.lambda_exec.arn
#   handler          = "opensearch_upload.lambda_handler"
#   runtime          = "python3.12"
#   timeout          = 60
#   source_code_hash = data.archive_file.opensearch_upload.output_base64sha256

#   environment {
#     variables = {
#       LOG_LEVEL                = "INFO"
#       SKIP_OPENSEARCH          = "true" # Set to "false" to enable OpenSearch upload
#       INGESTION_LOG_TABLE_NAME = aws_dynamodb_table.ingestion_log.name
#       EMBEDDING_TABLE_NAME     = aws_dynamodb_table.embedding_table.name
#     }
#   }

#   vpc_config {
#     subnet_ids         = var.private_subnet_ids
#     security_group_ids = var.sg_id_list
#   }

# }




resource "aws_lambda_function" "sftp_sync_lambda" {
  filename         = data.archive_file.sftp_sync_lambda.output_path
  function_name    = "${local.name}-sftp-sync-lambda"
  role             = aws_iam_role.lambda_exec.arn
  handler          = "sftp_sync_lambda.lambda_handler"
  runtime          = "python3.12"
  timeout          = 60
  source_code_hash = data.archive_file.sftp_sync_lambda.output_base64sha256

  environment {
    variables = {
      LOG_LEVEL                 = "INFO"
      S3_BUCKET_NAME            = aws_s3_bucket.pdf_in.bucket
      S3_BUCKET_PREFIX          = ""
      SFTP_FOLDER_NAME          = "manuals/"
      SFTP_PRIVATE_KEY_SECRETID = var.sftp_private_key
      SFTP_USERNAME_SECRETID    = var.sftp_username
      SFTP_HOSTNAME_SECRETID    = var.sftp_hostname
    }
  }
  layers = [aws_lambda_layer_version.utils_lib_layer.arn]
}



resource "aws_lambda_function" "opensearch_manager" {
  filename         = data.archive_file.opensearch_manager.output_path
  function_name    = "${local.name}-opensearch-manager"
  role             = aws_iam_role.lambda_exec.arn
  handler          = "opensearch_manager.lambda_handler"
  runtime          = "python3.12"
  timeout          = 60
  source_code_hash = data.archive_file.opensearch_manager.output_base64sha256

  environment {
    variables = {
      LOG_LEVEL = "INFO"
      OPENSEARCH_DOMAIN_ENDPOINT = var.opensearch_domain_endpoint
      OPENSEARCH_INDEX_NAME = var.opensearch_index_name
    }
  }

  vpc_config {
    subnet_ids         = var.private_subnet_ids
    security_group_ids = var.sg_id_list
  }

  layers = [aws_lambda_layer_version.utils_lib_layer.arn]


}

resource "aws_lambda_function" "document_extraction" {
  filename      = data.archive_file.document_extraction.output_path
  function_name = "${local.name}-document-extraction"
  role          = aws_iam_role.lambda_exec.arn
  handler       = "document_extraction.lambda_handler"
  runtime       = "python3.12"
  timeout       = 300

  source_code_hash = data.archive_file.document_extraction.output_base64sha256
  environment {
    variables = {
      LOG_LEVEL                  = "INFO"
      S3_BUCKET_NAME             = aws_s3_bucket.pdf_in.bucket
      OPENSEARCH_DOMAIN_ENDPOINT = var.opensearch_domain_endpoint
      OPENSEARCH_INDEX_NAME      = var.opensearch_index_name
      INGESTION_LOG_TABLE_NAME   = aws_dynamodb_table.ingestion_log.name
      EMBEDDING_TABLE_NAME       = aws_dynamodb_table.embedding_table.name
    }
  }
  layers = [aws_lambda_layer_version.document_extraction_layer.arn,
  aws_lambda_layer_version.utils_lib_layer.arn]

  vpc_config {
    subnet_ids         = var.private_subnet_ids
    security_group_ids = var.sg_id_list
  }
}


# resource "aws_lambda_function" "layer_test_lambda" {
#   filename         = data.archive_file.layer_test_lambda.output_path
#   function_name    = "${local.name}-layer-test-lambda"
#   role             = aws_iam_role.lambda_exec.arn
#   handler          = "layer_test_lambda.lambda_handler"
#   runtime          = "python3.12"
#   timeout          = 60
#   source_code_hash = data.archive_file.layer_test_lambda.output_base64sha256

#   environment {
#     variables = {
#       LOG_LEVEL = "INFO"
#     }
#   }
#   layers = [aws_lambda_layer_version.utils_lib_layer.arn]
# }
