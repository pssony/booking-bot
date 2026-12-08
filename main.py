import asyncio
import os

from aiogram import Bot, Dispatcher
from dotenv import load_dotenv

from db.sessions import init_db, seed_services
from handlers import start, booking, admin, my_bookings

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
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())