# Outputs for Custom AI Terraform deployment

output "network_name" {
  description = "Docker network name"
  value       = docker_network.customai_network.name
}

output "postgres_connection" {
  description = "PostgreSQL connection string"
  value       = "postgresql://${var.postgres_user}:${var.postgres_password}@${docker_container.postgres.name}:5432/${var.postgres_db}"
  sensitive   = true
}

output "redis_connection" {
  description = "Redis connection string"
  value       = "redis://:${var.redis_password}@${docker_container.redis.name}:6379/0"
  sensitive   = true
}

output "chroma_url" {
  description = "ChromaDB URL"
  value       = "http://${docker_container.chroma.name}:8000"
}