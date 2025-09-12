
resource "aws_ecr_repository" "test-repo" {
  name                 = "grady-tf-test"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = false
  }
}
