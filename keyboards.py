from datetime import datetime, timedelta

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import DAYS_AHEAD, TZ
from db.models import Service

WEEKDAYS = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]

from aiogram.types import InlineKeyboardButton


def kb_back(callback_data: str) -> list[InlineKeyboardButton]:
    """кнопка «Назад» отдельной строкой"""
    return [InlineKeyboardButton(text="← Назад", callback_data=callback_data)]

def main_menu_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="📅 Записаться", callback_data="book")
    kb.button(text="📋 Мои записи", callback_data="my")
    kb.adjust(1)
    return kb.as_markup()

def services_kb(services: list[Service]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for s in services:
        kb.button(text=f"{s.name} · {s.price} ₽", callback_data=f"svc:{s.id}")
    kb.adjust(1)
    return kb.as_markup()

def dates_kb(service_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    today = datetime.now(TZ).date()
    for i in range(DAYS_AHEAD):
        d = today + timedelta(days=i)
        label = f"{d:%d.%m} {WEEKDAYS[d.weekday()]}"
        kb.button(text=label, callback_data=f"date:{service_id}:{d.isoformat()}")
    kb.adjust(2)
    kb.row(*kb_back("book"))
    return kb.as_markup()

def times_kb(service_id: int, slots: list[datetime]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for slot in slots:
        # Всё нужное зашито в callback_data: "time:1:2026-12-10T14:00"
        kb.button(
            text=f"{slot:%H:%M}",
            callback_data=f"time:{service_id}:{slot.isoformat(timespec='minutes')}",
        )
    kb.adjust(3)
    kb.row(*kb_back(f"svc:{service_id}"))
    return kb.as_markup()

def admin_booking_kb(booking_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Подтвердить", callback_data=f"adm:ok:{booking_id}")
    kb.button(text="❌ Отменить", callback_data=f"adm:no:{booking_id}")
    return kb.as_markup()

def my_bookings_kb(rows) -> InlineKeyboardMarkup:
    """rows: список пар (Booking, Service). Каждая запись это кнопка отмены."""
    kb = InlineKeyboardBuilder()
    for b, s in rows:
        kb.button(text=f"❌ {b.start_at:%d.%m %H:%M} · {s.name}", callback_data=f"cancel:{b.id}")
    kb.adjust(1)
    kb.row(*kb_back("menu"))
    return kb.as_markup()

def visit_kb(booking_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Пришёл", callback_data=f"vis:done:{booking_id}")
    kb.button(text="🚫 Не пришёл", callback_data=f"vis:miss:{booking_id}")
    return kb.as_markup()