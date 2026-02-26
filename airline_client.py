import httpx
from config import AIRLINE_API_BASE_URL, AIRLINE_API_KEY


class AirlineAPIClient:
    """
    HTTP client for the airline REST API.
    Configure AIRLINE_API_BASE_URL in your .env to point at your real backend.
    """

    def __init__(self) -> None:
        self.base_url = AIRLINE_API_BASE_URL.rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {AIRLINE_API_KEY}",
            "Content-Type": "application/json",
        }

    async def get_booking(
        self,
        pnr: str,
        passenger_name: str,
        flight_number: str,
        email: str,
    ) -> dict:
        """
        Look up a booking by PNR, passenger name, flight number, and email.

        Expected response shape:
        {
            "pnr": "ABC123",
            "passenger_name": "Jane Doe",
            "flight_number": "AA456",
            "email": "jane@example.com",
            "origin": "JFK",
            "destination": "LAX",
            "departure_time": "2024-12-25T14:30:00Z",   # ISO 8601 UTC
            "arrival_time": "2024-12-25T17:45:00Z",
            "seat": "14A",
            "booking_class": "Economy"
        }
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/bookings/lookup",
                headers=self.headers,
                params={
                    "pnr": pnr,
                    "passenger_name": passenger_name,
                    "flight_number": flight_number,
                    "email": email,
                },
                timeout=10.0,
            )
            response.raise_for_status()
            return response.json()

    async def search_flights(
        self,
        origin: str,
        destination: str,
        date: str,
    ) -> list[dict]:
        """
        Search for available flights between two airports on a given date.

        Expected response shape (list of flights):
        [
            {
                "flight_number": "AA789",
                "origin": "JFK",
                "destination": "LAX",
                "departure_time": "2024-12-26T08:00:00Z",
                "arrival_time": "2024-12-26T11:15:00Z",
                "available_seats": 12,
                "booking_class": "Economy"
            },
            ...
        ]
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/flights/search",
                headers=self.headers,
                params={"origin": origin, "destination": destination, "date": date},
                timeout=10.0,
            )
            response.raise_for_status()
            return response.json()

    async def rebook_flight(
        self,
        pnr: str,
        new_flight_number: str,
        passenger_email: str,
    ) -> dict:
        """
        Rebook a passenger onto a new flight.

        Expected response shape:
        {
            "success": true,
            "new_pnr": "XYZ789",           # may be same or new PNR
            "new_flight_number": "AA789",
            "confirmation_number": "CONF-001",
            "message": "Rebooking confirmed."
        }
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/bookings/rebook",
                headers=self.headers,
                json={
                    "pnr": pnr,
                    "new_flight_number": new_flight_number,
                    "passenger_email": passenger_email,
                },
                timeout=10.0,
            )
            response.raise_for_status()
            return response.json()
