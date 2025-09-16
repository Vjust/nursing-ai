terraform {
  backend "s3" {
    bucket         = "nursing-ai-tfstate-vj"
    key            = "dev01/ingestion-core/terraform.tfstate"
    region         = "us-east-1"
    dynamodb_table = "nursing-ai-tfstate-locks"
    encrypt        = true
  }
}
