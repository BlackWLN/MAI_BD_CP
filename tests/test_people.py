from uuid import uuid4


def test_people(client):
    assert client.get("/customers?sort=bogus").status_code == 422
    assert client.post("/customers", json={"name": "", "email": "?"}).status_code == 422
    data = {"name": "Test", "email": f"{uuid4()}@test.local"}
    i = client.post("/customers", json=data).json()["id"]
    assert client.get(f"/customers/{i}").json() == {"id": i, **data}
    assert client.post("/customers", json=data).status_code == 409
    pet = client.post(
        "/pets", json={"customer_id": i, "species_id": -1, "name": "Ричи"}
    ).json()["id"]
    assert (
        client.get(f"/pets?field=customer_id&value={i}&limit=1").json()[0]["id"] == pet
    )
    assert client.delete(f"/customers/{i}").status_code == 409
    renamed = {"name": "Грей", "customer_id": i, "species_id": -1}
    assert client.put(f"/pets/{pet}", json=renamed).json() == {"id": pet, **renamed}
    transfer = {**renamed, "customer_id": -1}
    assert client.put(f"/pets/{pet}", json=transfer).status_code == 409
    assert client.get(f"/pets/{pet}").json() == {"id": pet, **renamed}
    assert (
        client.put(f"/customers/{i}", json={**data, "name": "Иван"}).json()["name"]
        == "Иван"
    )
    assert client.delete(f"/pets/{pet}").is_success
    assert client.get(f"/pets/{pet}").status_code == 404
    assert client.delete(f"/customers/{i}").is_success
    assert client.get(f"/customers/{i}").status_code == 404


def test_booked_pet(client):
    # Рекс из контрольного набора входит в заказ −1.
    assert client.delete("/pets/-1").status_code == 409
    assert client.get("/pets/-1").json()["customer_id"] == -1


def test_pet_list(client):
    params = dict(field="customer_id", value=-1, sort="id", desc=True, limit=1)
    first = client.get("/pets", params=params).json()
    second = client.get("/pets", params={**params, "offset": 1}).json()
    assert [pet["id"] for pet in first] == [-1]
    assert [pet["id"] for pet in second] == [-2]
    invalid = ("field=name", "value=Рекс", "field=bogus&value=1", "limit=201", "offset=-1")
    for query in invalid:
        assert client.get(f"/pets?{query}").status_code == 422


def test_people_schema(client):
    paths = client.get("/openapi.json").json()["paths"]
    for resource in ("customers", "pets"):
        detail = paths[f"/{resource}/{{item_id}}"]
        for method in ("get", "put", "delete"):
            operation = detail[method]
            assert [p["name"] for p in operation["parameters"]] == ["item_id"]
            assert {"404", "409", "422", "503"} <= operation["responses"].keys()
