import time
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import psycopg
import pytest
from conftest import owner


def test_unprotected():
    # Таблица должна быть видна обеим сессиям, поэтому TEMP здесь не подходит.
    with owner() as a, owner() as b:
        assert a.info.backend_pid != b.info.backend_pid
        table = f"race_sample_{a.info.backend_pid}"
        checked = Barrier(2, timeout=6)

        def reserve(c):
            with c.transaction():
                c.execute("SET TRANSACTION ISOLATION LEVEL READ COMMITTED")
                c.execute("SET LOCAL statement_timeout='10s'")
                assert not c.execute(
                    f"SELECT slot FROM {table} WHERE slot=1 FOR UPDATE"
                ).fetchone()
                checked.wait()
                c.execute(f"INSERT INTO {table} VALUES (1)")

        a.execute(f"CREATE TABLE {table}(slot int)")
        try:
            with ThreadPoolExecutor(max_workers=2) as pool:
                list(pool.map(reserve, (a, b)))
            assert a.execute(f"SELECT count(*) FROM {table}").fetchone() == (2,)
        finally:
            a.execute(f"DROP TABLE {table}")


@pytest.mark.parametrize("finish", ["COMMIT", "ROLLBACK"])
@pytest.mark.parametrize("reverse", [False, True])
def test_serialization(finish, reverse):
    sql = """INSERT INTO bookings(customer_id,executor_id,service_id,starts,ends,price,status)
    VALUES(-1,-1,-1,'2099-01-05 10:00+03','2099-01-05 12:00+03',50000,'confirmed') RETURNING id"""
    with owner() as first, owner() as second:
        a, b = (second, first) if reverse else (first, second)
        assert a.info.backend_pid != b.info.backend_pid
        for c in (a, b):
            c.execute("SET statement_timeout='10s'")
        a.execute("BEGIN")
        key = a.execute(sql).fetchone()[0]
        try:
            with ThreadPoolExecutor(max_workers=1) as pool:
                waiting = pool.submit(b.execute, sql)
                until = time.monotonic() + 6
                while not a.execute(
                    "SELECT pg_backend_pid()=ANY(pg_blocking_pids(%s))",
                    (b.info.backend_pid,),
                ).fetchone()[0]:
                    assert not waiting.done() and time.monotonic() < until
                    time.sleep(0.025)
                a.execute(finish)
                if finish == "COMMIT":
                    with pytest.raises(psycopg.errors.ExclusionViolation) as exc:
                        waiting.result()
                    assert exc.value.sqlstate == "23P01"
                    assert exc.value.diag.constraint_name == "no_double_booking"
                else:
                    key = waiting.result().fetchone()[0]
            assert a.execute(
                "SELECT id FROM bookings WHERE executor_id=-1 AND starts='2099-01-05 10:00+03'"
            ).fetchall() == [(key,)]
        finally:
            a.execute("ROLLBACK")
            a.execute("DELETE FROM bookings WHERE id=%s", (key,))
