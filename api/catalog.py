from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from .db import transaction
from .people import crud, Named

router = APIRouter(tags=["Каталог"])


class Executor(Named):
    organization_id: int


class Tariff(BaseModel):
    executor_id: int
    service_id: int
    price: int = Field(ge=0)
    minutes: int = Field(ge=1, le=1440)


crud(router, "executors", Executor)
crud(router, "services", Named)
crud(router, "executor_services", Tariff, ("executor_id", "service_id"))


@router.get("/organizations")
def organizations():
    with transaction() as c:
        return c.execute("SELECT * FROM organizations ORDER BY name").fetchall()


@router.get("/offers")
def offers(
    species_id: int | None = None,
    sort: str = "price",
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    if sort not in ("price", "minutes", "service"):
        raise HTTPException(422, "Недопустимая сортировка")
    with transaction() as c:
        return c.execute(
            f"""
        SELECT t.*,s.name AS service,e.name AS executor,o.name AS organization
        FROM executor_services t JOIN services s ON t.service_id=s.id
        JOIN executors e ON t.executor_id=e.id JOIN organizations o ON o.id=e.organization_id
        WHERE %s::int IS NULL OR EXISTS (SELECT FROM service_species v WHERE v.service_id=t.service_id AND v.species_id=%s)
        ORDER BY {sort},t.executor_id,t.service_id LIMIT %s OFFSET %s
        """,
            (species_id, species_id, limit, offset),
        ).fetchall()


@router.get("/slots")
def slots(executor_id: int, service_id: int):
    with transaction() as c:
        return c.execute(
            """
        SELECT ts AS starts FROM shifts s JOIN executor_services t USING(executor_id)
        CROSS JOIN LATERAL generate_series(s.starts,s.ends-make_interval(mins=>t.minutes),interval '1 hour') ts
        WHERE s.executor_id=%s AND t.service_id=%s AND ts>now()
        AND NOT EXISTS (SELECT FROM bookings b WHERE b.executor_id=s.executor_id AND b.status<>'cancelled'
          AND tstzrange(b.starts,b.ends,'[)') && tstzrange(ts,ts+make_interval(mins=>t.minutes),'[)'))
        ORDER BY ts LIMIT 120
        """,
            (executor_id, service_id),
        ).fetchall()
