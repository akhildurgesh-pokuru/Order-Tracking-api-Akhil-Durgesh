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

## Milestone 2 – Pydantic Models and Validation

### Objective

Implement request models and data validation for the Unified Order Tracking API using Pydantic.

### Features Implemented

- Address model with address and pincode validation.
- OrderItem model with product quantity and price validation.
- OrderCreate model with nested address and order items.
- Indian mobile number validation using regular expressions.
- Payment mode validation using Literal.
- Accurate monetary calculations using Decimal.
- Automatic order total calculation.
- Model-level validation for COD and PREPAID payment modes.
- POST endpoint for validating order requests.
- Automated tests for model validation and HTTP responses.

### Validation Rules

| Field | Validation |
|---|---|
| Customer name | 2–60 characters |
| Phone | 10 digits, starting with 6–9 |
| Address | 3–120 characters |
| City | Minimum 2 characters |
| Pincode | 6 digits, nonzero first digit |
| Quantity | 1–20 |
| Unit price | Greater than zero, maximum 2 decimal places |
| Items | Minimum one item |
| Payment mode | COD or PREPAID |
| COD amount | Required for COD and must equal order total |
| PREPAID | COD amount field must be absent |

### API Endpoint

POST /v1/orders

The endpoint currently validates order information and calculates the order total. Persistent order storage and order ID generation will be implemented in M3.

Successful validation returns HTTP 200. Invalid requests return HTTP 422.

### Sample Request

```json
{
    "customer_name": "Asha",
    "phone": "9876543210",
    "address": {
        "line1": "12 Anna Salai",
        "city": "Chennai",
        "pincode": "600002"
    },
    "items": [
        {
            "sku": "SKU-1",
            "qty": 2,
            "unit_price": "249.50"
        }
    ],
    "payment_mode": "COD",
    "cod_amount": "499.00"
}
```

### Run the Application

```bash
python -m uvicorn tracking_api.main:app --reload
```

Swagger documentation: http://localhost:8000/docs

### Run Tests

```bash
python -m pytest tests/test_models.py -v
python -m pytest -q --cov=src --cov-fail-under=90
```

### Code Quality

```bash
ruff check .
black --check .
mypy src
```

### Concepts Learned

- Pydantic BaseModel and Field
- Nested models
- Regular expressions
- Literal and Decimal data types
- Optional fields
- Model-level validation
- Python properties
- JSON request body parsing
- Model serialization and deserialization
- Pytest parameterization
- HTTP 422 validation errors

### Next Milestone

M3 – Order Endpoints with Correct HTTP Methods and Status Codes.