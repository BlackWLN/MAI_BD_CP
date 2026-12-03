from datetime import timedelta
from fastapi import APIRouter, HTTPException, Query
from pydantic import AwareDatetime, BaseModel, Field
from .db import transaction, one

router = APIRouter(tags=["Записи"])


class Booking(BaseModel):
    customer_id: int
    service_id: int
    executor_id: int
    starts: AwareDatetime
    pet_ids: list[int] = Field(min_length=1, max_length=20)


def quote(c, executor, service, start):
    tariff = one(
        c,
        "SELECT price,minutes FROM executor_services WHERE executor_id=%s AND service_id=%s FOR SHARE",
        (executor, service),
    )
    end = start + timedelta(minutes=tariff["minutes"])
    if not c.execute(
        "SELECT 1 FROM shifts WHERE executor_id=%s AND starts<=%s AND ends>=%s",
        (executor, start, end),
    ).fetchone():
        raise HTTPException(409, "Заказ за пределами смены")
    return tariff["price"], end


def link_pets(c, booking_id, service, pets):
    for pet in pets:
        if not c.execute(
            """SELECT 1 FROM pets p JOIN service_species s USING(species_id)
                   WHERE p.id=%s AND s.service_id=%s FOR SHARE""",
            (pet, service),
        ).fetchone():
            raise HTTPException(422, "Проверьте вид питомца и услугу")
        c.execute("INSERT INTO booking_pets VALUES(%s,%s)", (booking_id, pet))


@router.post("/bookings", status_code=201)
def book(body: Booking):
    """Создать подтверждённый заказ (confirmed) на 1–20 питомцев.

    Цена и длительность определяются тарифом исполнителя. Весь интервал
    должен входить в смену. При ошибке заказ и связи с питомцами откатываются.
    """
    with transaction() as c:
        price, end = quote(c, body.executor_id, body.service_id, body.starts)
        row = one(
            c,
            """INSERT INTO bookings(customer_id,executor_id,service_id,starts,ends,price,status)
          VALUES (%s,%s,%s,%s,%s,%s,'confirmed') RETURNING *""",
            (
                body.customer_id,
                body.executor_id,
                body.service_id,
                body.starts,
                end,
                price,
            ),
        )
        link_pets(c, row["id"], body.service_id, body.pet_ids)
        return row


@router.get("/bookings")
def orders(
    customer_id: int, limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)
):
    with transaction() as c:
        return c.execute(
            """SELECT b.*,s.name AS service,e.name AS executor,
         ARRAY(SELECT p.name FROM booking_pets l JOIN pets p ON p.id=l.pet_id WHERE l.booking_id=b.id ORDER BY p.id) AS pets,
         ARRAY(SELECT x.executor_id FROM booking_exclusions x WHERE x.booking_id=b.id) AS excluded
         FROM bookings b JOIN services s ON s.id=b.service_id LEFT JOIN executors e ON b.executor_id=e.id
         WHERE b.customer_id=%s ORDER BY b.starts DESC,b.id DESC LIMIT %s OFFSET %s""",
            (customer_id, limit, offset),
        ).fetchall()


@router.get("/bookings/{id}")
def order(id: int):
    with transaction() as c:
        return one(c, "SELECT * FROM bookings WHERE id=%s", (id,))


@router.post("/bookings/{id}/status")
def transition(id: int, status: str):
    """Завершить или отменить заказ.

    Из confirmed разрешены completed и cancelled, из searching здесь
    разрешён только cancelled. Из completed и cancelled переходов нет.
    Запрещённый переход возвращает HTTP 409.
    """
    with transaction() as c:
        row = one(c, "SELECT status FROM bookings WHERE id=%s FOR UPDATE", (id,))
        choices = {"confirmed": ["completed", "cancelled"], "searching": ["cancelled"]}
        if status not in choices.get(row["status"], []):
            raise HTTPException(409, "Переход статуса запрещён")
        return one(
            c, "UPDATE bookings SET status=%s WHERE id=%s RETURNING *", (status, id)
        )
