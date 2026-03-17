from concurrent import futures

import grpc

import flight_service_pb2_grpc
from app.db.session import Base, engine
from app.grpc.auth_interceptor import ApiKeyAuthInterceptor
from app.grpc.service import FlightServiceGrpc


def serve():
    Base.metadata.create_all(bind=engine)

    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10),
        interceptors=[ApiKeyAuthInterceptor()],
    )
    flight_service_pb2_grpc.add_FlightServiceServicer_to_server(
        FlightServiceGrpc(),
        server,
    )
    server.add_insecure_port("[::]:50051")
    server.start()
    print("Flight Service gRPC server started on port 50051")
    server.wait_for_termination()


if __name__ == "__main__":
    serve()
