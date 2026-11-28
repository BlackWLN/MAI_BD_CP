from contextlib import contextmanager
import psycopg
from psycopg.rows import dict_row
from fastapi import HTTPException


@contextmanager
def transaction():
    try:
        with psycopg.connect(row_factory=dict_row, connect_timeout=5) as conn:
            yield conn
    except psycopg.errors.ExclusionViolation as exc:
        raise HTTPException(409, "Это время уже занято") from exc
    except psycopg.IntegrityError as exc:
        raise HTTPException(
            409, "Конфликт данных. Проверьте связи и ограничения"
        ) from exc
    except psycopg.DataError as exc:
        raise HTTPException(422, "Недопустимое значение") from exc
    except psycopg.OperationalError as exc:
        raise HTTPException(503, "База данных недоступна") from exc


def one(conn, query, args=()):
    row = conn.execute(query, args).fetchone()
    if row is None:
        raise HTTPException(404, "Запись не найдена")
    return row
