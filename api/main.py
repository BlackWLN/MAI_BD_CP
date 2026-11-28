from fastapi import FastAPI
from .db import transaction, one

app = FastAPI(
    title="Pawly",
    version="1",
    description="Учебный сервис записи для питомцев",
    responses={
        404: {"description": "Нет записи"},
        409: {"description": "Конфликт данных"},
    },
)


@app.get("/health")
def health():
    with transaction() as c:
        return one(c, "SELECT 1 AS ok")
