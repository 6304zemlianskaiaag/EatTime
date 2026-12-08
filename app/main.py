# app/main.py
# Точка входа FastAPI-приложения

from contextlib import asynccontextmanager
from fastapi import FastAPI
from sqlalchemy import text
from shared.db import init_db, engine

@asynccontextmanager
async def lifespan(app):
    init_db()
    yield
    engine.dispose()


from app.api import auth, users, restaurants, bookings, cuisines, notifications, places, table_types, roles

app = FastAPI(
    lifespan=lifespan,
    title="EatTime API",
    description="API для онлайн-бронирования столиков",
    version="1.0.0",
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(restaurants.router)
app.include_router(bookings.router)
app.include_router(cuisines.router)
app.include_router(notifications.router)
app.include_router(places.router)
app.include_router(table_types.router)
app.include_router(roles.router)


@app.get("/")
def root():
    return {"message": "EatTime API работает"}

@app.get("/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok", "service": "api"}
