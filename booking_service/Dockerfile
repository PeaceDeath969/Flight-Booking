FROM python:3.12-slim

WORKDIR /app

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

COPY booking_service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY booking_service/app ./app
COPY proto ./proto

RUN python -m grpc_tools.protoc -I./proto --python_out=. --grpc_python_out=. ./proto/flight_service.proto

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
