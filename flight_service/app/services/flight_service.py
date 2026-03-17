from datetime import date, datetime, time, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Flight, FlightStatus


class FlightService:
    def __init__(self, session: Session):
        self.session = session

    def search_flights(self, origin: str, destination: str, flight_date: date | None = None) -> list[Flight]:
        stmt = select(Flight).where(
            Flight.origin == origin,
            Flight.destination == destination,
            Flight.status == FlightStatus.SCHEDULED,
        )

        if flight_date is not None:
            start_dt = datetime.combine(flight_date, time.min, tzinfo=timezone.utc)
            end_dt = datetime.combine(flight_date, time.max, tzinfo=timezone.utc)
            stmt = stmt.where(
                Flight.departure_time >= start_dt,
                Flight.departure_time <= end_dt,
            )

        stmt = stmt.order_by(Flight.departure_time.asc())
        return list(self.session.execute(stmt).scalars().all())

    def get_flight(self, flight_id: UUID | str) -> Flight | None:
        return self.session.get(Flight, flight_id)

    @staticmethod
    def make_search_cache_key(origin: str, destination: str, flight_date: date | None) -> str:
        date_part = flight_date.isoformat() if flight_date is not None else "any"
        return f"search:{origin}:{destination}:{date_part}"

    @staticmethod
    def make_flight_cache_key(flight_id: UUID | str) -> str:
        return f"flight:{flight_id}"
