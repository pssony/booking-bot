from zoneinfo import ZoneInfo
import os

from dotenv import load_dotenv

load_dotenv()

ADMIN_ID = int(os.environ["ADMIN_ID"])

TZ = ZoneInfo("Asia/Irkutsk")
WORK_START = 10 #начало рабочего дня(часы)
WORK_END = 20
SLOT_STEP_MIN = 30 #шаг сетки: 10:00, 10:30 etc
DAYS_AHEAD = 7 #на сколько дней вперед можно записаться
REMINDER_HOURS = 24  #за сколько часов до визита напоминать
NO_SHOW_LIMIT = 2  # после стольких неявок запись для клиента блокируется
VISITS_LOOKAHEAD_DAYS = 0