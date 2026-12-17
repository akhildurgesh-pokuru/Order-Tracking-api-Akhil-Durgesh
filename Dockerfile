
# Use Python as the base image

FROM python:3.13-slim


# Configure Python environment

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1


# Set the working directory inside the container

WORKDIR /app


# Create a non-root application user

RUN groupadd --gid 10001 appuser && \
    useradd --uid 10001 --gid 10001 \
    --create-home appuser


# Copy project configuration files

COPY pyproject.toml README.md ./


# Copy application source code

COPY src/ ./src/


# Copy the fake courier server

COPY fake_couriers/ ./fake_couriers/


# Install application dependencies

RUN python -m pip install --no-cache-dir .


# Give application ownership to the application user

RUN chown -R appuser:appuser /app


# Run the application as a non-root user

USER appuser


# Expose the FastAPI application port

EXPOSE 8000


# Check application health

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"


# Start the FastAPI application

CMD ["python", "-m", "uvicorn", "tracking_api.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
