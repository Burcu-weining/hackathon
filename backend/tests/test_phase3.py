import pytest
from app.errors import AppError
from app.models import AnalysisResult, DetectedObject


class FakeAI:
    async def analyze(self, image: bytes, mime_type: str):
        assert image and mime_type == "image/jpeg"
        return AnalysisResult(objects=[DetectedObject(name="Bottle opener", category="Kitchen utensil", description="Small red opener", colors=["red"], possible_uses=["opening bottles"], bounding_box={"x_min": 0.1, "y_min": 0.2, "x_max": 0.3, "y_max": 0.6})])

    async def embed_document(self, text: str):
        return [1.0, 0.0, 0.0]

    async def embed_query(self, text: str):
        return [1.0, 0.0, 0.0]


def enable_fake_ai(app):
    app.state.services.vision = FakeAI()
    app.state.services.embeddings = FakeAI()


def test_ai_analysis_confirmation_and_semantic_search(client, app):
    enable_fake_ai(app)
    location = client.post("/api/v1/locations", json={"name": "Kitchen drawer", "location_type": "drawer"}).json()
    scan = client.post("/api/v1/scans", data={"location_id": location["id"]}, files={"image": ("drawer.jpg", __import__("tests.test_api", fromlist=["image_bytes"]).image_bytes(), "image/jpeg")}).json()
    analysis = client.post(f"/api/v1/scans/{scan['id']}/analyze")
    assert analysis.status_code == 200
    detection = analysis.json()["objects"][0]
    assert detection["bounding_box"]["x_min"] == 0.1
    confirmed = client.post(f"/api/v1/scans/{scan['id']}/confirm", json={"detections": [{"detection": detection} ]})
    assert confirmed.status_code == 201
    assert confirmed.json()[0]["embedding_status"] == "ready"
    search = client.get("/api/v1/search", params={"q": "the red thing used to open bottles"})
    assert search.status_code == 200
    assert search.json()["results"][0]["object"]["name"] == "Bottle opener"


def test_invalid_bounding_box_is_rejected():
    with pytest.raises(ValueError):
        DetectedObject(name="thing", bounding_box={"x_min": 0.8, "y_min": 0, "x_max": 0.2, "y_max": 1})


def test_embedding_failure_does_not_lose_confirmed_object(client, app):
    class FailingEmbedding(FakeAI):
        async def embed_document(self, text: str): raise AppError(502, "temporary provider failure", "embedding_failed")
    app.state.services.vision = FakeAI()
    app.state.services.embeddings = FailingEmbedding()
    location = client.post("/api/v1/locations", json={"name": "Desk", "location_type": "desk"}).json()
    scan = client.post("/api/v1/scans", data={"location_id": location["id"]}, files={"image": ("desk.jpg", __import__("tests.test_api", fromlist=["image_bytes"]).image_bytes(), "image/jpeg")}).json()
    detection = {"name": "Keys", "description": "Silver keys", "colors": ["silver"]}
    response = client.post(f"/api/v1/scans/{scan['id']}/confirm", json={"detections": [{"detection": detection}]})
    assert response.status_code == 201
    assert response.json()[0]["embedding_status"] == "failed"

