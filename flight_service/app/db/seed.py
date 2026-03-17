from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select

from app.db.models import Flight, FlightStatus
from app.db.session import SessionLocal


def seed_flights():
    with SessionLocal() as session:
        existing = session.execute(select(Flight)).scalars().first()
        if existing is not None:
            print("Seed skipped: flights already exist")
            return

        flights = [
            Flight(
                airline="Aeroflot",
                flight_number="SU1001",
                origin="SVO",
                destination="LED",
                departure_time=datetime(2026, 4, 1, 10, 0, tzinfo=timezone.utc),
                arrival_time=datetime(2026, 4, 1, 11, 30, tzinfo=timezone.utc),
                total_seats=180,
                available_seats=180,
                price=Decimal("5500.00"),
                status=FlightStatus.SCHEDULED,
            ),
            Flight(
                airline="S7",
                flight_number="S71002",
                origin="SVO",
                destination="LED",
                departure_time=datetime(2026, 4, 1, 14, 0, tzinfo=timezone.utc),
                arrival_time=datetime(2026, 4, 1, 15, 20, tzinfo=timezone.utc),
                total_seats=160,
                available_seats=160,
                price=Decimal("6200.00"),
                status=FlightStatus.SCHEDULED,
            ),
            Flight(
                airline="Pobeda",
                flight_number="DP3003",
                origin="VKO",
                destination="LED",
                departure_time=datetime(2026, 4, 1, 9, 0, tzinfo=timezone.utc),
                arrival_time=datetime(2026, 4, 1, 10, 25, tzinfo=timezone.utc),
                total_seats=189,
                available_seats=189,
                price=Decimal("4100.00"),
                status=FlightStatus.SCHEDULED,
            ),
        ]

        session.add_all(flights)
        session.commit()
        print("Seed completed")


if __name__ == "__main__":
    seed_flights()
