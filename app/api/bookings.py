# app/api/bookings.py
# HTTP-роутер для бронирований
import grpc
from app.rabbit import publish_event
from app.grpc_client.client import get_alternatives_via_grpc
from fastapi import APIRouter, Depends, HTTPException
from typing import List
from datetime import datetime

from app.dependencies import get_booking_service, get_current_user
from app.services.booking import BookingService
from app.schemas.booking import BookingCreate, BookingRead, BookingStatusUpdate
from shared.models import User

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.post("/", response_model=BookingRead, status_code=201)
async def create_booking(
        data: BookingCreate,
        service: BookingService = Depends(get_booking_service),
        current_user: User = Depends(get_current_user),
):
    try:
        booking = service.create(current_user.id, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    await publish_event(
        "booking_created",
        {"booking_id": booking.id, "user_id": current_user.id, "place_id": booking.place_id}
    )
    return booking


@router.get("/", response_model=List[BookingRead])
def list_my_bookings(
    service: BookingService = Depends(get_booking_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_by_user(current_user.id)


@router.get("/alternatives/{restaurant_id}")
def find_alternatives(
    restaurant_id: int,
    start: datetime,
    end: datetime,
    guests: int,
):
    if end <= start or guests <= 0:
        raise HTTPException(status_code=400, detail="Некорректный интервал или число гостей")
    try:
        slots = get_alternatives_via_grpc(restaurant_id, start, end, guests)
    except grpc.RpcError as exc:
        raise HTTPException(status_code=502, detail="gRPC-сервис недоступен или вернул ошибку") from exc

    return {"count": len(slots), "slots": slots}


# Брони ресторана
@router.get("/restaurant/{restaurant_id}", response_model=List[BookingRead])
def list_restaurant_bookings(
    restaurant_id: int,
    service: BookingService = Depends(get_booking_service),
):
    return service.get_by_restaurant(restaurant_id)


# Отмена брони текущим пользователем
@router.post("/{booking_id}/cancel")
async def cancel_booking(
        booking_id: int,
        service: BookingService = Depends(get_booking_service),
        current_user: User = Depends(get_current_user),
):
    if not service.cancel(booking_id, current_user.id):
        raise HTTPException(status_code=400, detail="Не удалось отменить бронь")

    await publish_event(
        "booking_cancelled",
        {"booking_id": booking_id, "user_id": current_user.id}
    )
    return {"message": "Бронь отменена"}


# Смена статуса (для админа)
@router.patch("/{booking_id}/status", response_model=BookingRead)
async def update_status(
        booking_id: int,
        data: BookingStatusUpdate,
        service: BookingService = Depends(get_booking_service),
):
    try:
        booking = service.update_status(booking_id, data.status)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if booking is None:
        raise HTTPException(status_code=404, detail="Бронь не найдена")

    event_name = f"booking_{data.status}"  #  booking_confirmed(подтвержд), rejected(откл), completed(заверш), cancelled(отменено)
    await publish_event(
        event_name,
        {"booking_id": booking.id, "user_id": booking.user_id, "status": data.status}
    )

    return booking


# Возвращает бронь по ID
@router.get("/{booking_id}", response_model=BookingRead)
def get_booking(
    booking_id: int,
    service: BookingService = Depends(get_booking_service),
):
    booking = service.get_by_id(booking_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Бронь не найдена")
    return booking


# Удаляет бронь (для админа)
@router.delete("/{booking_id}", status_code=204)
def delete_booking(
    booking_id: int,
    service: BookingService = Depends(get_booking_service),
):
    if not service.delete(booking_id):
        raise HTTPException(status_code=404, detail="Бронь не найдена")