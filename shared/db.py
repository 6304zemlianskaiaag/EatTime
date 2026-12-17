import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from shared.models import Base

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:eattime_demo@localhost:5433/EatTime",
)

engine = create_engine(DATABASE_URL, echo=False, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)


def init_db():
    Base.metadata.create_all(engine)