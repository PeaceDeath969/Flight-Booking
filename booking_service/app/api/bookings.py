from decimal import Decimal
from uuid import UUID, uuid4

import grpc
from fastapi import APIRouter, HTTPException, Query

from app.db.models import BookingStatus
from app.db.session import SessionLocal
from app.grpc.circuit_breaker import CircuitBreakerOpenError
from app.grpc.client import FlightGrpcClient
from app.schemas.booking import BookingCreateRequest, BookingResponse
from app.services.booking_service import BookingService

router = APIRouter()
grpc_client = FlightGrpcClient()


@router.post("/bookings", response_model=BookingResponse)
def create_booking(payload: BookingCreateRequest):
    if payload.seat_count <= 0:
        raise HTTPException(status_code=400, detail="seat_count must be greater than 0")

    try:
        flight = grpc_client.get_flight(payload.flight_id)
        reservation_booking_id = uuid4()
        grpc_client.reserve_seats(
            booking_id=reservation_booking_id,
            flight_id=payload.flight_id,
            seat_count=payload.seat_count,
        )
    except CircuitBreakerOpenError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except grpc.RpcError as exc:
        if exc.code() == grpc.StatusCode.NOT_FOUND:
            raise HTTPException(status_code=404, detail=exc.details())
        if exc.code() == grpc.StatusCode.RESOURCE_EXHAUSTED:
            raise HTTPException(status_code=409, detail=exc.details())
        if exc.code() == grpc.StatusCode.INVALID_ARGUMENT:
            raise HTTPException(status_code=400, detail=exc.details())
        if exc.code() == grpc.StatusCode.UNAUTHENTICATED:
            raise HTTPException(status_code=502, detail="flight service authentication failed")
        raise HTTPException(status_code=502, detail=exc.details())

    total_price = Decimal(str(flight["price"])) * payload.seat_count

    with SessionLocal() as session:
        service = BookingService(session)
        booking = service.create_booking(
            booking_id=reservation_booking_id,
            user_id=payload.user_id,
            flight_id=payload.flight_id,
            passenger_name=payload.passenger_name,
            passenger_email=payload.passenger_email,
            seat_count=payload.seat_count,
            total_price=total_price,
        )
        return booking


@router.get("/bookings/{booking_id}", response_model=BookingResponse)
def get_booking(booking_id: UUID):
    with SessionLocal() as session:
        service = BookingService(session)
        booking = service.get_booking(booking_id)

        if booking is None:
            raise HTTPException(status_code=404, detail="booking not found")

        return booking


@router.post("/bookings/{booking_id}/cancel", response_model=BookingResponse)
def cancel_booking(booking_id: UUID):
    with SessionLocal() as session:
        service = BookingService(session)
        booking = service.get_booking(booking_id)

        if booking is None:
            raise HTTPException(status_code=404, detail="booking not found")

        if booking.status != BookingStatus.CONFIRMED:
            raise HTTPException(status_code=400, detail="only confirmed bookings can be cancelled")

        try:
            grpc_client.release_reservation(booking_id)
        except CircuitBreakerOpenError as exc:
            raise HTTPException(status_code=503, detail=str(exc))
        except grpc.RpcError as exc:
            if exc.code() == grpc.StatusCode.NOT_FOUND:
                raise HTTPException(status_code=404, detail=exc.details())
            if exc.code() == grpc.StatusCode.INVALID_ARGUMENT:
                raise HTTPException(status_code=400, detail=exc.details())
            raise HTTPException(status_code=502, detail=exc.details())

        booking = service.cancel_booking(booking)
        return booking


@router.get("/bookings", response_model=list[BookingResponse])
def list_bookings(user_id: UUID = Query(...)):
    with SessionLocal() as session:
        service = BookingService(session)
        return service.list_bookings(user_id)
