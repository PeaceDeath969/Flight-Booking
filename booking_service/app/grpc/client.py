import os
from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import UUID

import grpc
from google.protobuf.timestamp_pb2 import Timestamp

import flight_service_pb2
import flight_service_pb2_grpc
from app.grpc.auth import get_grpc_metadata
from app.grpc.circuit_breaker import CircuitBreaker, CircuitBreakerOpenError
from app.grpc.retry import grpc_call_with_retry

circuit_breaker = CircuitBreaker()


def timestamp_to_datetime(value: Timestamp) -> datetime:
    return value.ToDatetime().replace(tzinfo=timezone.utc)


def date_to_timestamp(value) -> Timestamp:
    ts = Timestamp()
    dt = datetime(value.year, value.month, value.day, tzinfo=timezone.utc)
    ts.FromDatetime(dt)
    return ts


class FlightGrpcClient:
    def __init__(self):
        self.host = os.getenv("FLIGHT_SERVICE_HOST", "flight-service")
        self.port = os.getenv("FLIGHT_SERVICE_PORT", "50051")

    @contextmanager
    def _stub(self):
        channel = grpc.insecure_channel(f"{self.host}:{self.port}")
        try:
            yield flight_service_pb2_grpc.FlightServiceStub(channel)
        finally:
            channel.close()

    def _execute(self, rpc_name: str, request):
        circuit_breaker.before_call()
        try:
            with self._stub() as stub:
                rpc_method = getattr(stub, rpc_name)
                response = grpc_call_with_retry(
                    rpc_method,
                    request,
                    metadata=get_grpc_metadata(),
                )
        except grpc.RpcError as exc:
            circuit_breaker.record_failure(exc.code())
            raise
        else:
            circuit_breaker.record_success()
            return response

    def search_flights(self, origin: str, destination: str, date_value=None):
        request = flight_service_pb2.SearchFlightsRequest(
            origin=origin,
            destination=destination,
        )

        if date_value is not None:
            request.date.CopyFrom(date_to_timestamp(date_value))

        response = self._execute("SearchFlights", request)
        return [self._flight_to_dict(item) for item in response.flights]

    def get_flight(self, flight_id: UUID | str):
        request = flight_service_pb2.GetFlightRequest(flight_id=str(flight_id))
        response = self._execute("GetFlight", request)
        return self._flight_to_dict(response.flight)

    def reserve_seats(self, booking_id: UUID | str, flight_id: UUID | str, seat_count: int):
        request = flight_service_pb2.ReserveSeatsRequest(
            booking_id=str(booking_id),
            flight_id=str(flight_id),
            seat_count=seat_count,
        )
        response = self._execute("ReserveSeats", request)
        return self._reservation_to_dict(response.reservation)

    def release_reservation(self, booking_id: UUID | str):
        request = flight_service_pb2.ReleaseReservationRequest(
            booking_id=str(booking_id),
        )
        response = self._execute("ReleaseReservation", request)
        return self._reservation_to_dict(response.reservation)

    @staticmethod
    def _flight_to_dict(flight):
        return {
            "id": flight.id,
            "airline": flight.airline,
            "flight_number": flight.flight_number,
            "origin": flight.origin,
            "destination": flight.destination,
            "departure_time": timestamp_to_datetime(flight.departure_time),
            "arrival_time": timestamp_to_datetime(flight.arrival_time),
            "total_seats": flight.total_seats,
            "available_seats": flight.available_seats,
            "price": flight.price,
            "status": flight_service_pb2.FlightStatus.Name(flight.status),
            "created_at": timestamp_to_datetime(flight.created_at),
            "updated_at": timestamp_to_datetime(flight.updated_at),
        }

    @staticmethod
    def _reservation_to_dict(reservation):
        return {
            "id": reservation.id,
            "booking_id": reservation.booking_id,
            "flight_id": reservation.flight_id,
            "seat_count": reservation.seat_count,
            "status": flight_service_pb2.ReservationStatus.Name(reservation.status),
            "created_at": timestamp_to_datetime(reservation.created_at),
            "updated_at": timestamp_to_datetime(reservation.updated_at),
        }
