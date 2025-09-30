
resource "aws_ecr_repository" "front-end-repo" {
  name                 = "nursing-ai-dev/front-end"

  # image_scanning_configuration {
  #   scan_on_push = false
  # }
}


resource "aws_ecr_repository" "back-end-repo" {
  name                 = "nursing-ai-dev/back-end"

  # image_scanning_configuration {
  #   scan_on_push = false
  # }
}

resource "aws_ecr_repository" "ragas-repo" {
  name                 = "nursing-ai-dev/ragas"

  # image_scanning_configuration {
  #   scan_on_push = false
  # }
}


# resource "aws_ecr_repository" "ai-gmhai-repo" {
#   name                 = "ai/gmhai"

#   # image_scanning_configuration {
#   #   scan_on_push = false
#   # }
# }

# resource "aws_ecr_repository" "ai-gmhai2-repo" {
#   name                 = "ai/gmhai2"

#   # image_scanning_configuration {
#   #   scan_on_push = false
#   # }
# }
