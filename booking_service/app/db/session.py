import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DB_USER = os.getenv("BOOKING_DB_USER", "booking_user")
DB_PASSWORD = os.getenv("BOOKING_DB_PASSWORD", "booking_pass")
DB_HOST = os.getenv("BOOKING_DB_HOST", "booking-db")
DB_PORT = os.getenv("BOOKING_DB_PORT", "5432")
DB_NAME = os.getenv("BOOKING_DB_NAME", "booking_db")

DATABASE_URL = (
    f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

engine = create_engine(DATABASE_URL, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

Base = declarative_base()