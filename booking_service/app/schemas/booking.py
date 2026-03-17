from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr


class BookingCreateRequest(BaseModel):
    user_id: UUID
    flight_id: UUID
    passenger_name: str
    passenger_email: EmailStr
    seat_count: int


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    flight_id: UUID
    passenger_name: str
    passenger_email: EmailStr
    seat_count: int
    total_price: Decimal
    status: str
    created_at: datetime
    updated_at: datetime