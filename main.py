import calendar
import re

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

app = FastAPI(title="Lab 3, variant 16: date in words")

DAYS = {
    1: "первое", 2: "второе", 3: "третье", 4: "четвёртое", 5: "пятое",
    6: "шестое", 7: "седьмое", 8: "восьмое", 9: "девятое", 10: "десятое",
    11: "одиннадцатое", 12: "двенадцатое", 13: "тринадцатое",
    14: "четырнадцатое", 15: "пятнадцатое", 16: "шестнадцатое",
    17: "семнадцатое", 18: "восемнадцатое", 19: "девятнадцатое",
    20: "двадцатое", 21: "двадцать первое", 22: "двадцать второе",
    23: "двадцать третье", 24: "двадцать четвёртое", 25: "двадцать пятое",
    26: "двадцать шестое", 27: "двадцать седьмое", 28: "двадцать восьмое",
    29: "двадцать девятое", 30: "тридцатое", 31: "тридцать первое",
}

MONTHS = {
    1: "января", 2: "февраля", 3: "марта", 4: "апреля", 5: "мая",
    6: "июня", 7: "июля", 8: "августа", 9: "сентября", 10: "октября",
    11: "ноября", 12: "декабря",
}

DATE_RE = re.compile(r"^(\d{2})\.(\d{2})\.(\d{4})$")


class DateRequest(BaseModel):
    date: str


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, details=None):
        self.status = status
        self.code = code
        self.message = message
        self.details = details or []


def error_response(status, code, message, details=None):
    return JSONResponse(
        status_code=status,
        content={"error": {"code": code, "message": message,
                           "details": details or []}},
    )


@app.exception_handler(ApiError)
async def api_error_handler(_: Request, exc: ApiError):
    return error_response(exc.status, exc.code, exc.message, exc.details)


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, exc: RequestValidationError):
    details = [{"field": ".".join(str(x) for x in e["loc"][1:]) or "body",
                "issue": e["msg"]} for e in exc.errors()]
    return error_response(
        400, "VALIDATION_ERROR",
        "Некорректное тело запроса: нужен JSON вида {\"date\": \"ДД.ММ.ГГГГ\"}",
        details,
    )


def date_to_words(value: str) -> str:
    value = value.strip()
    m = DATE_RE.match(value)
    if not m:
        raise ApiError(400, "VALIDATION_ERROR",
                       "Дата должна быть в формате ДД.ММ.ГГГГ (только цифры)",
                       [{"field": "date", "issue": "invalid_format"}])

    day, month, year = (int(g) for g in m.groups())

    if year < 1:
        raise ApiError(400, "VALIDATION_ERROR", "Год должен быть не меньше 0001",
                       [{"field": "date", "issue": "year_out_of_range"}])
    if not 1 <= month <= 12:
        raise ApiError(400, "VALIDATION_ERROR", "Месяц должен быть от 01 до 12",
                       [{"field": "date", "issue": "month_out_of_range"}])

    max_day = calendar.monthrange(year, month)[1]
    if not 1 <= day <= max_day:
        raise ApiError(
            400, "VALIDATION_ERROR",
            f"В месяце {month:02d} года {year:04d} дней: {max_day}. "
            f"Указан день {day:02d}",
            [{"field": "date", "issue": "day_out_of_range"}],
        )

    text = f"{DAYS[day]} {MONTHS[month]} {year:04d} года"
    return text[0].upper() + text[1:]


@app.post("/api/v1/date-to-words")
def date_to_words_endpoint(req: DateRequest):
    result = date_to_words(req.date)
    print(result)  # «вывод на экран» на стороне сервера
    return {"data": {"result": result}}