from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from db.models import Base, Service

import os

engine = create_async_engine("sqlite+aiosqlite:///bookings.db")
async_session = async_sessionmaker(engine, expire_on_commit=False)


DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///bookings.db")
engine = create_async_engine(DATABASE_URL)

"""Создаёт таблицы, если их ещё нет."""
async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


"""Добавляет тестовые услуги, если таблица пуста"""
async def seed_services():
    async with async_session() as session:
        if await session.scalar(select(Service)) is None:
            session.add_all([
                Service(name="Стрижка", duration_min=60, price=1500),
                Service(name="Стрижка + борода", duration_min=60, price=2300),
                Service(name="Окрашивание", duration_min=120, price=3500)
            ])
            await session.commit()