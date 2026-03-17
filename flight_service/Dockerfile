FROM python:3.12-slim

WORKDIR /app

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

COPY flight_service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY flight_service/app ./app
COPY proto ./proto

RUN python -m grpc_tools.protoc -I./proto --python_out=. --grpc_python_out=. ./proto/flight_service.proto

CMD ["python", "-m", "app.server"]
