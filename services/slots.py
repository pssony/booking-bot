from datetime import date, datetime, timedelta

from sqlalchemy import select

from config import SLOT_STEP_MIN, TZ, WORK_END, WORK_START
from db.models import Booking, Service
from db.sessions import async_session
from db import statuses

async def get_free_slots(day: date, service: Service) -> list[datetime]:
    """свободные времена начала услуги в указанный день"""
    day_start = datetime(day.year, day.month, day.day, WORK_START)
    day_end = datetime(day.year, day.month, day.day, WORK_END)
    
    
    # берём все не отменённые записи этого дня вместе с длительностью услуг
    async with async_session() as session:
        rows = await session.execute(
            select(Booking.start_at, Service.duration_min)
            .join(Service, Service.id == Booking.service_id)
            .where(
                Booking.start_at >= day_start,
                Booking.start_at < day_end,
                Booking.status != statuses.CANCELLED,
            )
        )
         # Каждая запись превращается в занятый интервал (начало, конец)
        busy = [(start, start + timedelta(minutes=m)) for start, m in rows]
    now = datetime.now(TZ).replace(tzinfo=None)
    duration = timedelta(minutes=service.duration_min)

    slots = []
    current = day_start
    #идем по сетке, пока услуга успевает закончиться до конца дня
    while current + duration <= day_end:
        end = current + duration
        in_past = current<= now
        # Интервалы пересекаются, если каждый начинается раньше конца другого
        overlaps = any(current < b_end and end > b_start for b_start, b_end in busy)
        if not in_past and not overlaps:
            slots.append(current)
        current += timedelta(minutes=SLOT_STEP_MIN)
    return slots