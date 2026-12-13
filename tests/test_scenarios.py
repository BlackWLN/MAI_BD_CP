from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import httpx

from conftest import owner
from test_bookings import sample


def test_journey(client):
    body = sample(client)
    day = datetime.fromisoformat(body["starts"]).astimezone(ZoneInfo("Europe/Moscow")).date()
    period = dict(org=-1, start=day.isoformat(), end=(day + timedelta(days=1)).isoformat())
    before = client.get("/reports/monthly", params=period).json()[0]["kopecks"]
    pet = client.post(
        "/pets", json=dict(customer_id=-1, species_id=-1, name="Фокс")
    ).json()["id"]
    i = client.post("/bookings", json={**body, "pet_ids": [pet]}).json()["id"]
    with owner() as c:
        try:
            url = f"/bookings/{i}/rematch"
            j = client.post(url).json()["id"]
            assert client.post(url).status_code == 409
            url = f"/bookings/{j}/accept"
            assert client.post(url + "?executor_id=-1").status_code == 409
            assert client.post(url + "?executor_id=-2").json()["price"] == 60000
            assert client.post(f"/bookings/{j}/status?status=completed").is_success
            assert client.post("/reports/refresh").is_success
            assert client.get("/reports/monthly", params=period).json()[0]["kopecks"] == before + 60000
            summary = client.get(
                "/reports/monthly?org=-1&start=2026-01-01&end=2027-01-01"
            ).json()
            assert len(summary) == 12
            assert (
                sum(r["kopecks"] for r in summary)
                == c.execute(
                    "SELECT coalesce(sum(price),0) FROM v_bookings WHERE organization_id=-1 AND status='completed' AND local_day BETWEEN '2026-01-01' AND '2026-12-31'"
                ).fetchone()[0]
            )
            assert (
                client.get(
                    "/reports/load?org=-1&start=2026-01-01&end=2026-01-01"
                ).status_code
                == 422
            )
            assert (
                client.get(
                    "/reports/load?org=-1&start=2026-01-05&end=2026-01-06"
                ).json()[0]["pct"]
                == 25
            )
        finally:
            c.execute(
                "DELETE FROM bookings WHERE id=%s OR rematched_from_id=%s", (i, i)
            )
            c.execute("DELETE FROM pets WHERE id=%s", (pet,))
            c.execute("SELECT refresh_totals()")


def test_reports_http():
    params = dict(org=-1, start="2026-01-05", end="2026-01-06")
    with httpx.Client(base_url="http://api:8000", trust_env=False) as api, owner() as db:
        paths = api.get("/openapi.json").json()["paths"]
        assert "post" in paths["/reports/refresh"]
        for route, function in (("load", "executor_load"), ("monthly", "monthly_totals")):
            url = f"/reports/{route}"
            assert "get" in paths[url]
            result = api.get(url, params=params)
            assert result.status_code == 200
            expected = db.execute(
                f"SELECT to_jsonb(r) FROM {function}(-1,'2026-01-05','2026-01-06') r"
            ).fetchall()
            assert result.json() == [row[0] for row in expected]
            assert api.get(url, params={**params, "org": -999}).status_code == 404
            for end in ("2026-01-05", "2026-01-04", "2040-01-01"):
                assert api.get(url, params={**params, "end": end}).status_code == 422
        assert api.get("/reports/load", params={**params, "org": -2}).json()[0]["name"] == "Вера"
        history = api.get("/bookings", params={"customer_id": -1}).json()
        pages = [
            api.get("/bookings", params={"customer_id": -1, "limit": 1, "offset": i}).json()
            for i in range(2)
        ]
        assert pages[0] + pages[1] == history
        assert [row["id"] for row in history] == [-3, -1]


def test_history_same_start_on_separate_pages(client):
    # Две заявки начинаются одновременно. Порядок страниц определяет второй ключ.
    with owner() as db:
        new_id = db.execute(
            """INSERT INTO bookings(customer_id, service_id, starts, ends, price, status)
               SELECT customer_id, service_id, starts, ends, price, 'searching'
               FROM bookings WHERE id = -3 RETURNING id"""
        ).fetchone()[0]
        try:
            pages = []
            for offset in (0, 1):
                response = client.get(
                    "/bookings", params=dict(customer_id=-1, limit=1, offset=offset)
                )
                assert response.status_code == 200
                pages.extend(response.json())
            assert [row["id"] for row in pages] == [new_id, -3]
            assert pages[0]["starts"] == pages[1]["starts"]
        finally:
            db.execute("DELETE FROM bookings WHERE id=%s", (new_id,))


def test_load_free_shift_and_no_shifts(client):
    params = dict(org=-1, start="2026-01-05", end="2026-01-06")
    response = client.get("/reports/load", params=params)
    assert response.status_code == 200
    assert {r["executor_id"]: r["pct"] for r in response.json()} == {-1: 25, -2: 0}

    # На контрольном стенде до 2026 года смен нет.
    params.update(start="2025-01-05", end="2025-01-06")
    response = client.get("/reports/load", params=params)
    assert response.status_code == 200
    assert {r["executor_id"]: r["pct"] for r in response.json()} == {-1: None, -2: None}
