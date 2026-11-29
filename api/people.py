from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from .db import transaction, one

router = APIRouter(tags=["Клиенты"])


class Named(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    name: str = Field(min_length=1, max_length=100)


class Customer(Named):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=200)


class Pet(Named):
    customer_id: int
    species_id: int


def crud(routes, table, model, keys=("id",)):
    """Имена таблиц и полей задаются при регистрации, значения передаются отдельно."""
    fields = list(model.model_fields)
    allowed = sorted(set(fields) | set(keys))
    path = "/" + table
    detail = path + "/{item_id}"
    if len(keys) == 2:
        detail += "/{service_id}"

        def item_keys(item_id: int, service_id: int):
            return (item_id, service_id)
    elif len(keys) == 1:

        def item_keys(item_id: int):
            return (item_id,)
    else:
        raise ValueError("Нужен простой ключ или пара ключей")

    where = " AND ".join(k + "=%s" for k in keys)
    names = ",".join(fields)
    values = ",".join(["%s"] * len(fields))
    update = ",".join(f"{k}=%s" for k in fields if k not in keys)

    def listing(
        sort: str = keys[0],
        desc: bool = False,
        limit: int = Query(50, ge=1, le=200),
        offset: int = Query(0, ge=0),
        field: str | None = None,
        value: str | None = None,
    ):
        if (field is None) != (value is None):
            raise HTTPException(422, "Укажите field и value вместе")
        if sort not in allowed or (field is not None and field not in allowed):
            raise HTTPException(422, "Поля: " + ", ".join(allowed))
        sql = f"SELECT * FROM {table}"
        args = []
        if field:
            sql += f" WHERE {field}::text=%s"
            args.append(value)
        sql += f" ORDER BY {sort} {'DESC' if desc else 'ASC'}, {','.join(keys)} LIMIT %s OFFSET %s"
        with transaction() as c:
            return c.execute(sql, (*args, limit, offset)).fetchall()

    def create(body: model):
        with transaction() as c:
            return one(
                c,
                f"INSERT INTO {table} ({names}) VALUES ({values}) RETURNING *",
                tuple(body.model_dump().values()),
            )

    def get(ids: tuple = Depends(item_keys)):
        with transaction() as c:
            return one(
                c,
                f"SELECT * FROM {table} WHERE {where}",
                ids,
            )

    def edit(body: model, ids: tuple = Depends(item_keys)):
        data = body.model_dump()
        for k, v in zip(keys, ids):
            if k in data and data.pop(k) != v:
                raise HTTPException(422, "Ключ нельзя менять")
        with transaction() as c:
            return one(
                c,
                f"UPDATE {table} SET {update} WHERE {where} RETURNING *",
                (*data.values(), *ids),
            )

    def remove(ids: tuple = Depends(item_keys)):
        with transaction() as c:
            return one(
                c,
                f"DELETE FROM {table} WHERE {where} RETURNING *",
                ids,
            )

    for method, endpoint, url in [
        ("GET", listing, path),
        ("POST", create, path),
        ("GET", get, detail),
        ("PUT", edit, detail),
        ("DELETE", remove, detail),
    ]:
        routes.add_api_route(
            url, endpoint, methods=[method], name=endpoint.__name__ + "_" + table
        )


crud(router, "customers", Customer)
crud(router, "pets", Pet)


@router.get("/species")
def species():
    with transaction() as c:
        return c.execute("SELECT * FROM species ORDER BY name").fetchall()
