import os

import grpc


class ApiKeyAuthInterceptor(grpc.ServerInterceptor):
    def intercept_service(self, continuation, handler_call_details):
        metadata = dict(handler_call_details.invocation_metadata or [])
        expected_api_key = os.getenv("FLIGHT_SERVICE_API_KEY", "supersecretkey")
        provided_api_key = metadata.get("x-api-key")

        if provided_api_key != expected_api_key:
            def abort_handler(request, context):
                context.abort(grpc.StatusCode.UNAUTHENTICATED, "Invalid API key")

            return grpc.unary_unary_rpc_method_handler(abort_handler)

        return continuation(handler_call_details)