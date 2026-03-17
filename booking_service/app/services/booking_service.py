from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Booking, BookingStatus


class BookingService:
    def __init__(self, session: Session):
        self.session = session

    def create_booking(
        self,
        booking_id: UUID,
        user_id: UUID,
        flight_id: UUID,
        passenger_name: str,
        passenger_email: str,
        seat_count: int,
        total_price,
    ) -> Booking:
        booking = Booking(
            id=booking_id,
            user_id=user_id,
            flight_id=flight_id,
            passenger_name=passenger_name,
            passenger_email=passenger_email,
            seat_count=seat_count,
            total_price=total_price,
            status=BookingStatus.CONFIRMED,
        )
        self.session.add(booking)
        self.session.commit()
        self.session.refresh(booking)
        return booking

    def get_booking(self, booking_id: UUID | str) -> Booking | None:
        return self.session.get(Booking, booking_id)

    def list_bookings(self, user_id: UUID | str) -> list[Booking]:
        stmt = (
            select(Booking)
            .where(Booking.user_id == user_id)
            .order_by(Booking.created_at.desc())
        )
        return list(self.session.execute(stmt).scalars().all())

    def cancel_booking(self, booking: Booking) -> Booking:
        booking.status = BookingStatus.CANCELLED
        self.session.commit()
        self.session.refresh(booking)
        return booking
