variable "region" {
  type        = string
  description = "AWS region"
}

variable "project_name" {
  type        = string
  description = "Prefix for resource names and the Project tag"
}

variable "vpc_cidr" {
  type = string
}

variable "public_subnet_cidr" {
  type = string
}

variable "my_ip_cidr" {
  type        = string
  description = "Your public IP as a /32, used for SSH and HTTP"
}

variable "key_name" {
  type        = string
  description = "Existing EC2 key pair name"
}

variable "instance_type" {
  type = string
}

variable "root_volume_size" {
  type        = number
  description = "Root volume size in GiB"
}