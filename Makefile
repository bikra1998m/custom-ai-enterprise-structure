.PHONY: help build up down logs clean test deploy setup dev prod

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

setup:
	@echo "Setting up Custom AI..."
	chmod +x setup.sh
	./setup.sh

build:
	docker-compose build --no-cache

up:
	docker-compose up -d

down:
	docker-compose down

dev:
	ENVIRONMENT=development SPRING_PROFILES_ACTIVE=dev docker-compose up

prod:
	ENVIRONMENT=production SPRING_PROFILES_ACTIVE=prod docker-compose up -d

logs:
	docker-compose logs -f

logs-spring:
	docker-compose logs -f spring-boot-service

logs-python:
	docker-compose logs -f python-ai-service

clean:
	docker-compose down -v --rmi all
	rm -rf storage/documents/*
	rm -rf storage/embeddings/*
	rm -rf storage/trained-models/*

test:
	cd spring-boot-service && mvn test
	cd python-ai-service && pytest

test-python:
	cd python-ai-service && pytest -v

test-spring:
	cd spring-boot-service && mvn test

deploy: setup build prod
	@echo "Deployment complete!"

health:
	@echo "Checking services health..."
	@curl -s http://localhost:8080/actuator/health | jq .
	@curl -s http://localhost:8000/health | jq .

migrate:
	cd spring-boot-service && mvn flyway:migrate

rebuild-spring:
	docker-compose build spring-boot-service
	docker-compose up -d spring-boot-service

rebuild-python:
	docker-compose build python-ai-service
	docker-compose up -d python-ai-service

download-models:
	docker-compose exec python-ai-service python -c "from services.model_loader import ModelLoader; ModelLoader().download_all()"

backup:
	docker-compose exec postgres pg_dump -U customai_user customai > backup_$(shell date +%Y%m%d_%H%M%S).sql

restore:
	docker-compose exec -T postgres psql -U customai_user customai < $(FILE)