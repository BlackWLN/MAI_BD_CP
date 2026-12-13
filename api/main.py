from fastapi import FastAPI
from .db import transaction, one

from . import people
from . import catalog
from . import bookings
from . import rematch
from . import reports

app = FastAPI(
    title="Pawly",
    version="1",
    description="Учебный сервис записи для питомцев",
    responses={
        404: {"description": "Нет записи"},
        409: {"description": "Конфликт данных"},
        503: {"description": "База данных недоступна"},
    },
)


@app.get("/health")
def health():
    with transaction() as c:
        return one(c, "SELECT 1 AS ok")


app.include_router(people.router)
app.include_router(catalog.router)
app.include_router(bookings.router)
app.include_router(rematch.router)
app.include_router(reports.router)
