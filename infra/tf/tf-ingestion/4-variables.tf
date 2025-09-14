variable "aws_region" {
  description = "AWS region"
  type        = string
}

variable "project_name" {
  description = "Resource name prefix"
  type        = string
}

variable "account_id" {
  description = "AWS Account ID"
  type        = string
}


variable "opensearch_domain_endpoint" {
  description = "OpenSearch domain endpoint"
  type        = string
}

variable "sg_id" {
  description = "Security Group ID"
  type        = string
}
variable "vpc_id" {
  description = "VPC ID"
  type        = string
}
variable "subnet_a" {
  description = "Subnet A ID"
  type        = string
}
variable "subnet_b" {
  description = "Subnet B ID"
  type        = string
}

variable "private_subnet_ids" {
  description = "List of private subnet IDs"
  type        = list(string)
}
