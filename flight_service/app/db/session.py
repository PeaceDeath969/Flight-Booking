import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DB_USER = os.getenv("FLIGHT_DB_USER", "flight_user")
DB_PASSWORD = os.getenv("FLIGHT_DB_PASSWORD", "flight_pass")
DB_HOST = os.getenv("FLIGHT_DB_HOST", "flight-db")
DB_PORT = os.getenv("FLIGHT_DB_PORT", "5432")
DB_NAME = os.getenv("FLIGHT_DB_NAME", "flight_db")

DATABASE_URL = (
    f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

engine = create_engine(DATABASE_URL, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

Base = declarative_base()