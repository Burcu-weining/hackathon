from io import BytesIO

from PIL import Image


def image_bytes(format="JPEG"):
    buffer = BytesIO()
    Image.new("RGB", (16, 16), "white").save(buffer, format=format)
    return buffer.getvalue()


def test_health_and_auth_requirement(app):
    from fastapi.testclient import TestClient
    from app.auth import get_current_user

    app.dependency_overrides.pop(get_current_user)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/api/v1/locations").status_code == 401


def test_location_hierarchy_and_child_delete_protection(client):
    root = client.post("/api/v1/locations", json={"name": "Bedroom", "location_type": "room"}).json()
    child = client.post("/api/v1/locations", json={"name": "Top drawer", "location_type": "drawer", "parent_id": root["id"]}).json()
    assert child["parent_id"] == root["id"]
    assert len(client.get("/api/v1/locations").json()) == 2
    assert client.delete(f"/api/v1/locations/{root['id']}").status_code == 409


def test_object_scan_sighting_history_and_delete(client):
    location = client.post("/api/v1/locations", json={"name": "Desk", "location_type": "furniture"}).json()
    object_item = client.post("/api/v1/objects", json={"name": "Blue passport", "color": "blue"}).json()
    response = client.post("/api/v1/scans", data={"location_id": location["id"]}, files={"image": ("desk.jpg", image_bytes(), "image/jpeg")})
    assert response.status_code == 201
    scan = response.json()
    assert client.post(f"/api/v1/scans/{scan['id']}/sightings", json={"object_id": object_item["id"], "confidence": 0.98}).status_code == 201
    assert len(client.get(f"/api/v1/objects/{object_item['id']}/history").json()) == 1
    assert client.delete(f"/api/v1/scans/{scan['id']}").status_code == 200


def test_upload_validation(client):
    response = client.post("/api/v1/scans", data={"location_id": "00000000-0000-0000-0000-000000000000"}, files={"image": ("note.txt", b"not an image", "text/plain")})
    assert response.status_code == 415

