from datetime import date, datetime

from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy import select

from config import ADMIN_ID
from db.models import Booking, Client, Service
from db.sessions import async_session
from keyboards import admin_booking_kb, dates_kb, services_kb, times_kb, main_menu_kb
from services.slots import get_free_slots
from services.blocking import is_blocked

router = Router()



@router.callback_query(F.data == "book")
async def choose_service(callback: CallbackQuery):
    if await is_blocked(callback.from_user.id):
        await callback.answer(
            "Запись недоступна из-за пропусков. Свяжитесь с мастером.", show_alert=True
        )
        return
    """этап 1: выбор услуги"""
    async with async_session() as session:
        services = (await session.scalars(select(Service))).all()
    # edit_text заменяет текст текущего сообщения, а не шлёт новое, дабы чат не засорялся
    await callback.message.edit_text(
        "Выберите услугу:", reply_markup=services_kb(services)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("svc:"))
async def choose_date(callback: CallbackQuery):
    """этап 2: выбор дня."""
    service_id = int(callback.data.split(":")[1])
    await callback.message.edit_text(
        "Выберите день:", reply_markup=dates_kb(service_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("date:"))
async def choose_time(callback: CallbackQuery):
    """этап 3: выбор времени из свободных слотов."""
    _, service_id, day_str = callback.data.split(":")
    async with async_session() as session:
        service = await session.get(Service, int(service_id))

    slots = await get_free_slots(date.fromisoformat(day_str), service)
    if not slots:
        # show_alert=True: всплывающее окно, которое нужно закрыть
        await callback.answer("На этот день свободных мест нет", show_alert=True)
        return

    await callback.message.edit_text(
        f"{service.name}, {day_str}\nВыберите время:",
        reply_markup=times_kb(service.id, slots),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("time:"))
async def create_booking(callback: CallbackQuery):
    """этап 4: создаём запись."""
    # maxsplit=2, потому что в самом времени тоже есть двоеточие (14:00)
    _, service_id, iso = callback.data.split(":", 2)
    start_at = datetime.fromisoformat(iso)

    async with async_session() as session:
        service = await session.get(Service, int(service_id))
        client = await session.scalar(
            select(Client).where(Client.tg_id == str(callback.from_user.id))
        )
    if client is None:
        await callback.answer("Нажмите /start и попробуйте снова", show_alert=True)
        return
    if await is_blocked(callback.from_user.id):
        await callback.answer("Запись недоступна. Свяжитесь с мастером.", show_alert=True)
        return

    # Пока человек думал, слот могли занять: проверяем ещё раз перед записью
    if start_at not in await get_free_slots(start_at.date(), service):
        await callback.answer("Это время только что заняли 😔", show_alert=True)
        return

    async with async_session() as session:
        booking = Booking(client_id=client.id, service_id=service.id, start_at=start_at)
        session.add(booking)
        await session.commit()  # после commit у booking появляется id

    await callback.message.edit_text(
        f"📨 Заявка отправлена!\n\n{service.name}\n{start_at:%d.%m.%Y в %H:%M}\n"
        f"Стоимость: {service.price} ₽\n\nКак только мастер подтвердит, я напишу вам.",
        reply_markup=main_menu_kb(),
    )
    await callback.answer()

    # Уведомляем мастера
    await callback.bot.send_message(
        ADMIN_ID,
        f"🆕 Новая запись\n\nКлиент: {client.name}\n{service.name}\n"
        f"{start_at:%d.%m.%Y в %H:%M}\nЦена: {service.price} ₽",
        reply_markup=admin_booking_kb(booking.id),
    )
