from uuid import uuid4


def test_catalog(client):
    assert client.get("/offers?sort=bad").status_code == 422
    assert {r["service_id"] for r in client.get("/offers?species_id=-2").json()} == {-2}
    i = client.post("/services", json={"name": str(uuid4())}).json()["id"]
    tariff = dict(executor_id=-1, service_id=i, price=500, minutes=60)
    url = f"/executor_services/-1/{i}"
    assert client.post("/executor_services", json=tariff).is_success
    assert client.get(url).json() == tariff
    assert client.put(url, json={**tariff, "price": 700}).json()["price"] == 700
    assert client.delete(url).is_success
    assert client.delete(f"/services/{i}").is_success
