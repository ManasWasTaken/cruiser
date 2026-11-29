.DEFAULT_GOAL := help
.PHONY: help up down logs ps dev doctor stop

help:
	@printf '%s\n' \
		'make up      Start the whole app in Docker (http://localhost:8080)' \
		'make down    Stop the Docker app (data is kept)' \
		'make logs    Follow the Docker logs' \
		'make ps      Show the Docker services and their health' \
		'make dev     Start the local development stack (backend on :8000, frontend on :5173)' \
		'make doctor  Check local development prerequisites' \
		'make stop    Stop the local PostgreSQL and Redis containers'

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f

ps:
	docker compose ps

dev:
	@bash scripts/dev.sh start

doctor:
	@bash scripts/dev.sh doctor

stop:
	@bash scripts/dev.sh stop
