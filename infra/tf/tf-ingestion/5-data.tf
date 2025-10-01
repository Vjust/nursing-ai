######################################################
############ Archive Lambda Functions ################
######################################################


resource "null_resource" "copy_stepfunction_definition" {
  triggers = {
    always_run = timestamp()
  }
  provisioner "local-exec" {
    command = <<EOT
      rsync -a ../../../ingestion/stepfunction/step-functions-definition.json ${path.module}/
    EOT
  }
}


resource "null_resource" "copy_document_extraction" {
  triggers = {
    always_run = timestamp()
  }
  provisioner "local-exec" {
    command = <<EOT
      rsync -a ../../../ingestion/stepfunction/src/document_extraction.py ${path.module}/lambdas/document_extraction/
      rsync -a ../../../ingestion/stepfunction/src/utils.py ${path.module}/lambdas/document_extraction/
      rsync -a ../../../ingestion/stepfunction/src/text_chunk_embedder.py ${path.module}/lambdas/document_extraction/
    EOT
  }
}
data "archive_file" "document_extraction" {
  type        = "zip"
  source_dir  = "${path.module}/lambdas/document_extraction"
  output_path = "${path.module}/lambdas/document_extraction.zip"
  depends_on  = [null_resource.copy_document_extraction]
}




resource "null_resource" "copy_duplicate_check" {
  triggers = {
    always_run = timestamp()
  }
  provisioner "local-exec" {
    command = <<EOT
      rsync -a ../../../ingestion/stepfunction/src/duplicate_check.py ${path.module}/lambdas/duplicate_check/
      rsync -a ../../../ingestion/stepfunction/src/utils.py ${path.module}/lambdas/duplicate_check/
    EOT
  }
}
data "archive_file" "duplicate_check" {
  type        = "zip"
  source_dir  = "${path.module}/lambdas/duplicate_check"
  output_path = "${path.module}/lambdas/duplicate_check.zip"
  depends_on  = [null_resource.copy_duplicate_check]
}



resource "null_resource" "copy_start_pipeline" {
  triggers = {
    always_run = timestamp()
  }
  provisioner "local-exec" {
    command = <<EOT
      rsync -a ../../../ingestion/stepfunction/src/start_pipeline.py ${path.module}/lambdas/start_pipeline/
      rsync -a ../../../ingestion/stepfunction/src/utils.py ${path.module}/lambdas/start_pipeline/
    EOT
  }
}
data "archive_file" "start_pipeline" {
  type        = "zip"
  source_dir  = "${path.module}/lambdas/start_pipeline"
  output_path = "${path.module}/lambdas/start_pipeline.zip"
  depends_on  = [null_resource.copy_start_pipeline]
}


resource "null_resource" "copy_dynamodb_logger" {
  triggers = {
    always_run = timestamp()
  }
  provisioner "local-exec" {
    command = <<EOT
      rsync -a ../../../ingestion/stepfunction/src/dynamodb_logger.py ${path.module}/lambdas/dynamodb_logger/
      rsync -a ../../../ingestion/stepfunction/src/utils.py ${path.module}/lambdas/dynamodb_logger/
    EOT
  }
}
data "archive_file" "dynamodb_logger" {
  type        = "zip"
  source_dir  = "${path.module}/lambdas/dynamodb_logger"
  output_path = "${path.module}/lambdas/dynamodb_logger.zip"
  depends_on  = [null_resource.copy_dynamodb_logger]
}

resource "null_resource" "copy_s3_download" {
  triggers = {
    always_run = timestamp()
  }
  provisioner "local-exec" {
    command = <<EOT
      rsync -a ../../../ingestion/stepfunction/src/s3_download.py ${path.module}/lambdas/s3_download/
      rsync -a ../../../ingestion/stepfunction/src/utils.py ${path.module}/lambdas/s3_download/
    EOT
  }
}
data "archive_file" "s3_download" {
  type        = "zip"
  source_dir  = "${path.module}/lambdas/s3_download"
  output_path = "${path.module}/lambdas/s3_download.zip"
  depends_on  = [null_resource.copy_s3_download]
}

resource "null_resource" "copy_opensearch_upload" {
  triggers = {
    always_run = timestamp()
  }
  provisioner "local-exec" {
    command = <<EOT
      rsync -a ../../../ingestion/stepfunction/src/opensearch_upload.py ${path.module}/lambdas/opensearch_upload/
      rsync -a ../../../ingestion/stepfunction/src/utils.py ${path.module}/lambdas/opensearch_upload/
    EOT
  }
}
data "archive_file" "opensearch_upload" {
  type        = "zip"
  source_dir  = "${path.module}/lambdas/opensearch_upload"
  output_path = "${path.module}/lambdas/opensearch_upload.zip"
  depends_on  = [null_resource.copy_opensearch_upload]
}




### Opensearch Test ############################

resource "null_resource" "copy_opensearch_manager" {
  triggers = {
    always_run = timestamp()
  }
  provisioner "local-exec" {
    command = <<EOT
      rsync -a ../../../ingestion/stepfunction/src/opensearch_manager.py ${path.module}/lambdas/opensearch_manager/
      rsync -a ../../../ingestion/stepfunction/src/utils.py ${path.module}/lambdas/opensearch_manager/
    EOT
  }
}
data "archive_file" "opensearch_manager" {
  type        = "zip"
  source_dir  = "${path.module}/lambdas/opensearch_manager"
  output_path = "${path.module}/lambdas/opensearch_manager.zip"
  depends_on  = [null_resource.copy_opensearch_manager]
}



resource "aws_lambda_layer_version" "document_extraction_layer" {
  filename    = "${path.module}/lambdas/document_extraction_layer.zip" # Path to your layer zip file
  layer_name  = "document-extraction-layer"
  description = "Dependencies for document extraction Lambda 3.5"
}

resource "aws_lambda_layer_version" "utils_lib_layer" {
  filename    = "${path.module}/lambdas/utils_lib_layer.zip" # Path to your layer zip file
  layer_name  = "utils-lib-layer"
  description = "Dependencies for utils library Lambda 2.0"
}


resource "null_resource" "copy_sftp_sync_lambda" {
  triggers = {
    always_run = timestamp()
  }
  provisioner "local-exec" {
    command = <<EOT
      rsync -a ../../../ingestion/sftp-sync/sftp_sync_lambda.py ${path.module}/lambdas/sftp_sync_lambda/
      rsync -a ../../../ingestion/sftp-sync/sftp_utils.py ${path.module}/lambdas/sftp_sync_lambda/
      rsync -a ../../../ingestion/sftp-sync/sftp_sync_process.py ${path.module}/lambdas/sftp_sync_lambda/
    EOT
  }
}
data "archive_file" "sftp_sync_lambda" {
  type        = "zip"
  source_dir  = "${path.module}/lambdas/sftp_sync_lambda"
  output_path = "${path.module}/lambdas/sftp_sync_lambda.zip"
  depends_on  = [null_resource.copy_sftp_sync_lambda]
}

# resource "aws_lambda_layer_version" "document_extraction_layer" {
#   filename            = "${path.module}/lambdas/document_extraction_layer1.zip" # Path to your layer zip file
#   layer_name          = "document-extraction-deps"
#   compatible_runtimes = ["python3.8", "python3.9", "python3.10", "python3.12"]
#   description         = "Dependencies for document extraction Lambda"
# }
