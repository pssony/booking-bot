from datetime import datetime

from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy import select

from config import ADMIN_ID, TZ
from db.models import Booking, Client, Service
from db.sessions import async_session
from keyboards import main_menu_kb, my_bookings_kb
from db import statuses

router = Router()

STATUS_LABEL = {statuses.PENDING: "⏳ ждёт подтверждения", statuses.CONFIRMED: "✅ подтверждена"}

async def load_upcoming(tg_id: int):
    """будущие неотменённые записи клиента вместе с услугами."""
    now = datetime.now(TZ).replace(tzinfo=None)
    async with async_session() as session:
        result = await session.execute(
            select(Booking, Service)
            .join(Client, Client.id == Booking.client_id)
            .join(Service, Service.id == Booking.service_id)
            .where(
                Client.tg_id == str(tg_id),
                Booking.start_at > now,
                Booking.status.in_([statuses.PENDING, statuses.CONFIRMED]),
            )
            .order_by(Booking.start_at)
        )
        return result.all()


async def show_list(callback: CallbackQuery):
    """рисует список записей. Используется и при открытии, и после отмены."""
    rows = await load_upcoming(callback.from_user.id)
    if not rows:
        await callback.message.edit_text(
            "У вас нет предстоящих записей.", reply_markup=main_menu_kb()
        )
        return
    lines = [
        f"• {b.start_at:%d.%m в %H:%M}, {s.name} ({STATUS_LABEL[b.status]})"
        for b, s in rows
    ]
    await callback.message.edit_text(
        "Ваши записи:\n\n" + "\n".join(lines) + "\n\nНажмите на запись, чтобы отменить её:",
        reply_markup=my_bookings_kb(rows),
    )


@router.callback_query(F.data == "my")
async def my_bookings(callback: CallbackQuery):
    await show_list(callback)
    await callback.answer()


@router.callback_query(F.data == "menu")
async def back_to_menu(callback: CallbackQuery):
    await callback.message.edit_text("Главное меню:", reply_markup=main_menu_kb())
    await callback.answer()

@router.callback_query(F.data.startswith("cancel:"))
async def cancel_booking(callback: CallbackQuery):
    booking_id = int(callback.data.split(":")[1])

    async with async_session() as session:
        booking = await session.get(Booking, booking_id)
        client = await session.scalar(
            select(Client).where(Client.tg_id == str(callback.from_user.id))
        )

        if (
            booking is None
            or client is None
            or booking.client_id != client.id
            or booking.status == statuses.CANCELLED
        ):
            await callback.answer("Запись не найдена", show_alert=True)
            return
        service = await session.get(Service, booking.service_id)
        booking.status = statuses.CANCELLED
        await session.commit()

    await callback.answer("Запись отменена")
    await show_list(callback)

    #сообщаем мастеру, что время освободилось
    await callback.bot.send_message(
        ADMIN_ID,
        f"🚫 Клиент отменил запись\n\n{client.name}\n{service.name}\n"
        f"{booking.start_at:%d.%m.%Y в %H:%M}",
    )