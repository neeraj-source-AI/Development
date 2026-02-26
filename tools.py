import json
from datetime import datetime, timezone

from airline_client import AirlineAPIClient

_client = AirlineAPIClient()

# ---------------------------------------------------------------------------
# Tool schemas passed to the OpenAI API
# ---------------------------------------------------------------------------

TOOL_DEFINITIONS: list[dict] = [
    {
        "type": "function",
        "function": {
            "name": "lookup_booking",
            "description": (
                "Look up a passenger's booking using their PNR/booking reference, "
                "full name, flight number, and email. Returns full booking details "
                "including departure time, origin, and destination."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "pnr": {
                        "type": "string",
                        "description": "Booking reference / PNR code (e.g. ABC123).",
                    },
                    "passenger_name": {
                        "type": "string",
                        "description": "Full name of the passenger (e.g. Jane Doe).",
                    },
                    "flight_number": {
                        "type": "string",
                        "description": "The current flight number (e.g. AA456).",
                    },
                    "email": {
                        "type": "string",
                        "description": "Email address used at time of booking.",
                    },
                },
                "required": ["pnr", "passenger_name", "flight_number", "email"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_rebooking_eligibility",
            "description": (
                "Check whether a booking qualifies for rebooking. "
                "Rebooking is only allowed when the flight departs MORE than 24 hours "
                "from now. Always call this before searching for alternative flights."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "departure_time_utc": {
                        "type": "string",
                        "description": (
                            "Current departure time in ISO 8601 UTC format "
                            "(e.g. 2024-12-25T14:30:00Z)."
                        ),
                    },
                },
                "required": ["departure_time_utc"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_available_flights",
            "description": (
                "Search for available flights on a specific date between two airports. "
                "Call this only after confirming the passenger is eligible to rebook."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "origin": {
                        "type": "string",
                        "description": "IATA airport code for origin (e.g. JFK).",
                    },
                    "destination": {
                        "type": "string",
                        "description": "IATA airport code for destination (e.g. LAX).",
                    },
                    "date": {
                        "type": "string",
                        "description": "Date to search for flights (YYYY-MM-DD).",
                    },
                },
                "required": ["origin", "destination", "date"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "rebook_flight",
            "description": (
                "Rebook the passenger onto a new flight. "
                "Only call this AFTER the passenger has explicitly confirmed "
                "their chosen flight."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "pnr": {
                        "type": "string",
                        "description": "The passenger's current booking reference / PNR.",
                    },
                    "new_flight_number": {
                        "type": "string",
                        "description": "The flight number of the new flight to book onto.",
                    },
                    "passenger_email": {
                        "type": "string",
                        "description": "Passenger's email address for confirmation.",
                    },
                },
                "required": ["pnr", "new_flight_number", "passenger_email"],
            },
        },
    },
]


# ---------------------------------------------------------------------------
# Tool execution
# ---------------------------------------------------------------------------

async def execute_tool(tool_name: str, tool_args: dict) -> str:
    """Dispatch a tool call and return the result as a JSON string."""
    try:
        if tool_name == "lookup_booking":
            result = await _client.get_booking(
                pnr=tool_args["pnr"],
                passenger_name=tool_args["passenger_name"],
                flight_number=tool_args["flight_number"],
                email=tool_args["email"],
            )
            return json.dumps(result)

        elif tool_name == "check_rebooking_eligibility":
            departure_str = tool_args["departure_time_utc"].replace("Z", "+00:00")
            departure_time = datetime.fromisoformat(departure_str)
            now = datetime.now(timezone.utc)
            hours_until = (departure_time - now).total_seconds() / 3600

            if hours_until < 24:
                return json.dumps({
                    "eligible": False,
                    "hours_until_departure": round(hours_until, 1),
                    "reason": (
                        f"Rebooking is not permitted within 24 hours of departure. "
                        f"Your flight departs in approximately {hours_until:.1f} hours. "
                        "Please contact our support team for assistance."
                    ),
                })
            return json.dumps({
                "eligible": True,
                "hours_until_departure": round(hours_until, 1),
                "reason": "Rebooking is available.",
            })

        elif tool_name == "search_available_flights":
            result = await _client.search_flights(
                origin=tool_args["origin"],
                destination=tool_args["destination"],
                date=tool_args["date"],
            )
            return json.dumps(result)

        elif tool_name == "rebook_flight":
            result = await _client.rebook_flight(
                pnr=tool_args["pnr"],
                new_flight_number=tool_args["new_flight_number"],
                passenger_email=tool_args["passenger_email"],
            )
            return json.dumps(result)

        else:
            return json.dumps({"error": f"Unknown tool: {tool_name}"})

    except Exception as exc:
        return json.dumps({"error": str(exc)})
