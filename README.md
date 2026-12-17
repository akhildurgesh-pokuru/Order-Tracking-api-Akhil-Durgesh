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


## Milestone 3 – Order Endpoints with Correct HTTP Methods and Status Codes

### Objective

Implement order creation, retrieval, listing and cancellation using an in-memory repository.

### Features Implemented

- In-memory order repository.
- Automatic sequential order ID generation.
- Internal order storage model.
- Public response model.
- Order status management using Enum.
- Order creation with HTTP 201 and Location header.
- Order retrieval with HTTP 200 and 404 handling.
- Order listing with filtering and pagination.
- X-Total-Count response header.
- Order cancellation with HTTP 204.
- Cancellation conflict handling with HTTP 409.
- Query parameter validation.
- Automated endpoint and repository tests.

### API Endpoints

| Method | Endpoint | Purpose | Success Code |
|---|---|---|---|
| GET | /health | Application health check | 200 |
| POST | /v1/orders | Create an order | 201 |
| GET | /v1/orders | List orders | 200 |
| GET | /v1/orders/{order_id} | Retrieve an order | 200 |
| DELETE | /v1/orders/{order_id} | Cancel an order | 204 |

### Order Statuses

- CREATED
- IN_TRANSIT
- OUT_FOR_DELIVERY
- DELIVERED
- CANCELLED

### Order Storage

Orders are stored in an in-memory Python dictionary. Data is lost when the application restarts. Order cancellation updates the status instead of permanently removing the record.

Shipment booking and courier-driven status updates will be implemented in later milestones.

### Run the Application

```bash
python -m uvicorn tracking_api.main:app --reload
```

### Create an Order

```bash
curl -i -X POST \
  'http://localhost:8000/v1/orders' \
  -H 'Content-Type: application/json' \
  -d '{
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
}'
```

Expected response: HTTP 201 Created.

```json
{
    "order_id": "ORD-1001",
    "status": "CREATED",
    "total": "499.00"
}
```

### Retrieve an Order

```bash
curl -i http://localhost:8000/v1/orders/ORD-1001
```

### Filter and Paginate Orders

```bash
curl -i 'http://localhost:8000/v1/orders?status=CREATED&limit=10&offset=0'
```

### Cancel an Order

```bash
curl -i -X DELETE http://localhost:8000/v1/orders/ORD-1001
```

### Run Tests

```bash
python -m pytest tests/test_orders.py -v
python -m pytest -q --cov=src --cov-fail-under=90
```

### Code Quality

```bash
ruff check .
black --check .
mypy src
```

### Concepts Learned

- Repository pattern
- In-memory data storage
- Request, internal and response models
- Python Enum
- HTTP POST, GET and DELETE methods
- Path parameters and query parameters
- Filtering and pagination
- Response headers
- HTTPException
- HTTP status codes
- Pytest fixtures and monkeypatch
- Idempotent cancellation

### Next Milestone

M4 – Settings, Dependency Injection and API Key Security.


## Milestone 4 – Settings, Dependency Injection and API Key Security

### Objective

Implement centralized application configuration, dependency injection and API key authentication for the Unified Order Tracking API.

### Features Implemented

- Environment-based application configuration.
- Pydantic Settings for loading and validating configuration.
- Cached application settings using lru_cache.
- Secure handling of webhook secret values using SecretStr.
- Application-level repository storage.
- Dependency injection using FastAPI Depends.
- APIRouter for grouping protected endpoints.
- API key authentication using the X-API-Key request header.
- HTTP 401 responses for missing and invalid API keys.
- Swagger UI API key authentication.
- Dependency overrides for isolated testing.

### Environment Variables

| Variable | Description |
|---|---|
| API_KEYS | JSON list of valid API keys |
| COURIER_TIMEOUT_SECONDS | Configured courier request timeout |
| WEBHOOK_SECRET | Secret used for webhook verification |

Create the local environment configuration:

```bash
cp .env.example .env
```

Update the environment file with appropriate local development values. Never commit the actual .env file.

### Installation

```bash
python -m pip install -e ".[dev]"
```

### Run the Application

```bash
python -m uvicorn tracking_api.main:app --reload
```

### Public Endpoints

- GET /health
- GET /docs
- GET /openapi.json

### Protected Endpoints

| Method | Endpoint |
|---|---|
| POST | /v1/orders |
| GET | /v1/orders |
| GET | /v1/orders/{order_id} |
| DELETE | /v1/orders/{order_id} |

All protected endpoints require a valid X-API-Key header.

### Authentication Examples

Request without an API key:

```bash
curl -i http://localhost:8000/v1/orders
```

Expected response: HTTP 401 Unauthorized.

Request with a valid local development API key:

```bash
curl -i \
  -H 'X-API-Key: key-123' \
  http://localhost:8000/v1/orders
```

Expected response: HTTP 200 OK, provided key-123 is configured locally.

### Testing

```bash
python -m pytest tests/test_security.py -v
python -m pytest -q --cov=src --cov-fail-under=90
```

### Code Quality

```bash
ruff check .
black --check .
mypy src
```

### Concepts Learned

- Environment variables
- Pydantic BaseSettings
- SettingsConfigDict
- SecretStr
- Configuration caching
- Dependency injection
- Depends
- APIKeyHeader
- APIRouter
- Application state
- API key authentication
- Dependency overrides
- Pytest environment fixtures

### Security Considerations

API keys must be kept confidential and transmitted over HTTPS in production. The example keys are intended only for local development. API key authentication does not provide individual customer-level authorization.

### Next Milestone

M5 – One Error Format for Every Failure.



## Milestone 5 – One Error Format for Every Failure

### Objective

Implement centralized exception handling and a consistent JSON error contract for the Unified Order Tracking API.

### Features Implemented

- Custom domain exception hierarchy.
- OrderNotFound exception.
- InvalidOrderState exception.
- Centralized FastAPI exception handlers.
- Consistent JSON error responses.
- Pydantic request validation error formatting.
- HTTP authentication error formatting.
- Unique request ID generation for error responses.
- X-Request-ID response header for errors.
- Safe handling of unexpected backend exceptions.
- Server-side exception logging.
- Automated error contract tests.

### Standard Error Response

```json
{
    "error": {
        "code": "ORDER_NOT_FOUND",
        "message": "Order ORD-9999 not found",
        "request_id": "req-example"
    }
}
```

### Validation Error Response

```json
{
    "error": {
        "code": "VALIDATION_ERROR",
        "message": "Request validation failed",
        "details": [
            {
                "field": "phone",
                "issue": "String should match pattern"
            }
        ],
        "request_id": "req-example"
    }
}
```

### Error Codes

| HTTP Status | Error Code |
|---|---|
| 401 | UNAUTHORIZED |
| 404 | ORDER_NOT_FOUND |
| 404 | NOT_FOUND |
| 405 | METHOD_NOT_ALLOWED |
| 409 | INVALID_ORDER_STATE |
| 422 | VALIDATION_ERROR |
| 500 | INTERNAL |

### Test Missing Order

```bash
curl -i \
  -H 'X-API-Key: key-123' \
  http://localhost:8000/v1/orders/ORD-9999
```

Expected response: HTTP 404 with ORDER_NOT_FOUND.

### Security

Unexpected exceptions return a generic internal server error message. Technical stack traces are logged on the server rather than exposed to API clients.

### Run Tests

```bash
python -m pytest tests/test_errors.py -v
python -m pytest -q --cov=src --cov-fail-under=90
```

### Concepts Learned

- Exception handling
- Custom exceptions
- Domain exceptions
- Python inheritance
- Centralized exception handlers
- JSONResponse
- UUID generation
- Request state
- Application logging
- Error contracts
- Pytest monkeypatch
- Pytest caplog

### Next Milestone

M6 – Async Fan-out to Couriers with Timeouts and Partial Results.


## Milestone 6 – Async Fan-out to Couriers with Timeouts and Partial Results

### Objective

Implement asynchronous tracking across multiple courier services using HTTPX, concurrency control, timeouts and partial-result handling.

### Features Implemented

- Shared HTTPX AsyncClient.
- FastAPI application lifespan.
- Asynchronous CourierGateway.
- Concurrent tracking using asyncio.gather.
- Per-courier timeout enforcement.
- Concurrency control using asyncio.Semaphore.
- Partial tracking responses.
- X-Partial-Result response header.
- Courier HTTP and connection error handling.
- Validation of external courier responses.
- Dependency injection for the courier gateway.
- Automated tests using respx and pytest-asyncio.

### Courier Partners

- SwiftKart
- BluePost
- DashLine

### Tracking Endpoint

GET /v1/orders/{order_id}/tracking

A valid X-API-Key header is required.

### Environment Variables

| Variable | Default |
|---|---|
| COURIER_BASE_URL | http://127.0.0.1:8001 |
| COURIER_TIMEOUT_SECONDS | 2.0 |
| COURIER_MAX_CONCURRENCY | 10 |

### Run Main Application

```bash
python -m uvicorn tracking_api.main:app --reload --port 8000
```

### Run Temporary Courier Server

```bash
python -m uvicorn examples.mock_courier_server:app --port 8001
```

The temporary server provides simulated tracking information for M6 development.

### Track an Order

Create an order first, then use its generated order ID.

```bash
curl -i \
  -H 'X-API-Key: key-123' \
  http://localhost:8000/v1/orders/ORD-1001/tracking
```

### Simulate Courier Timeout

```bash
BLUEPOST_DELAY=3.0 python -m uvicorn examples.mock_courier_server:app --port 8001
```

The main application returns successful courier results and timeout information with partial=true.

### Simulate Courier HTTP Failure

```bash
BLUEPOST_FAIL=1 python -m uvicorn examples.mock_courier_server:app --port 8001
```

### Performance Benchmark

Run the courier server normally and execute:

```bash
python examples/benchmark_tracking.py
```

| Execution Mode | Expected Baseline | Actual Measured Time |
|---|---:|---|
| Sequential | Approximately 1.8 seconds | To be recorded |
| Concurrent | Approximately 0.7 seconds | To be recorded |

Expected baseline speedup: approximately 2.57x.

Replace the actual measured time column with results obtained on the development machine.

### Testing

```bash
python -m pytest tests/test_tracking.py -v
python -m pytest -q --cov=src --cov-fail-under=90
```

### Concepts Learned

- Asynchronous programming
- Coroutines
- Async and await
- asyncio.gather
- HTTPX AsyncClient
- FastAPI lifespan
- Async context managers
- Timeout handling
- Semaphore-based concurrency control
- Graceful degradation
- Partial results
- External API mocking
- Performance benchmarking

### Next Milestone

M7 – Fake Courier Server and the Blocking Trap.



## Milestone 7 – Fake Courier Server and the Blocking Trap

### Objective

Demonstrate the impact of blocking synchronous HTTP operations inside asynchronous FastAPI endpoints and compare them with thread-based and native asynchronous execution.

### Features Implemented

- Configurable fake courier server.
- Independent response delays for SwiftKart, BluePost and DashLine.
- Configurable courier failure rates.
- Fake server configuration endpoint.
- Synchronous courier tracking using requests.
- Thread-based courier tracking using asyncio.to_thread.
- Native asynchronous tracking using HTTPX.
- Protected demonstration endpoints.
- Concurrent load testing.
- Health endpoint p95 latency measurement.
- Automated tests for courier success and failure scenarios.

### Run the Main Application

```bash
python -m uvicorn tracking_api.main:app --port 8000 --workers 1
```

### Run the Fake Courier Server

```bash
python -m uvicorn fake_couriers.app:app --port 8001
```

### Fake Courier Environment Variables

| Variable | Default |
|---|---:|
| SWIFTKART_DELAY | 0.6 |
| BLUEPOST_DELAY | 0.7 |
| DASHLINE_DELAY | 0.5 |
| SWIFTKART_FAILURE_RATE | 0.0 |
| BLUEPOST_FAILURE_RATE | 0.0 |
| DASHLINE_FAILURE_RATE | 0.0 |

Failure rates range from 0.0 to 1.0.

### Experimental Endpoints

All experimental endpoints require a valid X-API-Key header and an existing order.

| Endpoint | Execution Mode |
|---|---|
| GET /v1/demo/blocking/{order_id} | Blocking synchronous requests |
| GET /v1/demo/threaded/{order_id} | asyncio.to_thread |
| GET /v1/demo/async/{order_id} | Native HTTPX AsyncClient |

The original combined tracking endpoint remains available.

The blocking endpoint is intended only for educational benchmarking.

### Run the Performance Benchmark

Ensure all courier failure rates are zero and the normal response delays are configured.

```bash
python examples/benchmark_blocking.py
```

The script creates a test order automatically, sends 20 concurrent tracking requests and measures health endpoint responsiveness.

### Performance Results

| Execution Mode | Actual Health p95 |
|---|---|
| Blocking synchronous requests | To be measured |
| asyncio.to_thread | To be measured |
| Native HTTPX AsyncClient | To be measured |

Replace these values with the measurements obtained from the benchmark.

### Key Observations

Synchronous requests inside an async endpoint block the event loop and delay unrelated requests. Moving blocking operations to worker threads improves responsiveness. Native asynchronous HTTP clients allow efficient concurrent network operations without a dedicated worker thread for each waiting operation.

### Simulate Courier Failures

```bash
BLUEPOST_FAILURE_RATE=1.0 python -m uvicorn fake_couriers.app:app --port 8001
```

### Simulate Courier Timeout

```bash
BLUEPOST_DELAY=3.0 python -m uvicorn fake_couriers.app:app --port 8001
```

### Run Tests

```bash
python -m pytest tests/test_blocking.py -v
python -m pytest -q --cov=src --cov-fail-under=90
```

### Concepts Learned

- Event loop
- Blocking I/O
- Non-blocking I/O
- Worker threads
- Thread pools
- asyncio.to_thread
- asyncio.create_task
- Native asynchronous networking
- Concurrent load testing
- Percentile latency
- p95 response time
- Configurable service simulation

### Next Milestone

M8 – Signed Webhooks and Background Processing.


## Milestone 8 – Signed Webhooks and Background Processing

### Objective

Implement secure incoming courier webhooks using HMAC-SHA256 signature verification, background processing and idempotent event handling.

### Features Implemented

- Shipment registration and AWB-to-order mapping.
- Pydantic WebhookEvent model.
- Signed courier webhook endpoint.
- HMAC-SHA256 signature generation and verification.
- Raw request body verification.
- Constant-time signature comparison using hmac.compare_digest.
- API key protection.
- FastAPI BackgroundTasks.
- HTTP 202 acknowledgement.
- Duplicate event detection.
- Automatic order status updates.
- Outdated event protection.
- Standardized error responses.
- Webhook testing script.
- Automated webhook tests.

### New Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /v1/orders/{order_id}/shipments | Register a local simulated shipment |
| POST | /v1/webhooks/courier | Receive signed courier events |

### Webhook Configuration

Configure WEBHOOK_SECRET in the local .env file.

The webhook sender and receiving application must use the same secret. Never commit the actual secret to GitHub.

### Webhook Signature

X-Signature contains sha256= followed by the hexadecimal HMAC-SHA256 digest of the exact HTTP request body.

### Sample Webhook Event

```json
{
    "event_id": "evt-501",
    "awb": "FS123456789",
    "status": "DELIVERED",
    "occurred_at": "2026-11-23T14:20:00Z"
}
```

### Testing

Create an order and register a shipment using its AWB before sending webhook events.

Send a valid webhook:

```bash
python examples/send_webhook.py
```

Generate a signature for Swagger:

```bash
python examples/send_webhook.py --sign-only
```

Send an invalid signature:

```bash
python examples/send_webhook.py --invalid-signature
```

Send a request without a signature:

```bash
python examples/send_webhook.py --missing-signature
```

Test an invalid status:

```bash
python examples/send_webhook.py --status UNKNOWN_STATUS
```

### Response Codes

| HTTP status | Description |
|---|---|
| 202 | Webhook accepted or duplicate acknowledged |
| 401 | Authentication or signature verification failed |
| 404 | Shipment not found |
| 422 | Invalid webhook event |

### Automated Tests

```bash
python -m pytest tests/test_webhooks.py -v
python -m pytest -q --cov=src --cov-fail-under=90
```

### Current Limitations

Shipment registration is simulated locally. The in-memory repository and event registry are cleared when the application restarts. BackgroundTasks is not a durable message queue. A production implementation requires persistent shipment storage, durable event processing, replay protection, comprehensive shipment status-transition rules and HTTPS.

### Concepts Learned

- Webhooks
- Polling versus event-driven communication
- HMAC-SHA256
- Shared secrets
- Raw request bodies
- Signature verification
- Idempotency
- Duplicate event detection
- Background tasks
- HTTP 202 Accepted
- Shipment tracking identifiers
- Event-driven order updates

### Next Milestone

M9 – Comprehensive API Testing. (Optional) - not mentioned in maker plane

## Milestone 10 – Request IDs, Logging and Docker

### Changes Implemented

- Added request context middleware.
- Implemented unique request ID generation.
- Added request ID propagation using contextvars.
- Added centralized application logging.
- Added processing-time response headers.
- Integrated request IDs with existing error responses.
- Added application readiness endpoint.
- Created Dockerfile with non-root execution.
- Added Docker health checks.
- Added Docker Compose support for the main API and fake courier services.
- Updated project documentation.

### Verification Checklist

- [ ] Application starts successfully.
- [ ] Request IDs appear in response headers.
- [ ] Custom request IDs are preserved.
- [ ] Processing-time headers are returned.
- [ ] Request IDs match error response bodies and logs.
- [ ] Health and readiness endpoints respond correctly.
- [ ] Docker image builds successfully.
- [ ] Containers run as non-root users.
- [ ] Both services communicate through Docker networking.
- [ ] Existing order tracking and webhook operations work.

### Scope Note

M9 automated testing and coverage verification were excluded from the current implementation plan.