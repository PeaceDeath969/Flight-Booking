from datetime import datetime

from google.protobuf.timestamp_pb2 import Timestamp

import flight_service_pb2
import flight_service_pb2_grpc
from app.cache.redis_client import delete_key, get_json, set_json
from app.db.session import SessionLocal
from app.grpc.errors import (
    abort_failed_precondition,
    abort_invalid_argument,
    abort_not_found,
    abort_resource_exhausted,
)
from app.services.flight_service import FlightService
from app.services.reservation_service import (
    FlightNotFoundError,
    InvalidFlightStateError,
    InvalidReservationStateError,
    NotEnoughSeatsError,
    ReservationNotFoundError,
    ReservationService,
)


def dt_to_timestamp(value: datetime) -> Timestamp:
    ts = Timestamp()
    ts.FromDatetime(value)
    return ts


def flight_model_to_dict(flight):
    return {
        "id": str(flight.id),
        "airline": flight.airline,
        "flight_number": flight.flight_number,
        "origin": flight.origin,
        "destination": flight.destination,
        "departure_time": flight.departure_time.isoformat(),
        "arrival_time": flight.arrival_time.isoformat(),
        "total_seats": flight.total_seats,
        "available_seats": flight.available_seats,
        "price": float(flight.price),
        "status": flight.status.value,
        "created_at": flight.created_at.isoformat(),
        "updated_at": flight.updated_at.isoformat(),
    }


def reservation_model_to_proto(reservation):
    return flight_service_pb2.SeatReservation(
        id=str(reservation.id),
        booking_id=str(reservation.booking_id),
        flight_id=str(reservation.flight_id),
        seat_count=reservation.seat_count,
        status=getattr(flight_service_pb2, reservation.status.value),
        created_at=dt_to_timestamp(reservation.created_at),
        updated_at=dt_to_timestamp(reservation.updated_at),
    )


def flight_dict_to_proto(data):
    return flight_service_pb2.Flight(
        id=data["id"],
        airline=data["airline"],
        flight_number=data["flight_number"],
        origin=data["origin"],
        destination=data["destination"],
        departure_time=dt_to_timestamp(datetime.fromisoformat(data["departure_time"])),
        arrival_time=dt_to_timestamp(datetime.fromisoformat(data["arrival_time"])),
        total_seats=data["total_seats"],
        available_seats=data["available_seats"],
        price=float(data["price"]),
        status=getattr(flight_service_pb2, data["status"]),
        created_at=dt_to_timestamp(datetime.fromisoformat(data["created_at"])),
        updated_at=dt_to_timestamp(datetime.fromisoformat(data["updated_at"])),
    )


class FlightServiceGrpc(flight_service_pb2_grpc.FlightServiceServicer):
    def SearchFlights(self, request, context):
        if not request.origin or not request.destination:
            abort_invalid_argument(context, "origin and destination are required")

        flight_date = None
        if request.HasField("date"):
            flight_date = request.date.ToDatetime().date()

        cache_key = FlightService.make_search_cache_key(
            request.origin.upper(),
            request.destination.upper(),
            flight_date,
        )
        cached = get_json(cache_key)
        if cached is not None:
            return flight_service_pb2.SearchFlightsResponse(
                flights=[flight_dict_to_proto(item) for item in cached]
            )

        with SessionLocal() as session:
            service = FlightService(session)
            flights = service.search_flights(
                origin=request.origin.upper(),
                destination=request.destination.upper(),
                flight_date=flight_date,
            )

        flights_data = [flight_model_to_dict(item) for item in flights]
        set_json(cache_key, flights_data)

        return flight_service_pb2.SearchFlightsResponse(
            flights=[flight_dict_to_proto(item) for item in flights_data]
        )

    def GetFlight(self, request, context):
        if not request.flight_id:
            abort_invalid_argument(context, "flight_id is required")

        cache_key = FlightService.make_flight_cache_key(request.flight_id)
        cached = get_json(cache_key)
        if cached is not None:
            return flight_service_pb2.GetFlightResponse(
                flight=flight_dict_to_proto(cached)
            )

        with SessionLocal() as session:
            service = FlightService(session)
            flight = service.get_flight(request.flight_id)

        if flight is None:
            abort_not_found(context, "flight not found")

        flight_data = flight_model_to_dict(flight)
        set_json(cache_key, flight_data)

        return flight_service_pb2.GetFlightResponse(
            flight=flight_dict_to_proto(flight_data)
        )

    def ReserveSeats(self, request, context):
        if not request.booking_id:
            abort_invalid_argument(context, "booking_id is required")
        if not request.flight_id:
            abort_invalid_argument(context, "flight_id is required")
        if request.seat_count <= 0:
            abort_invalid_argument(context, "seat_count must be greater than 0")

        try:
            with SessionLocal() as session:
                reservation_service = ReservationService(session)
                flight_service = FlightService(session)

                reservation = reservation_service.reserve_seats(
                    booking_id=request.booking_id,
                    flight_id=request.flight_id,
                    seat_count=request.seat_count,
                )
                flight = flight_service.get_flight(request.flight_id)
        except FlightNotFoundError:
            abort_not_found(context, "flight not found")
        except NotEnoughSeatsError:
            abort_resource_exhausted(context, "not enough seats available")
        except InvalidFlightStateError:
            abort_failed_precondition(context, "flight is not available for booking")
        else:
            if flight is not None:
                delete_key(FlightService.make_flight_cache_key(flight.id))
                delete_key(
                    FlightService.make_search_cache_key(
                        flight.origin,
                        flight.destination,
                        flight.departure_time.date(),
                    )
                )
                delete_key(
                    FlightService.make_search_cache_key(
                        flight.origin,
                        flight.destination,
                        None,
                    )
                )

            return flight_service_pb2.ReserveSeatsResponse(
                reservation=reservation_model_to_proto(reservation)
            )

    def ReleaseReservation(self, request, context):
        if not request.booking_id:
            abort_invalid_argument(context, "booking_id is required")

        try:
            with SessionLocal() as session:
                reservation_service = ReservationService(session)
                flight_service = FlightService(session)

                reservation = reservation_service.release_reservation(request.booking_id)
                flight = flight_service.get_flight(reservation.flight_id)
        except ReservationNotFoundError:
            abort_not_found(context, "reservation not found")
        except FlightNotFoundError:
            abort_not_found(context, "flight not found")
        except InvalidReservationStateError:
            abort_failed_precondition(context, "reservation is not active")
        else:
            if flight is not None:
                delete_key(FlightService.make_flight_cache_key(flight.id))
                delete_key(
                    FlightService.make_search_cache_key(
                        flight.origin,
                        flight.destination,
                        flight.departure_time.date(),
                    )
                )
                delete_key(
                    FlightService.make_search_cache_key(
                        flight.origin,
                        flight.destination,
                        None,
                    )
                )

            return flight_service_pb2.ReleaseReservationResponse(
                reservation=reservation_model_to_proto(reservation)
            )
