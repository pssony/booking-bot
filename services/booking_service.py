import asyncio
from datetime import datetime

from db.models import Booking, Service
from db.sessions import async_session
from services.slots import get_free_slots

# Один замок на весь процесс: пока одна запись создаётся, остальные ждут
_lock = asyncio.Lock()


async def create_booking_safe(
    client_id: int, service: Service, start_at: datetime
) -> Booking | None:
    """Проверяет слот и создаёт запись как одну операцию. None, если время занято."""
    async with _lock:
        if start_at not in await get_free_slots(start_at.date(), service):
            return None
        async with async_session() as session:
            booking = Booking(
                client_id=client_id, service_id=service.id, start_at=start_at
            )
            session.add(booking)
            await session.commit()
        return booking