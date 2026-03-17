from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Flight, FlightStatus, ReservationStatus, SeatReservation


class FlightNotFoundError(Exception):
    pass


class ReservationNotFoundError(Exception):
    pass


class NotEnoughSeatsError(Exception):
    pass


class InvalidFlightStateError(Exception):
    pass


class InvalidReservationStateError(Exception):
    pass


class ReservationService:
    def __init__(self, session: Session):
        self.session = session

    def reserve_seats(self, booking_id: UUID | str, flight_id: UUID | str, seat_count: int) -> SeatReservation:
        existing = self.session.execute(
            select(SeatReservation).where(SeatReservation.booking_id == booking_id)
        ).scalar_one_or_none()

        if existing is not None:
            return existing

        flight = self.session.execute(
            select(Flight)
            .where(Flight.id == flight_id)
            .with_for_update()
        ).scalar_one_or_none()

        if flight is None:
            raise FlightNotFoundError()

        if flight.status != FlightStatus.SCHEDULED:
            raise InvalidFlightStateError()

        if flight.available_seats < seat_count:
            raise NotEnoughSeatsError()

        flight.available_seats -= seat_count

        reservation = SeatReservation(
            booking_id=booking_id,
            flight_id=flight.id,
            seat_count=seat_count,
            status=ReservationStatus.ACTIVE,
        )
        self.session.add(reservation)
        self.session.commit()
        self.session.refresh(reservation)
        return reservation

    def release_reservation(self, booking_id: UUID | str) -> SeatReservation:
        reservation = self.session.execute(
            select(SeatReservation)
            .where(SeatReservation.booking_id == booking_id)
            .with_for_update()
        ).scalar_one_or_none()

        if reservation is None:
            raise ReservationNotFoundError()

        if reservation.status != ReservationStatus.ACTIVE:
            raise InvalidReservationStateError()

        flight = self.session.execute(
            select(Flight)
            .where(Flight.id == reservation.flight_id)
            .with_for_update()
        ).scalar_one_or_none()

        if flight is None:
            raise FlightNotFoundError()

        flight.available_seats += reservation.seat_count
        reservation.status = ReservationStatus.RELEASED

        self.session.commit()
        self.session.refresh(reservation)
        return reservation
