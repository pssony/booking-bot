import os

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from db.models import Base, Service


DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///bookings.db")
engine = create_async_engine(DATABASE_URL)
async_session = async_sessionmaker(engine, expire_on_commit=False)


async def init_db():
    """Создаёт таблицы, если их ещё нет."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def seed_services():
    """Добавляет тестовые услуги, если таблица пуста."""
    async with async_session() as session:
        if await session.scalar(select(Service.id).limit(1)) is None:
            session.add_all(
                [
                    Service(name="Стрижка", duration_min=60, price=1500),
                    Service(name="Стрижка + борода", duration_min=60, price=2300),
                    Service(name="Окрашивание", duration_min=120, price=3500),
                ]
            )
            await session.commit()
