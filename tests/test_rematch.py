from conftest import owner
from test_bookings import sample
import psycopg
import pytest
from api.rematch import rematch


def test_rematch_and_accept(client):
    body = sample(client)
    created = client.post("/bookings", json=body)
    assert created.status_code == 201
    original = created.json()
    first = original["id"]
    ids = [first]
    try:
        result = client.post(f"/bookings/{first}/rematch")
        assert result.status_code == 201
        pending = result.json()
        second = pending["id"]
        ids.append(second)
        assert pending["rematched_from_id"] == first
        assert pending["status"] == "searching" and pending["executor_id"] is None
        assert pending["starts"] == original["starts"]
        assert client.get(f"/bookings/{first}").json()["status"] == "cancelled"
        assert client.post(f"/bookings/{first}/rematch").status_code == 409

        url = f"/bookings/{second}/accept"
        assert client.post(url, params={"executor_id": -1}).status_code == 409
        assert client.get(f"/bookings/{second}").json() == pending
        accepted = client.post(url, params={"executor_id": -2})
        assert accepted.status_code == 200
        order = accepted.json()
        assert order["status"] == "confirmed" and order["executor_id"] == -2
        assert (original["price"], order["price"]) == (50000, 60000)
        assert client.post(url, params={"executor_id": -2}).status_code == 409

        # Следующая попытка должна исключить обоих предыдущих исполнителей.
        again = client.post(f"/bookings/{second}/rematch")
        assert again.status_code == 201
        third = again.json()["id"]
        ids.append(third)
        with owner() as c:
            for booking_id, expected in [(second, {-1}), (third, {-1, -2})]:
                pets = c.execute(
                    "SELECT pet_id FROM booking_pets WHERE booking_id=%s", (booking_id,)
                )
                assert {row[0] for row in pets} == set(body["pet_ids"])
                excluded = c.execute(
                    "SELECT executor_id FROM booking_exclusions WHERE booking_id=%s",
                    (booking_id,),
                )
                assert {row[0] for row in excluded} == expected
    finally:
        with owner() as c:
            for booking_id in reversed(ids):
                c.execute("DELETE FROM bookings WHERE id=%s", (booking_id,))


def test_rematch_rollback(client, monkeypatch):
    i = client.post("/bookings", json=sample(client)).json()["id"]
    execute = psycopg.Connection.execute

    def fail(conn, query, *args, **kw):
        if str(query).startswith("INSERT INTO booking_exclusions"):
            raise RuntimeError("test rollback")
        return execute(conn, query, *args, **kw)

    with owner() as c:
        try:
            n = c.execute("SELECT count(*) FROM audit_log").fetchone()
            with monkeypatch.context() as patch:
                patch.setattr(psycopg.Connection, "execute", fail)
                with pytest.raises(RuntimeError, match="test rollback"):
                    rematch(i)
            assert c.execute(
                "SELECT status FROM bookings WHERE id=%s", (i,)
            ).fetchone() == ("confirmed",)
            assert not c.execute(
                "SELECT FROM bookings WHERE rematched_from_id=%s", (i,)
            ).fetchone()
            assert c.execute("SELECT count(*) FROM audit_log").fetchone() == n
        finally:
            c.execute("DELETE FROM bookings WHERE id=%s", (i,))
