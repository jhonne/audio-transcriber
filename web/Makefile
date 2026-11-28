# Audio Transcriber Web - Makefile

.PHONY: help install dev stop backend frontend test clean

# Default target
help:
	@echo "Audio Transcriber Web - Available commands:"
	@echo ""
	@echo "  make install      Install all dependencies (backend + frontend)"
	@echo "  make stop         Stop backend and frontend services"
	@echo "  make dev          Run both backend and frontend in dev mode"
	@echo "  make backend      Run FastAPI backend only (port 8001)"
	@echo "  make frontend     Run Vite frontend only (port 4000)"
	@echo "  make test         Run frontend tests"
	@echo "  make clean        Clean build artifacts and caches"
	@echo "  make build        Build frontend for production"
	@echo ""

# Python interpreter with whisperx/torch available
PROJECT_ROOT := $(shell cd .. && pwd)
PYTHON := $(PROJECT_ROOT)/.venv/bin/python
UVICORN := $(PROJECT_ROOT)/.venv/bin/uvicorn

# Install all dependencies
install:
	@echo "Installing backend dependencies..."
	uv pip install -r backend/requirements.txt
	@echo ""
	@echo "Installing frontend dependencies..."
	cd frontend && npm install

# Stop backend and frontend processes
stop:
	@echo "Stopping services..."
	@-pkill -9 -f "uvicorn main:app" 2>/dev/null || true
	@-pkill -9 -f "vite" 2>/dev/null || true
	@-fuser -k 8001/tcp 2>/dev/null || true
	@-fuser -k 4000/tcp 2>/dev/null || true
	@sleep 2
	@echo "Done."

# Run both backend and frontend
dev: stop
	@echo ""
	@echo "=========================================="
	@echo "  Backend:  http://localhost:8001"
	@echo "  Frontend: http://localhost:4000"
	@echo "  API Docs: http://localhost:8001/docs"
	@echo "  Logs:     /tmp/backend.log | /tmp/frontend.log"
	@echo "=========================================="
	@echo ""
	@echo "Starting backend (port 8001)..."
	cd backend && $(UVICORN) main:app --reload --host 0.0.0.0 --port 8001 > /tmp/backend.log 2>&1 &
	@sleep 2
	@echo "Starting frontend (port 4000)..."
	cd frontend && npm run dev > /tmp/frontend.log 2>&1 &
	@sleep 1
	@echo ""
	@echo "Services started! Open http://localhost:4000 in browser"

# Run FastAPI backend
backend:
	@echo "Starting FastAPI backend on http://localhost:8001"
	@echo "API docs at http://localhost:8001/docs"
	cd backend && $(UVICORN) main:app --reload --host 0.0.0.0 --port 8001

# Run Vite frontend
frontend:
	@echo "Starting Vite frontend on http://localhost:4000"
	cd frontend && npm run dev

# Build frontend for production
build:
	cd frontend && npm run build

# Run frontend tests
test:
	cd frontend && npm test

# Clean build artifacts
clean:
	@echo "Cleaning backend..."
	cd backend && rm -rf __pycache__ .pytest_cache *.db uploads/*
	@echo "Cleaning frontend..."
	cd frontend && rm -rf dist node_modules/.vite
	@echo "Done."

# Database
db-reset:
	cd backend && rm -f jobs.db && $(PYTHON) -c "from database import init_db; init_db()"

# Backend shell
shell:
	cd backend && $(PYTHON) -c "from main import app; print('FastAPI app loaded')"

# Format code
fmt:
	@echo "Formatting Python..."
	cd backend && $(PYTHON) -m black . 2>/dev/null || true
	@echo "Formatting JavaScript..."
	cd frontend && npx prettier --write src/