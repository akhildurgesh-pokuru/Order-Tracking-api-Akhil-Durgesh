
import asyncio
import math
import statistics
import time

import httpx


# Main application configuration

BASE_URL = "http://127.0.0.1:8000"

HEADERS = {
    "X-API-Key": "key-123",
}

CONCURRENT_REQUESTS = 20

HEALTH_REQUESTS = 20


# Create an order for benchmarking

async def create_test_order(
    client: httpx.AsyncClient,
) -> str:
    """Create a valid order for the performance benchmark."""

    order_data = {
        "customer_name": "Benchmark User",
        "phone": "9876543210",
        "address": {
            "line1": "MG Road",
            "city": "Vijayawada",
            "pincode": "520001",
        },
        "items": [
            {
                "sku": "SKU-BENCHMARK",
                "qty": 2,
                "unit_price": "500.00",
            }
        ],
        "payment_mode": "PREPAID",
    }

    response = await client.post(
        f"{BASE_URL}/v1/orders",
        headers=HEADERS,
        json=order_data,
    )

    response.raise_for_status()

    return str(response.json()["order_id"])


# Calculate percentile using nearest-rank method

def percentile(
    values: list[float],
    percentage: float,
) -> float:
    """Calculate the requested percentile."""

    if not values:
        raise ValueError("No latency measurements")

    sorted_values = sorted(values)

    rank = math.ceil(
        len(sorted_values) * percentage / 100
    )

    index = max(0, rank - 1)

    return sorted_values[index]


# Send an individual tracking request

async def send_tracking_request(
    client: httpx.AsyncClient,
    mode: str,
    order_id: str,
) -> int:
    """Send a tracking request and return its status code."""

    response = await client.get(
        f"{BASE_URL}/v1/demo/{mode}/{order_id}",
        headers=HEADERS,
    )

    return response.status_code


# Measure the response time of the health endpoint

async def measure_health(
    client: httpx.AsyncClient,
) -> float:
    """Measure health endpoint latency in milliseconds."""

    start = time.perf_counter()

    response = await client.get(
        f"{BASE_URL}/health"
    )

    response.raise_for_status()

    end = time.perf_counter()

    return (end - start) * 1000


# Send health probes during the tracking workload

async def collect_health_measurements(
    client: httpx.AsyncClient,
) -> list[float]:
    """Measure health latency using staggered requests."""

    async def probe(index: int) -> float:

        # Stagger health requests by 25 milliseconds

        await asyncio.sleep(index * 0.025)

        return await measure_health(client)

    return await asyncio.gather(
        *[
            probe(index)
            for index in range(HEALTH_REQUESTS)
        ]
    )


# Benchmark one execution approach

async def benchmark_mode(
    tracking_client: httpx.AsyncClient,
    health_client: httpx.AsyncClient,
    mode: str,
    order_id: str,
) -> dict[str, float]:
    """Measure health responsiveness during tracking load."""

    print(f"\nTesting mode: {mode}")

    start = time.perf_counter()

    # Schedule 20 concurrent tracking requests

    tracking_tasks = [
        asyncio.create_task(
            send_tracking_request(
                tracking_client,
                mode,
                order_id,
            )
        )
        for _ in range(CONCURRENT_REQUESTS)
    ]

    # Allow tracking requests to begin

    await asyncio.sleep(0.05)

    # Schedule health probes while tracking is in progress

    health_task = asyncio.create_task(
        collect_health_measurements(
            health_client
        )
    )

    # Collect all tracking and health measurements

    tracking_statuses, latencies = await asyncio.gather(
        asyncio.gather(*tracking_tasks),
        health_task,
    )

    elapsed = time.perf_counter() - start

    # Verify all tracking requests completed successfully

    successful = sum(
        status == 200
        for status in tracking_statuses
    )

    failed = len(tracking_statuses) - successful

    print(f"Successful tracking requests: {successful}")
    print(f"Failed tracking requests: {failed}")

    if failed:
        raise RuntimeError(
            "Benchmark requires successful courier responses"
        )

    # Calculate health endpoint latency metrics

    result = {
        "minimum": min(latencies),
        "average": statistics.mean(latencies),
        "p50": statistics.median(latencies),
        "p95": percentile(latencies, 95),
        "maximum": max(latencies),
        "total_seconds": elapsed,
    }

    print(
        f"Health average: {result['average']:.2f} ms"
    )

    print(
        f"Health p95: {result['p95']:.2f} ms"
    )

    print(
        f"Total duration: {elapsed:.2f} seconds"
    )

    return result


# Main benchmark function

async def main() -> None:
    """Compare blocking, threaded and native async execution."""

    # Use separate clients so tracking requests do not
    # occupy the connection pool used for health checks.

    limits = httpx.Limits(
        max_connections=100,
        max_keepalive_connections=50,
    )

    async with (
        httpx.AsyncClient(
            timeout=120.0,
            limits=limits,
        ) as tracking_client,

        httpx.AsyncClient(
            timeout=120.0,
            limits=limits,
        ) as health_client,
    ):

        # Create a fresh order automatically

        order_id = await create_test_order(
            tracking_client
        )

        print(f"Benchmark order: {order_id}")

        # Warm up the health endpoint

        await health_client.get(
            f"{BASE_URL}/health"
        )

        # Run all three execution modes

        results = {}

        for mode in [
            "blocking",
            "threaded",
            "async",
        ]:

            results[mode] = await benchmark_mode(
                tracking_client,
                health_client,
                mode,
                order_id,
            )

            # Small gap between experiments

            await asyncio.sleep(0.5)

        # Display final performance comparison

        print("\n--- Final Benchmark Results ---")

        print(
            f"{'Mode':<12}"
            f"{'Average':>12}"
            f"{'P95':>12}"
            f"{'Maximum':>12}"
        )

        for mode, result in results.items():

            print(
                f"{mode:<12}"
                f"{result['average']:>10.2f}ms"
                f"{result['p95']:>10.2f}ms"
                f"{result['maximum']:>10.2f}ms"
            )

        print("\nP95 improvement compared to blocking:")

        blocking_p95 = results["blocking"]["p95"]

        for mode in ["threaded", "async"]:

            improvement = (
                blocking_p95 / results[mode]["p95"]
            )

            print(
                f"{mode}: {improvement:.2f}x"
            )


# Execute the benchmark

if __name__ == "__main__":

    asyncio.run(main())
