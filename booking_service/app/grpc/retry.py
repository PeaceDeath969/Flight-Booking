import time

import grpc

RETRYABLE_CODES = {
    grpc.StatusCode.UNAVAILABLE,
    grpc.StatusCode.DEADLINE_EXCEEDED,
}

RETRY_DELAYS_SECONDS = [0.1, 0.2, 0.4]


def grpc_call_with_retry(func, request, metadata=None, timeout=5):
    last_error = None

    for attempt, delay in enumerate(RETRY_DELAYS_SECONDS, start=1):
        try:
            return func(request, metadata=metadata, timeout=timeout)
        except grpc.RpcError as exc:
            last_error = exc
            code = exc.code()
            print(
                f"grpc retry attempt={attempt} code={code.name}",
                flush=True,
            )

            if code not in RETRYABLE_CODES:
                raise

            if attempt == len(RETRY_DELAYS_SECONDS):
                raise

            time.sleep(delay)

    raise last_error
