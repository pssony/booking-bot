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