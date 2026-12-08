from datetime import datetime, timedelta

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from sqlalchemy import select

from config import REMINDER_HOURS, TZ
from db.models import Booking, Client, Service
from db.sessions import async_session


async def send_reminders(bot: Bot):
    """Шлёт напоминания о подтверждённых записях, до которых осталось меньше REMINDER_HOURS."""
    now = datetime.now(TZ).replace(tzinfo=None)
    limit = now + timedelta(hours=REMINDER_HOURS)

    async with async_session() as session:
        result = await session.execute(
            select(Booking, Service, Client)
            .join(Service, Service.id == Booking.service_id)
            .join(Client, Client.id == Booking.client_id)
            .where(
                Booking.status == "confirmed",
                Booking.reminded.is_(False),
                Booking.start_at > now,
                Booking.start_at <= limit,
            )
        )
        for booking, service, client in result.all():
            try:
                await bot.send_message(
                    int(client.tg_id),
                    f"⏰ Напоминаем о записи\n\n{service.name}\n"
                    f"{booking.start_at:%d.%m.%Y в %H:%M}\n\nЖдём вас!",
                )
            except TelegramAPIError:
                pass  # клиент заблокировал бота: не страшно
            # Помечаем в любом случае, иначе будем долбиться каждые 5 минут
            booking.reminded = True
        await session.commit()