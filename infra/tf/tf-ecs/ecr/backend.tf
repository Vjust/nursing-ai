
terraform {
  backend "s3" {
    bucket       = "nursing-ai-tfstate"
    key          = "ECR/terraform-tfstate-file"
    use_lockfile = "true"
    region       = "us-east-1"
  }
}
