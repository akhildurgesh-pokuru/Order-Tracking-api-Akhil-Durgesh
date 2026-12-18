
# this acts as communication layer between our application and fake api server

"""Asynchronous gateway for courier tracking."""

import asyncio
import logging
from urllib.parse import quote
import requests

import httpx
from pydantic import ValidationError

from tracking_api.models import (
    CourierTrackingError,
    CourierTrackingResult,
    TrackingResponse,
)

from tracking_api.errors import DomainError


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

        #encode the order ID - quote converts the special characters into url compatable format
        safe_order_id = quote(order_id, safe="")     


        url = (
            f"{self.base_url}/"
            f"{courier}/tracking/{safe_order_id}"
        )

        # sync with - it automaticall releases the semaphore permit when the operaiton raises or exception occurs
        async with self.semaphore:

            async with asyncio.timeout(    # Applies a deadline to the surrounding asynchronous operation
                self.timeout_seconds
            ):

                response = await self.client.get(      #Applies timeouts to network operations such as connection, reading, writing
                    url,
                    timeout=self.timeout_seconds,
                )

                response.raise_for_status()   #checks weather the external response indicates a http error

                data = response.json()

                return CourierTrackingResult.model_validate(
                    data
                )

    async def track_all(
        self,
        order_id: str,
    ) -> TrackingResponse:
        """Retrieve tracking from all couriers concurrently."""

        #create coroutine objects
        tasks = [
            self.track_courier(courier, order_id)
            for courier in COURIERS
        ]

        #executes the couries simultaneously
        responses = await asyncio.gather(
            *tasks,
            return_exceptions=True,
        )

        results: list[CourierTrackingResult] = []

        errors: list[CourierTrackingError] = []

        # zip() combines two collections element by element.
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



# Custom exception for demonstration courier failures

class CourierDemoError(DomainError):
    """Raised when an experimental courier request fails."""

    status_code = 502
    code = "COURIER_UNAVAILABLE"


# Synchronous HTTP request using requests library

def track_courier_sync(
    courier: str,
    order_id: str,
    base_url: str,
    timeout_seconds: float = 2.0,
) -> CourierTrackingResult:
    """Retrieve courier tracking using blocking HTTP calls."""

    safe_order_id = quote(order_id, safe="")

    url = (
        f"{base_url.rstrip('/')}/"
        f"{courier}/tracking/{safe_order_id}"
    )

    try:

        response = requests.get(
            url,
            timeout=timeout_seconds,
        )

        response.raise_for_status()

        data = response.json()

        return CourierTrackingResult.model_validate(
            data
        )

    except requests.Timeout as error:

        raise CourierDemoError(
            f"{courier} timed out"
        ) from error

    except requests.RequestException as error:

        raise CourierDemoError(
            f"{courier} is unavailable"
        ) from error

    except (ValidationError, ValueError) as error:

        raise CourierDemoError(
            f"{courier} returned invalid data"
        ) from error


# Execute the blocking HTTP function in a worker thread

async def track_courier_threaded(
    courier: str,
    order_id: str,
    base_url: str,
    timeout_seconds: float = 2.0,
) -> CourierTrackingResult:
    """Run synchronous courier tracking in a worker thread."""

    result = await asyncio.to_thread(
        track_courier_sync,
        courier,
        order_id,
        base_url,
        timeout_seconds,
    )

    return result

