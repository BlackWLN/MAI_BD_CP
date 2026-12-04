from fastapi import APIRouter, HTTPException
from .db import transaction, one
from .bookings import quote

router = APIRouter(tags=["Повторный подбор"])


@router.post("/bookings/{id}/rematch", status_code=201)
def rematch(id: int):
    """Отменить подтверждённый заказ и создать связанную заявку в статусе searching.

    Время начала, питомцы и прежние исключения сохраняются. Текущий исполнитель
    добавляется в исключения. Все изменения выполняются одной транзакцией.
    """
    with transaction() as c:
        old = one(c, "SELECT * FROM bookings WHERE id=%s FOR UPDATE", (id,))
        if old["status"] != "confirmed":
            raise HTTPException(409, "Нужна подтверждённая запись")
        c.execute("UPDATE bookings SET status='cancelled' WHERE id=%s", (id,))
        new = one(
            c,
            """INSERT INTO bookings(customer_id,service_id,starts,ends,price,status,rematched_from_id)
            SELECT customer_id,service_id,starts,ends,price,'searching',id FROM bookings WHERE id=%s RETURNING *""",
            (id,),
        )
        c.execute(
            "INSERT INTO booking_pets SELECT %s,pet_id FROM booking_pets WHERE booking_id=%s",
            (new["id"], id),
        )
        c.execute(
            """INSERT INTO booking_exclusions SELECT %s,executor_id FROM booking_exclusions WHERE booking_id=%s
                     UNION SELECT %s::int,%s::int""",
            (new["id"], id, new["id"], old["executor_id"]),
        )
        return new


@router.post("/bookings/{id}/accept")
def accept(id: int, executor_id: int):
    """Назначить исполнителя на открытую заявку по его текущему тарифу.

    Цена и окончание пересчитываются. Если заявка уже обработана, исполнитель
    исключён, занят или заказ не помещается в смену, возвращается 409.
    """
    with transaction() as c:
        row = one(c, "SELECT * FROM bookings WHERE id=%s FOR UPDATE", (id,))
        if row["status"] != "searching":
            raise HTTPException(409, "Заявку уже обработали")
        price, end = quote(c, executor_id, row["service_id"], row["starts"])
        return one(
            c,
            """UPDATE bookings SET executor_id=%s,price=%s,ends=%s,status='confirmed'
                        WHERE id=%s RETURNING *""",
            (executor_id, price, end, id),
        )
