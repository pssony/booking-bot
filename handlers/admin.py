from aiogram import F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.types import CallbackQuery

from config import ADMIN_ID
from db.models import Booking, Client, Service
from db.sessions import async_session

router = Router()


# Второй фильтр: кнопки обрабатываются только если нажал админ
@router.callback_query(F.data.startswith("adm:"), F.from_user.id == ADMIN_ID)
async def admin_decision(callback: CallbackQuery):
    _, action, booking_id = callback.data.split(":")

    async with async_session() as session:
        booking = await session.get(Booking, int(booking_id))
        # Защита от повторного нажатия на уже обработанную заявку
        if booking is None or booking.status != "pending":
            await callback.answer("Заявка уже обработана", show_alert=True)
            return

        service = await session.get(Service, booking.service_id)
        client = await session.get(Client, booking.client_id)
        booking.status = "confirmed" if action == "ok" else "cancelled"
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
        await callback.bot.send_message(int(client.tg_id), client_text)
    except TelegramAPIError:
        pass