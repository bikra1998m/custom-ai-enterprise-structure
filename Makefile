.PHONY: help build up down logs clean test deploy setup dev prod

# Default target
help:
	@echo "Custom AI Model - Available Commands"
	@echo "======================================"
	@echo "  setup      - Initial setup (create dirs, download models)"
	@echo "  build      - Build all Docker images"
	@echo "  up         - Start all services"
	@echo "  down       - Stop all services"
	@echo "  dev        - Start in development mode"
	@echo "  prod       - Start in production mode"
	@echo "  logs       - View logs"
	@echo "  clean      - Clean up containers and volumes"
	@echo "  test       - Run all tests"
	@echo "  deploy     - Full deployment"

# Initial setup
setup:
	@echo "Setting up Custom AI..."
	chmod +x setup.sh
	./setup.sh

# Build all images
build:
	docker-compose build --no-cache

# Start services
up:
	docker-compose up -d

# Stop services
down:
	docker-compose down

# Development mode
dev:
	ENVIRONMENT=development SPRING_PROFILES_ACTIVE=dev docker-compose up

# Production mode
prod:
	ENVIRONMENT=production SPRING_PROFILES_ACTIVE=prod docker-compose up -d

# View logs
logs:
	docker-compose logs -f

# View specific service logs
logs-spring:
	docker-compose logs -f spring-boot-service

logs-python:
	docker-compose logs -f python-ai-service

# Clean everything
clean:
	docker-compose down -v --rmi all
	rm -rf storage/documents/*
	rm -rf storage/embeddings/*
	rm -rf storage/trained-models/*

# Run tests
test:
	cd spring-boot-service && mvn test
	cd python-ai-service && pytest

# Test Python only
test-python:
	cd python-ai-service && pytest -v

# Test Spring Boot only
test-spring:
	cd spring-boot-service && mvn test

# Full deployment
deploy: setup build prod
	@echo "Deployment complete!"

# Health check
health:
	@echo "Checking services health..."
	@curl -s http://localhost:8080/actuator/health | jq .
	@curl -s http://localhost:8000/health | jq .

# Database migration
migrate:
	cd spring-boot-service && mvn flyway:migrate

# Rebuild specific service
rebuild-spring:
	docker-compose build spring-boot-service
	docker-compose up -d spring-boot-service

rebuild-python:
	docker-compose build python-ai-service
	docker-compose up -d python-ai-service

# Download AI models
download-models:
	docker-compose exec python-ai-service python -c "from services.model_loader import ModelLoader; ModelLoader().download_all()"

# Backup database
backup:
	docker-compose exec postgres pg_dump -U customai_user customai > backup_$(shell date +%Y%m%d_%H%M%S).sql

# Restore database
restore:
	docker-compose exec -T postgres psql -U customai_user customai < $(FILE)