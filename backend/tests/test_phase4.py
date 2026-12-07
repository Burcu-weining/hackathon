from datetime import UTC, datetime, timedelta

from tests.test_api import image_bytes


def test_history_freshness_correction_and_lost_search(client):
    location = client.post("/api/v1/locations", json={"name": "Bedroom", "location_type": "room"}).json()
    object_item = client.post("/api/v1/objects", json={"name": "Mum's glasses", "aliases": ["reading glasses"], "personal_notes": "Keep in the hard case"}).json()
    captured = (datetime.now(UTC) - timedelta(days=31)).isoformat()
    scan = client.post("/api/v1/scans", data={"location_id": location["id"], "captured_at": captured}, files={"image": ("desk.jpg", image_bytes(), "image/jpeg")}).json()
    sighting = client.post(f"/api/v1/scans/{scan['id']}/sightings", json={"object_id": object_item["id"], "bounding_box": {"x_min": 0.1, "y_min": 0.1, "x_max": 0.3, "y_max": 0.4}}).json()
    details = client.get(f"/api/v1/objects/{object_item['id']}/details")
    assert details.status_code == 200
    assert details.json()["freshness"]["is_outdated"] is True
    assert details.json()["history"][0]["location_path"] == ["Bedroom"]
    corrected = client.patch(f"/api/v1/sightings/{sighting['id']}", json={"bounding_box": {"x_min": 0.2, "y_min": 0.2, "x_max": 0.5, "y_max": 0.6}})
    assert corrected.status_code == 200
    assert corrected.json()["confirmed_by_user"] is True
    session = client.post(f"/api/v1/objects/{object_item['id']}/lost-search")
    assert session.status_code == 200
    assert session.json()["suggestions"][0]["evidence"] == "Recorded sighting in your history"
    session_id = session.json()["id"]
    checked = client.post(f"/api/v1/lost-search/{session_id}/check/{location['id']}")
    assert checked.json()["suggestions"][0]["checked"] is True
    assert client.post(f"/api/v1/lost-search/{session_id}/found").json()["status"] == "found"


def test_rescan_comparison_uses_careful_not_detected_language(client):
    location = client.post("/api/v1/locations", json={"name": "Desk", "location_type": "desk"}).json()
    object_item = client.post("/api/v1/objects", json={"name": "Work keys", "aliases": ["office keys"]}).json()
    first = client.post("/api/v1/scans", data={"location_id": location["id"]}, files={"image": ("first.jpg", image_bytes(), "image/jpeg")}).json()
    client.post(f"/api/v1/scans/{first['id']}/sightings", json={"object_id": object_item["id"]})
    latest = client.post("/api/v1/scans", data={"location_id": location["id"]}, files={"image": ("latest.jpg", image_bytes(), "image/jpeg")}).json()
    comparison = client.post(f"/api/v1/scans/{latest['id']}/compare", json={"detected_names": []})
    assert comparison.status_code == 200
    assert comparison.json()["not_detected_in_latest_scan"] == [object_item["id"]]
    assert "Not detected" in comparison.json()["note"]
