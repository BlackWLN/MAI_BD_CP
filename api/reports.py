from datetime import date
from fastapi import APIRouter, HTTPException
from .db import transaction, one

router = APIRouter(tags=["Отчёты"])


def report(function, org, start, end):
    if not 0 < (end - start).days <= 3660:
        raise HTTPException(422, "Укажите период от 1 до 3660 дней")
    with transaction() as c:
        one(c, "SELECT id FROM organizations WHERE id=%s", (org,))
        return c.execute(
            f"SELECT * FROM {function}(%s,%s,%s)", (org, start, end)
        ).fetchall()


@router.get("/reports/monthly")
def monthly(org: int, start: date, end: date):
    """Стоимость выполненных услуг по месяцам в копейках после последнего обновления.

    Даты московские, start включена, end исключена. Период от 1 до 3660 дней.
    """
    return report("monthly_totals", org, start, end)


@router.get("/reports/load")
def load(org: int, start: date, end: date):
    """Загрузка исполнителей по сменам за московский период [start, end).

    Период от 1 до 3660 дней. Без смен доля загрузки равна null.
    """
    return report("executor_load", org, start, end)


@router.post("/reports/refresh")
def refresh():
    """Обновить дневные итоги для помесячного отчёта всех организаций."""
    with transaction() as c:
        c.execute("SELECT refresh_totals()")
    return {"updated": True}
