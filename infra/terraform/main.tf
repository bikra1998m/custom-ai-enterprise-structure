# Terraform configuration for Custom AI deployment

terraform {
  required_version = ">= 1.0.0"

  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

provider "docker" {
  host = "unix:///var/run/docker.sock"
}

# Network
resource "docker_network" "customai_network" {
  name   = "customai-network"
  driver = "bridge"
}

# PostgreSQL
resource "docker_image" "postgres" {
  name = "postgres:15-alpine"
}

resource "docker_container" "postgres" {
  name  = "customai-postgres"
  image = docker_image.postgres.image_id

  env = [
    "POSTGRES_DB=${var.postgres_db}",
    "POSTGRES_USER=${var.postgres_user}",
    "POSTGRES_PASSWORD=${var.postgres_password}"
  ]

  ports {
    internal = 5432
    external = 5432
  }

  volumes {
    volume_name    = docker_volume.postgres_data.name
    container_path = "/var/lib/postgresql/data"
  }

  networks_advanced {
    name = docker_network.customai_network.name
  }

  healthcheck {
    test     = ["CMD-SHELL", "pg_isready -U ${var.postgres_user} -d ${var.postgres_db}"]
    interval = "10s"
    timeout  = "5s"
    retries  = 5
  }

  memory = 256
}

# Redis
resource "docker_image" "redis" {
  name = "redis:7-alpine"
}

resource "docker_container" "redis" {
  name  = "customai-redis"
  image = docker_image.redis.image_id

  command = [
    "redis-server",
    "--requirepass", var.redis_password,
    "--maxmemory", "128mb",
    "--maxmemory-policy", "allkeys-lru"
  ]

  ports {
    internal = 6379
    external = 6379
  }

  volumes {
    volume_name    = docker_volume.redis_data.name
    container_path = "/data"
  }

  networks_advanced {
    name = docker_network.customai_network.name
  }

  memory = 128
}

# ChromaDB
resource "docker_image" "chroma" {
  name = "chromadb/chroma:latest"
}

resource "docker_container" "chroma" {
  name  = "customai-chroma"
  image = docker_image.chroma.image_id

  env = [
    "IS_PERSISTENT=TRUE",
    "PERSIST_DIRECTORY=/chroma/chroma",
    "ANONYMIZED_TELEMETRY=FALSE"
  ]

  ports {
    internal = 8000
    external = 8001
  }

  volumes {
    volume_name    = docker_volume.chroma_data.name
    container_path = "/chroma/chroma"
  }

  networks_advanced {
    name = docker_network.customai_network.name
  }

  memory = 512
}

# Volumes
resource "docker_volume" "postgres_data" {
  name = "customai-postgres-data"
}

resource "docker_volume" "redis_data" {
  name = "customai-redis-data"
}

resource "docker_volume" "chroma_data" {
  name = "customai-chroma-data"
}

resource "docker_volume" "storage" {
  name = "customai-storage"
}

resource "docker_volume" "models" {
  name = "customai-models"
}

# Outputs
output "postgres_host" {
  value = docker_container.postgres.name
}

output "redis_host" {
  value = docker_container.redis.name
}

output "chroma_host" {
  value = docker_container.chroma.name
}