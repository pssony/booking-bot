from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message
from sqlalchemy import select

from db.models import Client, Service
from db.sessions import async_session
from keyboards import main_menu_kb


router = Router()

@router.message(CommandStart())
async def start(message: Message):
    async with async_session() as session:
        client = await session.scalar(
            select(Client).where(Client.tg_id == message.from_user.id)
        )
        if client is None:
            client = Client(
                tg_id=message.from_user.id,
                name=message.from_user.full_name,
            )
            session.add(client)
            await session.commit()

        services = (await session.scalars(select(Service))).all()

    lines = [f"• {s.name}: {s.price} ₽ ({s.duration_min} мин)" for s in services]
    await message.answer(
        f"Привет, {client.name}! Наши услуги:\n" + "\n".join(lines),
        reply_markup=main_menu_kb(),  # кнопка "Записаться" под сообщением
    )