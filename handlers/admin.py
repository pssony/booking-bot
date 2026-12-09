from aiogram import F, Router
from aiogram.filters import Command
from aiogram.exceptions import TelegramAPIError
from aiogram.types import CallbackQuery, Message

from sqlalchemy import func, select
from datetime import datetime, timedelta

from config import ADMIN_ID, NO_SHOW_LIMIT, TZ, VISITS_LOOKAHEAD_DAYS
from db.models import Booking, Client, Service
from db.sessions import async_session
from keyboards import main_menu_kb, visit_kb
from db import statuses

router = Router()


# Второй фильтр: кнопки обрабатываются только если нажал админ
@router.callback_query(F.data.startswith("adm:"), F.from_user.id == ADMIN_ID)
async def admin_decision(callback: CallbackQuery):
    _, action, booking_id = callback.data.split(":")

    async with async_session() as session:
        booking = await session.get(Booking, int(booking_id))
        # Защита от повторного нажатия на уже обработанную заявку
        if booking is None or booking.status != statuses.PENDING:
            await callback.answer("Заявка уже обработана", show_alert=True)
            return

        service = await session.get(Service, booking.service_id)
        client = await session.get(Client, booking.client_id)
        booking.status = statuses.CONFIRMED if action == "ok" else statuses.CANCELLED
        await session.commit()

    when = f"{booking.start_at:%d.%m.%Y в %H:%M}"
    if action == "ok":
        mark, client_text = "✅ Подтверждено", f"✅ Запись подтверждена!\n{service.name}, {when}. Ждём вас!"
    else:
        mark, client_text = "❌ Отменено", f"К сожалению, мастер не может принять вас на {when}. Выберите другое время: /start"

    # Убираем кнопки и дописываем результат в сообщение мастера
    await callback.message.edit_text(f"{callback.message.text}\n\n{mark}")
    await callback.answer()

    # Сообщаем клиенту; если он заблокировал бота, не падаем
    try:
        await callback.bot.send_message(
            int(client.tg_id), client_text, reply_markup=main_menu_kb()
                                        )
    except TelegramAPIError:
        pass

@router.message(Command("visits"), F.from_user.id == ADMIN_ID)
async def visits(message: Message):
    """Список подтверждённых записей, время которых уже наступило."""
    now = datetime.now(TZ).replace(tzinfo=None)
    limit = now + timedelta(days=VISITS_LOOKAHEAD_DAYS)  # для тестов окно расширяется
    async with async_session() as session:
        result = await session.execute(
            select(Booking, Service, Client)
            .join(Service, Service.id == Booking.service_id)
            .join(Client, Client.id == Booking.client_id)
            .where(Booking.status == statuses.CONFIRMED, Booking.start_at <= limit)
            .order_by(Booking.start_at)
            .limit(10)
        )
        rows = result.all()

    if not rows:
        await message.answer("Нет записей, ожидающих отметки.")
        return
    for b, s, c in rows:
        await message.answer(
            f"{c.name}\n{s.name}\n{b.start_at:%d.%m.%Y в %H:%M}",
            reply_markup=visit_kb(b.id),
        )

@router.callback_query(F.data.startswith("vis:"), F.from_user.id == ADMIN_ID)
async def visit_result(callback: CallbackQuery):
    _, action, booking_id = callback.data.split(":")

    async with async_session() as session:
        booking = await session.get(Booking, int(booking_id))
        if booking is None or booking.status != statuses.CONFIRMED:
            await callback.answer("Уже отмечено", show_alert=True)
            return

        booking.status = statuses.DONE if action == statuses.DONE else statuses.NO_SHOW
        await session.commit()

        client = await session.get(Client, booking.client_id)
        misses = 0
        if action == "miss":
            misses = await session.scalar(
                select(func.count())
                .select_from(Booking)
                .where(Booking.client_id == client.id, Booking.status == statuses.NO_SHOW)
            )

    if action == statuses.DONE:
        mark = "✅ Клиент пришёл"
    else:
        mark = f"🚫 Не пришёл (неявок: {misses}/{NO_SHOW_LIMIT})"
        if misses >= NO_SHOW_LIMIT:
            mark += "\n⛔ Запись для клиента заблокирована"
            try:
                await callback.bot.send_message(
                    int(client.tg_id),
                    "Из-за пропущенных визитов онлайн-запись для вас недоступна. "
                    "Свяжитесь с мастером.",
                )
            except TelegramAPIError:
                pass

    await callback.message.edit_text(f"{callback.message.text}\n\n{mark}")
    await callback.answer()