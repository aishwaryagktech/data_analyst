.PHONY: install dev-backend dev-frontend dev test lint build docker-up docker-down clean

# ── Setup ──────────────────────────────────────────────────────────────────
install:
	pip install -e ".[dev]"
	cd frontend && npm install

# ── Development ────────────────────────────────────────────────────────────
dev-backend:
	uvicorn app:app --host 0.0.0.0 --port 8000 --reload

dev-frontend:
	cd frontend && npm run dev

dev-mcp:
	python mcp_servers/filesystem_server.py &
	python mcp_servers/sqlite_server.py &
	echo "MCP servers started on ports 8001, 8002"

# Run backend + frontend in parallel (requires GNU make + bash)
dev:
	@echo "Starting backend on :8000 and frontend on :5173"
	@trap 'kill 0' EXIT; \
		uvicorn app:app --host 0.0.0.0 --port 8000 --reload & \
		cd frontend && npm run dev & \
		wait

# ── Quality ────────────────────────────────────────────────────────────────
test:
	pytest tests/ -v -m "not integration"

test-all:
	pytest tests/ -v

test-cov:
	pytest tests/ --cov=agent --cov-report=term-missing --cov-report=html

lint:
	ruff check agent/ mcp_servers/ app.py
	ruff format --check agent/ mcp_servers/ app.py

format:
	ruff format agent/ mcp_servers/ app.py

# ── Build ──────────────────────────────────────────────────────────────────
build-frontend:
	cd frontend && npm run build

build-docker:
	docker build --target production -t data-analyst-agent:latest .

# ── Docker Compose ─────────────────────────────────────────────────────────
docker-up:
	docker-compose up --build

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f backend

# ── Cleanup ────────────────────────────────────────────────────────────────
clean:
	rm -rf outputs/charts/*.png outputs/history.db data/uploads/*.csv
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true
	@echo "Cleaned outputs and caches"
