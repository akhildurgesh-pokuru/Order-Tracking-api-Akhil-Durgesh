
"""Temporary courier server for M6 development."""

import asyncio
import os

from fastapi import FastAPI, HTTPException


app = FastAPI(
    title="Mock Courier Server",
    description="Simulates three courier partners",
)


DELAYS = {
    "swiftkart": 0.6,
    "bluepost": float(
        os.getenv("BLUEPOST_DELAY", "0.7")
    ),
    "dashline": 0.5,
}


STATUSES = {
    "swiftkart": "IN_TRANSIT",
    "bluepost": "CREATED",
    "dashline": "OUT_FOR_DELIVERY",
}


LAST_UPDATES = {
    "swiftkart": "2026-11-22T09:30:00Z",
    "bluepost": "2026-11-22T10:15:00Z",
    "dashline": "2026-11-22T11:05:00Z",
}


@app.get("/health")
async def health() -> dict[str, str]:

    return {"status": "ok"}


@app.get("/{courier}/tracking/{order_id}")
async def get_tracking(
    courier: str,
    order_id: str,
) -> dict[str, str]:

    if courier not in DELAYS:

        raise HTTPException(
            status_code=404,
            detail="Unknown courier",
        )

    await asyncio.sleep(
        DELAYS[courier]
    )

    if (
        courier == "bluepost"
        and os.getenv("BLUEPOST_FAIL") == "1"
    ):

        raise HTTPException(
            status_code=503,
            detail="Courier temporarily unavailable",
        )

    return {
        "courier": courier,
        "status": STATUSES[courier],
        "last_update": LAST_UPDATES[courier],
    }
