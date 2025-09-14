##########################################
############### General ##################
##########################################

variable "environment" {
  type    = string
  default = "dev"
}

variable "region" {
  type    = string
  default = "us-east-1"
}

variable "tags" {
  type        = map(any)
  description = "Map of Default Tags"
}


##########################################
############### Network ##################
##########################################
# variable "cidr_vpc" {
#   type        = string
#   description = "CIDR block for the VPC"
# }

variable "project_name" {
  description = "Resource name prefix"
  type        = string
  default     = "nursing-ai"
}

variable "account_id" {
  description = "AWS Account ID"
  type        = string
}

variable "private_subnets" {
  description = "List of private subnet IDs"
  type        = list(string)
}

variable "subnet_a" {
  description = "Subnet A ID"
  type        = string
}

variable "subnet_b" {
  description = "Subnet B ID"
  type        = string
}

variable "subnet_c" {
  description = "Subnet C ID"
  type        = string
}

variable "vpc_id" {
  description = "VPC ID"
  type        = string
}

variable "sg_id" {
  description = "Security Group ID"
  type        = string
}
##########################################
variable "private_subnet_ids" {
  description = "List of private subnet IDs"
  type        = list(string)

}
