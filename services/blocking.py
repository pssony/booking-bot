from sqlalchemy import func, select

from config import NO_SHOW_LIMIT
from db.models import Booking, Client
from db.sessions import async_session


async def is_blocked(tg_id: int) -> bool:
    """True, если у клиента неявок не меньше лимита"""
    async with async_session() as session:
        count = await session.scalar(
            select(func.count())
            .select_from(Booking)
            .join(Client, Client.id == Booking.client_id)
            .where(Client.tg_id == str(tg_id), Booking.status == "no_show")
        )
    return count >= NO_SHOW_LIMIT