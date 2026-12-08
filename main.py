import asyncio
import os

from aiogram import Bot, Dispatcher
from apscheduler.schedulers.asyncio import AsyncIOScheduler 
from dotenv import load_dotenv

from db.sessions import init_db, seed_services
from handlers import start, booking, admin, my_bookings
from services.reminders import send_reminders

load_dotenv()

bot = Bot(token=os.environ["BOT_TOKEN"])
dp = Dispatcher()

dp.include_router(start.router)
dp.include_router(booking.router)
dp.include_router(admin.router)
dp.include_router(my_bookings.router)


async def main():
    await init_db()
    await seed_services()

    scheduler = AsyncIOScheduler()
    scheduler.add_job(send_reminders, "interval", minutes=5, args=[bot])
    scheduler.start()

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())