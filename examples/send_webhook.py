
import argparse
import json

import httpx

from tracking_api.config import get_settings
from tracking_api.webhooks import generate_signature


# Main application webhook URL

WEBHOOK_URL = (
    "http://127.0.0.1:8000/v1/webhooks/courier"
)


# Main function

def main() -> None:
    """Generate and send a signed webhook event."""

    # Define command-line arguments

    parser = argparse.ArgumentParser(
        description="Send a test courier webhook"
    )

    parser.add_argument(
        "--event-id",
        default="evt-501",
    )

    parser.add_argument(
        "--awb",
        default="FS123456789",
    )

    parser.add_argument(
        "--status",
        default="DELIVERED",
    )

    parser.add_argument(
        "--occurred-at",
        default="2026-11-23T14:20:00Z",
    )

    parser.add_argument(
        "--invalid-signature",
        action="store_true",
    )

    parser.add_argument(
        "--missing-signature",
        action="store_true",
    )

    parser.add_argument(
        "--sign-only",
        action="store_true",
    )

    args = parser.parse_args()

    # Load application configuration

    settings = get_settings()

    # Create webhook event data

    event = {
        "event_id": args.event_id,
        "awb": args.awb,
        "status": args.status,
        "occurred_at": args.occurred_at,
    }

    # Convert JSON into exact request bytes

    raw_body = json.dumps(
        event,
        indent=4,
        ensure_ascii=False,
    ).encode("utf-8")

    # Generate the correct HMAC signature

    signature = generate_signature(
        raw_body=raw_body,
        secret=(
            settings.webhook_secret
            .get_secret_value()
        ),
    )

    # Simulate an incorrect signature

    if args.invalid_signature:

        signature = "sha256=invalid-signature"

    # Create HTTP request headers

    headers = {
        "Content-Type": "application/json",
        "X-API-Key": settings.api_keys[0],
    }

    if not args.missing_signature:

        headers["X-Signature"] = signature

    # Print request information

    print("\n--- Webhook Request Body ---\n")

    print(raw_body.decode("utf-8"))

    print("\n--- X-Signature ---\n")

    print(
        headers.get("X-Signature", "(missing)")
    )

    # Only generate signature for Swagger testing

    if args.sign_only:

        return

    # Send webhook to our FastAPI application

    response = httpx.post(
        WEBHOOK_URL,
        content=raw_body,
        headers=headers,
        timeout=10.0,
    )

    # Display HTTP response

    print("\n--- Server Response ---\n")

    print("Status Code:", response.status_code)

    try:

        print(
            json.dumps(
                response.json(),
                indent=4,
            )
        )

    except ValueError:

        print(response.text)


# Execute the script

if __name__ == "__main__":

    main()
