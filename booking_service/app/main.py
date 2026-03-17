from fastapi import FastAPI

from app.api.bookings import router as bookings_router
from app.api.flights import router as flights_router
from app.db.session import Base, engine

app = FastAPI(title="Booking Service", version="1.0.0")

Base.metadata.create_all(bind=engine)

app.include_router(flights_router, tags=["flights"])
app.include_router(bookings_router, tags=["bookings"])


@app.get("/health")
def healthcheck():
    return {"status": "ok"}
