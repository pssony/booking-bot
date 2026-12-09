from datetime import datetime

from sqlalchemy import  BigInteger, ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from db import statuses


"""Общий родитель для всех таблиц."""
class Base(DeclarativeBase):
    pass


"""Услуга, которую можно заказать (стрижка, окрашивание и т.д.)"""
class Service(Base):
    __tablename__ = "services"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    duration_min: Mapped[int]
    price: Mapped[int]


    """Пользователь Telegram, который пользовался ботом."""
class Client(Base):
    __tablename__ = "clients" 

    id: Mapped[int] = mapped_column(primary_key=True)
    tg_id: Mapped[str] = mapped_column(String(32), unique=True)
    name: Mapped[str] = mapped_column(String(100))



"""Запись клиента на конкретную услугу"""
class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"))
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id"))
    start_at: Mapped[datetime]
    status: Mapped[str] = mapped_column(String(20), default=statuses.PENDING)
    # Отправляли ли клиенту напоминание (чтобы не слать повторно)
    reminded: Mapped[bool] = mapped_column(default=False)