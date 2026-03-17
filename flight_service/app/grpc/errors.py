import grpc


def abort_invalid_argument(context: grpc.ServicerContext, message: str):
    context.abort(grpc.StatusCode.INVALID_ARGUMENT, message)


def abort_not_found(context: grpc.ServicerContext, message: str):
    context.abort(grpc.StatusCode.NOT_FOUND, message)


def abort_resource_exhausted(context: grpc.ServicerContext, message: str):
    context.abort(grpc.StatusCode.RESOURCE_EXHAUSTED, message)


def abort_failed_precondition(context: grpc.ServicerContext, message: str):
    context.abort(grpc.StatusCode.FAILED_PRECONDITION, message)