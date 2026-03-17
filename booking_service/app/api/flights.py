from datetime import date
from uuid import UUID

import grpc
from fastapi import APIRouter, HTTPException, Query

from app.grpc.circuit_breaker import CircuitBreakerOpenError
from app.grpc.client import FlightGrpcClient

router = APIRouter()
grpc_client = FlightGrpcClient()


@router.get("/flights")
def search_flights(
    origin: str = Query(..., min_length=3, max_length=3),
    destination: str = Query(..., min_length=3, max_length=3),
    date_value: date | None = Query(None, alias="date"),
):
    try:
        return grpc_client.search_flights(
            origin=origin.upper(),
            destination=destination.upper(),
            date_value=date_value,
        )
    except CircuitBreakerOpenError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except grpc.RpcError as exc:
        raise HTTPException(status_code=502, detail=exc.details())


@router.get("/flights/{flight_id}")
def get_flight(flight_id: UUID):
    try:
        return grpc_client.get_flight(flight_id)
    except CircuitBreakerOpenError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except grpc.RpcError as exc:
        if exc.code() == grpc.StatusCode.NOT_FOUND:
            raise HTTPException(status_code=404, detail=exc.details())
        raise HTTPException(status_code=502, detail=exc.details())
