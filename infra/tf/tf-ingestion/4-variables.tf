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

variable "sg_id_list" {
  type        = list(string)
  description = "List of security group IDs for Lambda"
}

variable "sg_id" {
  description = "Security Group"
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

variable "sftp_private_key" {
  description = "SFTP secret"
  type        = string
}

variable "sftp_username" {
  description = "SFTP username secret"
  type        = string
}

variable "sftp_hostname" {
  description = "SFTP host name secret"
  type        = string
}

variable "ingestion_log_table_name" {
  description = "Ingestion log DynamoDB table name"
  type        = string
}

variable "embedding_table_name" {
  description = "Embedding DynamoDB table name"
  type        = string
}

variable "chatbot_conversations_table_name" {
  description = "Chatbot conversations DynamoDB table name"
  type        = string
}

variable "chatbot_feedback_table_name" {
  description = "Chatbot feedback DynamoDB table name"
  type        = string
}
