import os


def get_grpc_metadata() -> list[tuple[str, str]]:
    api_key = os.getenv("FLIGHT_SERVICE_API_KEY", "supersecretkey")
    return [("x-api-key", api_key)]
