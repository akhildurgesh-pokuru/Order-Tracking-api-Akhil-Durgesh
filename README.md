# Order-Tracking-api-Akhil-Durgesh


# Unified Order Tracking API

## Project Description

The Unified Order Tracking API is a Python backend application built using FastAPI. The application provides a centralized API for creating orders, booking shipments, tracking deliveries across multiple courier partners, and receiving courier status updates.

The project aims to provide a reliable, secure and scalable order tracking service.

## Technologies Used

- Python
- FastAPI
- Uvicorn
- HTTPX
- Pytest
- Ruff
- Black
- Mypy

## Milestone 1 – Minimal FastAPI Service

### Objective

Create a basic FastAPI application with a health check endpoint, automatic API documentation and automated tests.

### Features Implemented

- FastAPI application factory
- Health check endpoint
- Swagger UI documentation
- OpenAPI JSON specification
- ReDoc documentation
- Automated API tests
- Code-quality configuration

## Project Structure

```text
src/
    tracking_api/
        __init__.py
        main.py
tests/
    test_main.py
pyproject.toml
requirements-dev.txt
.env.example
.gitignore
README.md
```

## Installation

Create a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install project dependencies:

```bash
pip install -e ".[dev]"
```

## Run the Application

```bash
uvicorn tracking_api.main:app --reload
```

## API Endpoint

### GET /health

Checks whether the application is running.

```bash
curl -i http://localhost:8000/health
```

Expected response: HTTP 200 OK

```json
{
    "status": "ok",
    "version": "0.1.0"
}
```

## API Documentation

- Swagger UI: http://localhost:8000/docs
- OpenAPI: http://localhost:8000/openapi.json
- ReDoc: http://localhost:8000/redoc

## Running Tests

```bash
pytest -v
```

## Test Coverage

```bash
pytest -q --cov=src --cov-fail-under=90
```

## Code Quality

```bash
ruff check .
black --check .
mypy src
```

## Concepts Learned

- FastAPI application setup
- HTTP GET requests
- Health check endpoints
- Application factory pattern
- Uvicorn and ASGI
- Swagger UI and OpenAPI
- Python package structure
- Automated API testing

## Next Milestone

M2 – Pydantic Models and Validation.