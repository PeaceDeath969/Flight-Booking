from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel


class FlightResponse(BaseModel):
    id: UUID
    airline: str
    flight_number: str
    origin: str
    destination: str
    departure_time: datetime
    arrival_time: datetime
    total_seats: int
    available_seats: int
    price: Decimal
    status: str
    created_at: datetime
    updated_at: datetime