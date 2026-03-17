import os
import threading
import time

import grpc


class CircuitBreakerOpenError(Exception):
    pass


class CircuitBreaker:
    def __init__(self):
        self.failure_threshold = int(os.getenv("CB_FAILURE_THRESHOLD", "3"))
        self.open_timeout_seconds = int(os.getenv("CB_OPEN_TIMEOUT_SECONDS", "15"))

        self._lock = threading.Lock()
        self._state = "CLOSED"
        self._failure_count = 0
        self._opened_at = None
        self._half_open_in_flight = False

    @property
    def state(self) -> str:
        with self._lock:
            return self._state

    def before_call(self):
        with self._lock:
            if self._state == "OPEN":
                if self._opened_at is not None and (time.time() - self._opened_at) >= self.open_timeout_seconds:
                    self._state = "HALF_OPEN"
                    self._half_open_in_flight = False
                    print("circuit breaker transition OPEN -> HALF_OPEN", flush=True)
                else:
                    raise CircuitBreakerOpenError("flight service temporarily unavailable")

            if self._state == "HALF_OPEN":
                if self._half_open_in_flight:
                    raise CircuitBreakerOpenError("flight service temporarily unavailable")
                self._half_open_in_flight = True

    def record_success(self):
        with self._lock:
            previous_state = self._state
            self._failure_count = 0
            self._opened_at = None
            self._half_open_in_flight = False
            self._state = "CLOSED"

            if previous_state != "CLOSED":
                print(f"circuit breaker transition {previous_state} -> CLOSED", flush=True)

    def record_failure(self, code):
        with self._lock:
            retryable_failure = code in {
                grpc.StatusCode.UNAVAILABLE,
                grpc.StatusCode.DEADLINE_EXCEEDED,
            }

            if not retryable_failure:
                return

            if self._state == "HALF_OPEN":
                self._state = "OPEN"
                self._opened_at = time.time()
                self._half_open_in_flight = False
                self._failure_count = self.failure_threshold
                print("circuit breaker transition HALF_OPEN -> OPEN", flush=True)
                return

            self._failure_count += 1

            if self._state == "CLOSED" and self._failure_count >= self.failure_threshold:
                self._state = "OPEN"
                self._opened_at = time.time()
                self._half_open_in_flight = False
                print("circuit breaker transition CLOSED -> OPEN", flush=True)
