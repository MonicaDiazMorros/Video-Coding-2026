
def test_root(client):
    response = client.get("/")

    assert response.status_code == 200


# Example GET endpoint
def test_get_items(client):
    response = client.get("/items")

    assert response.status_code == 200


# Example GET endpoint with an ID
def test_get_item_by_id(client):
    response = client.get("/items/1")

    assert response.status_code in (200, 404)


# Example POST endpoint
def test_create_item(client):
    payload = {
        "name": "Test item"
    }

    response = client.post("/items", json=payload)

    assert response.status_code in (200, 201, 422)


# Example invalid request
def test_create_item_invalid(client):
    response = client.post("/items", json={})

    assert response.status_code in (400, 422)
