from conftest import owner


def sample(client):
    def times(executor):
        rows = client.get(f"/slots?executor_id={executor}&service_id=-1").json()
        return {r["starts"] for r in rows}

    start = min(times(-1) & times(-2))
    return dict(
        customer_id=-1, executor_id=-1, service_id=-1, pet_ids=[-1, -2], starts=start
    )


def test_atomic(client):
    body = sample(client)
    with owner() as c:
        sql = "SELECT (SELECT count(*) FROM bookings),(SELECT count(*) FROM booking_pets),(SELECT count(*) FROM audit_log)"
        before = c.execute(sql).fetchone()
        assert (
            client.post("/bookings", json={**body, "pet_ids": [-1, -1]}).status_code
            == 409
        )
        assert c.execute(sql).fetchone() == before
        response = client.post("/bookings", json=body)
        assert response.status_code == 201
        i = response.json()["id"]
        try:
            assert client.post("/bookings", json=body).status_code == 409
            assert (
                c.execute(
                    "SELECT count(*) FROM booking_pets WHERE booking_id=%s", (i,)
                ).fetchone()[0]
                == 2
            )
        finally:
            c.execute("DELETE FROM bookings WHERE id=%s", (i,))


def test_history_and_transitions(client):
    body = sample(client)
    for terminal in ("cancelled", "completed"):
        response = client.post("/bookings", json=body)
        assert response.status_code == 201
        i = response.json()["id"]
        try:
            order = client.get(f"/bookings/{i}").json()
            assert order["status"] == "confirmed"
            history = client.get("/bookings", params={"customer_id": -1}).json()
            rows = [row for row in history if row["id"] == i]
            assert len(rows) == 1
            assert sorted(rows[0]["pets"]) == ["Луна", "Рекс"]
            assert rows[0]["price"] == order["price"] == 50000
            url = f"/bookings/{i}/status"
            assert client.post(url, params={"status": terminal}).json()["status"] == terminal
            assert client.post(url, params={"status": "confirmed"}).status_code == 409
        finally:
            with owner() as c:
                c.execute("DELETE FROM bookings WHERE id=%s", (i,))
