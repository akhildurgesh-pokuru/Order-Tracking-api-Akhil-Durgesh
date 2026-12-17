import asyncio
import random
import os

from fastapi import FastAPI, HTTPException

app = FastAPI(
    title="Fake courier server",
    description="Simulates swiftkart, bluepost, and dashline"
)

#loads configuration and courier response delays
#the funciton reads the env variable, 
# if the varibale ais not present it will take the default value waht we assigned to them
DELAYS = {
    "swiftkart": float(os.getenv("SWIFTKART_DELAY", "0.6")),
    "bluepost": float(os.getenv("BLUEPOST_DEPLAY", "0.7")),
    "dashline": float(os.getenv("DASHLINE_DELAY", "0.5"))
}

#load configuration and courier failure rates

FAILURE_RATES = {
    "swiftkart": float(
        os.getenv("SWIFTKART_FAILURE_RATE", "0.0")
    ),
    "bluepost": float(
        os.getenv("BLUEPOST_FAILURE_RATE", "0.0")
    ),
    "dashline": float(
        os.getenv("DASHLINE_FAILURE_RATE", "0.0")
    ),
}

# validating courier configuration

for courier, delay in DELAYS.items():
    if delay < 0:
        raise ValueError(
            f"{courier} delay cannot be negative"
        )


for courier, rate in FAILURE_RATES.items():

    if not 0.0 <= rate <= 1.0:
        raise ValueError(
            f"{courier} failure rate should be betweeen 0 and 1"
        )


# Define simulated tracking statuses
STATUSES = {
    "swiftkart": "IN_TRANSIT",
    "bluepost": "CREATED",
    "dashline": "OUT_FOR _DELIVERY",
}


#define simlated traking timestamps
# these are the last updates
LAST_UPDATES = {
    "swiftkart": "2026-11-22T09:30:00Z",
    "bluepost": "2026-11-22T10:15:00Z",
    "dashline": "2026-11-22T11:05:00Z",
}

# GET - Check fake courier server health

@app.get("/health")
async def health() -> dict[str, str]:
    """Check whether the fake courier server is running."""

    return {
        "status": "ok",
        "service": "fake-couriers",
    }


# GET - Retrieve courier configuration

@app.get("/config")
async def get_config() -> dict[str, dict[str, float]]:
    """Return the simulated courier configuration."""

    return {
        "delays": DELAYS,
        "failure_rates": FAILURE_RATES,
    }


# GET - Retrieve tracking information

@app.get("/{courier}/tracking/{order_id}")
async def get_tracking(
    courier: str,
    order_id: str,
) -> dict[str, str]:
    """Simulate a courier tracking response."""

    # Check whether the courier exists

    if courier not in DELAYS:

        raise HTTPException(
            status_code=404,
            detail="Unknown courier",
        )

    # Simulate network response delay

    await asyncio.sleep(
        DELAYS[courier]
    )

    # Simulate occasional courier failures

    if random.random() < FAILURE_RATES[courier]:

        raise HTTPException(
            status_code=503,
            detail=f"{courier} temporarily unavailable",
        )

    # Return simulated tracking information

    return {
        "courier": courier,
        "status": STATUSES[courier],
        "last_update": LAST_UPDATES[courier],
    }

