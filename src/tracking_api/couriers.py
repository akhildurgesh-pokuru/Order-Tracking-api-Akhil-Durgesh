
"""Asynchronous gateway for courier tracking."""

import asyncio
import logging
from urllib.parse import quote

import httpx
from pydantic import ValidationError

from tracking_api.models import (
    CourierTrackingError,
    CourierTrackingResult,
    TrackingResponse,
)


logger = logging.getLogger(__name__)


COURIERS = (
    "swiftkart",
    "bluepost",
    "dashline",
)


class CourierGateway:
    """Communicate with multiple courier services."""

    def __init__(
        self,
        client: httpx.AsyncClient,
        base_url: str,
        timeout_seconds: float = 2.0,
        max_concurrency: int = 10,
    ) -> None:

        self.client = client

        self.base_url = base_url.rstrip("/")

        self.timeout_seconds = timeout_seconds

        self.semaphore = asyncio.Semaphore(
            max_concurrency
        )

    async def track_courier(
        self,
        courier: str,
        order_id: str,
    ) -> CourierTrackingResult:
        """Retrieve tracking information from one courier."""

        safe_order_id = quote(order_id, safe="")

        url = (
            f"{self.base_url}/"
            f"{courier}/tracking/{safe_order_id}"
        )

        async with self.semaphore:

            async with asyncio.timeout(
                self.timeout_seconds
            ):

                response = await self.client.get(
                    url,
                    timeout=self.timeout_seconds,
                )

                response.raise_for_status()

                data = response.json()

                return CourierTrackingResult.model_validate(
                    data
                )

    async def track_all(
        self,
        order_id: str,
    ) -> TrackingResponse:
        """Retrieve tracking from all couriers concurrently."""

        tasks = [
            self.track_courier(courier, order_id)
            for courier in COURIERS
        ]

        responses = await asyncio.gather(
            *tasks,
            return_exceptions=True,
        )

        results: list[CourierTrackingResult] = []

        errors: list[CourierTrackingError] = []

        for courier, response in zip(
            COURIERS,
            responses,
        ):

            if isinstance(
                response,
                (TimeoutError, httpx.TimeoutException),
            ):

                errors.append(
                    CourierTrackingError(
                        courier=courier,
                        reason=(
                            "timeout after "
                            f"{self.timeout_seconds:.1f}s"
                        ),
                    )
                )

            elif isinstance(
                response,
                httpx.HTTPStatusError,
            ):

                errors.append(
                    CourierTrackingError(
                        courier=courier,
                        reason=(
                            "HTTP "
                            f"{response.response.status_code}"
                        ),
                    )
                )

            elif isinstance(
                response,
                httpx.RequestError,
            ):

                errors.append(
                    CourierTrackingError(
                        courier=courier,
                        reason="courier unavailable",
                    )
                )

            elif isinstance(
                response,
                (ValidationError, ValueError),
            ):

                errors.append(
                    CourierTrackingError(
                        courier=courier,
                        reason="invalid courier response",
                    )
                )

            elif isinstance(
                response,
                CourierTrackingResult,
            ):

                results.append(response)

            elif isinstance(response, asyncio.CancelledError):

                raise response

            elif isinstance(response, Exception):

                logger.error(
                    "Unexpected courier failure: %s",
                    courier,
                    exc_info=response,
                )

                errors.append(
                    CourierTrackingError(
                        courier=courier,
                        reason="unexpected courier failure",
                    )
                )

            elif isinstance(response, BaseException):

                raise response

        return TrackingResponse(
            order_id=order_id,
            results=results,
            errors=errors,
            partial=bool(errors),
        )
