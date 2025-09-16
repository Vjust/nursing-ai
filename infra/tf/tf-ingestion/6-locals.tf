resource "random_id" "suffix" {
  byte_length = 4
}

locals {
  name              = "${var.project_name}-${random_id.suffix.hex}"
  input_bucket_name = "nursing-ai-dev-input-002-vj"
}
