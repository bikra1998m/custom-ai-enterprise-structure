# Variables for Custom AI Terraform deployment

variable "postgres_db" {
  description = "PostgreSQL database name"
  type        = string
  default     = "customai"
}

variable "postgres_user" {
  description = "PostgreSQL username"
  type        = string
  default     = "customai_user"
}

variable "postgres_password" {
  description = "PostgreSQL password"
  type        = string
  sensitive   = true
}

variable "redis_password" {
  description = "Redis password"
  type        = string
  sensitive   = true
}

variable "environment" {
  description = "Deployment environment"
  type        = string
  default     = "production"
}

variable "spring_memory" {
  description = "Spring Boot service memory limit"
  type        = number
  default     = 512
}

variable "python_memory" {
  description = "Python AI service memory limit"
  type        = number
  default     = 2048
}