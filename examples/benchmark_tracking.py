
"""Compare sequential and concurrent courier calls."""

import asyncio
import time

import httpx

from tracking_api.couriers import COURIERS, CourierGateway


async def main() -> None:

    async with httpx.AsyncClient() as client:

        gateway = CourierGateway(
            client=client,
            base_url="http://127.0.0.1:8001",
            timeout_seconds=2.0,
            max_concurrency=10,
        )

        order_id = "ORD-1001"

        # Sequential execution

        sequential_start = time.perf_counter()

        for courier in COURIERS:

            result = await gateway.track_courier(
                courier,
                order_id,
            )

            print(
                courier,
                result.status.value,
            )

        sequential_time = (
            time.perf_counter()
            - sequential_start
        )

        # Concurrent execution

        concurrent_start = time.perf_counter()

        tracking = await gateway.track_all(order_id)

        concurrent_time = (
            time.perf_counter()
            - concurrent_start
        )

        if tracking.partial:

            raise RuntimeError(
                "Benchmark requires all couriers to succeed"
            )

        # Display timing evidence

        print("\n--- Timing Comparison ---")

        print(
            f"Sequential time: {sequential_time:.3f}s"
        )

        print(
            f"Concurrent time: {concurrent_time:.3f}s"
        )

        speedup = sequential_time / concurrent_time

        improvement = (
            1 - concurrent_time / sequential_time
        ) * 100

        print(
            f"Speedup: {speedup:.2f}x"
        )

        print(
            f"Time reduction: {improvement:.2f}%"
        )


if __name__ == "__main__":

    asyncio.run(main())
