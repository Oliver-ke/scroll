variable "project_name" {
  description = "Project name used for resource naming"
  type        = string
  default     = "scroll"
}

variable "aws_region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "eu-west-1"
}

variable "container_cpu" {
  description = "Fargate task CPU units (1024 = 1 vCPU)"
  type        = number
  default     = 1024
}

variable "container_memory" {
  description = "Fargate task memory in MiB"
  type        = number
  default     = 2048
}

variable "container_port" {
  description = "Port the Chainlit app listens on"
  type        = number
  default     = 8000
}

variable "scale_down_minutes" {
  description = "Minutes of inactivity before scaling to zero"
  type        = number
  default     = 20
}

variable "anthropic_api_key" {
  description = "Anthropic API key"
  type        = string
  sensitive   = true
  default = "REPLACE_ME"
}

variable "google_api_key" {
  description = "Google Gemini API key"
  type        = string
  sensitive   = true
  default = "REPLACE_ME"
}

variable "tavily_api_key" {
  description = "Tavily API key"
  type        = string
  sensitive   = true
  default = "REPLACE_ME"
}

variable "chainlit_auth_secret" {
  description = "Chainlit auth secret for JWT signing"
  type        = string
  sensitive   = true
  default = "REPLACE_ME"
}

variable "chat_password" {
  description = "Password for Chainlit login"
  type        = string
  sensitive   = true
  default = "REPLACE_ME"
}
