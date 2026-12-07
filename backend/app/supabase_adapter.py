from datetime import datetime
import json
from uuid import UUID

from supabase import Client, create_client

from .config import Settings
from .errors import AppError
from .models import Location, LocationCreate, LocationUpdate, ObjectCreate, ObjectRecord, ObjectUpdate, ScanRecord, SightPoint, User


def make_client(settings: Settings) -> Client:
    if not settings.supabase_url or not settings.supabase_service_role_key:
        raise RuntimeError("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required for the Supabase adapter.")
    return create_client(settings.supabase_url, settings.supabase_service_role_key)


class SupabaseRepository:
    """Supabase implementation. RLS remains the final authorization boundary."""

    def __init__(self, client: Client):
        self.client = client

    @staticmethod
    def _one(response, kind: str):
        if not response.data:
            raise AppError(404, f"{kind.title()} not found.", f"{kind}_not_found")
        return response.data[0]

    def create_location(self, user: User, data: LocationCreate):
        row = {**data.model_dump(), "owner_id": str(user.id)}
        return Location.model_validate(self._one(self.client.table("locations").insert(row).execute(), "location"))

    def list_locations(self, user: User):
        response = self.client.table("locations").select("*").eq("owner_id", str(user.id)).order("name").execute()
        return [Location.model_validate(row) for row in response.data]

    def get_location(self, user: User, location_id: UUID):
        response = self.client.table("locations").select("*").eq("id", str(location_id)).eq("owner_id", str(user.id)).execute()
        return Location.model_validate(response.data[0]) if response.data else None

    def update_location(self, user: User, location_id: UUID, data: LocationUpdate):
        row = {**data.model_dump(exclude_unset=True), "updated_at": datetime.utcnow().isoformat()}
        response = self.client.table("locations").update(row).eq("id", str(location_id)).eq("owner_id", str(user.id)).execute()
        return Location.model_validate(self._one(response, "location"))

    def delete_location(self, user: User, location_id: UUID):
        response = self.client.table("locations").delete().eq("id", str(location_id)).eq("owner_id", str(user.id)).execute()
        if not response.data: raise AppError(404, "Location not found.", "location_not_found")

    def create_object(self, user: User, data: ObjectCreate):
        response = self.client.table("objects").insert({**data.model_dump(), "owner_id": str(user.id)}).execute()
        return ObjectRecord.model_validate(self._one(response, "object"))

    def list_objects(self, user: User):
        response = self.client.table("objects").select("*").eq("owner_id", str(user.id)).order("updated_at", desc=True).execute()
        return [ObjectRecord.model_validate(row) for row in response.data]

    def get_object(self, user: User, object_id: UUID):
        response = self.client.table("objects").select("*").eq("id", str(object_id)).eq("owner_id", str(user.id)).execute()
        return ObjectRecord.model_validate(response.data[0]) if response.data else None

    def update_object(self, user: User, object_id: UUID, data: ObjectUpdate):
        response = self.client.table("objects").update(data.model_dump(exclude_unset=True)).eq("id", str(object_id)).eq("owner_id", str(user.id)).execute()
        return ObjectRecord.model_validate(self._one(response, "object"))

    def delete_object(self, user: User, object_id: UUID):
        response = self.client.table("objects").delete().eq("id", str(object_id)).eq("owner_id", str(user.id)).execute()
        if not response.data: raise AppError(404, "Object not found.", "object_not_found")

    def create_scan(self, user: User, location_id: UUID, image_path: str, captured_at: datetime | None):
        row = {"owner_id": str(user.id), "location_id": str(location_id), "image_path": image_path, "captured_at": (captured_at or datetime.utcnow()).isoformat()}
        response = self.client.table("scans").insert(row).execute()
        return ScanRecord.model_validate(self._one(response, "scan"))

    def list_scans(self, user: User):
        response = self.client.table("scans").select("*").eq("owner_id", str(user.id)).order("created_at", desc=True).execute()
        return [ScanRecord.model_validate(row) for row in response.data]

    def get_scan(self, user: User, scan_id: UUID):
        response = self.client.table("scans").select("*").eq("id", str(scan_id)).eq("owner_id", str(user.id)).execute()
        return ScanRecord.model_validate(response.data[0]) if response.data else None

    def delete_scan(self, user: User, scan_id: UUID):
        response = self.client.table("scans").delete().eq("id", str(scan_id)).eq("owner_id", str(user.id)).execute()
        if not response.data: raise AppError(404, "Scan not found.", "scan_not_found")

    def create_sighting(self, user: User, scan_id: UUID, data: SightPoint):
        row = {"id": str(data.id), "owner_id": str(user.id), "scan_id": str(scan_id), "object_id": str(data.object_id), "location_id": str(data.location_id), "observed_description": data.observed_description, "confidence": data.confidence, "bounding_box": data.bounding_box, "nearby_objects": data.nearby_objects, "relative_position": data.relative_position, "confirmed_by_user": data.confirmed_by_user, "observed_at": data.observed_at.isoformat()}
        response = self.client.table("object_sightings").insert(row).execute()
        return SightPoint.model_validate(self._one(response, "sighting"))

    def list_sightings(self, user: User, scan_id: UUID):
        response = self.client.table("object_sightings").select("*").eq("scan_id", str(scan_id)).eq("owner_id", str(user.id)).order("observed_at", desc=True).execute()
        return [SightPoint.model_validate(row) for row in response.data]

    def object_history(self, user: User, object_id: UUID):
        response = self.client.table("object_sightings").select("*").eq("object_id", str(object_id)).eq("owner_id", str(user.id)).order("observed_at", desc=True).execute()
        return [SightPoint.model_validate(row) for row in response.data]

    def update_sighting(self, user: User, sighting_id: UUID, bounding_box, confirmed_by_user=None):
        row = {"bounding_box": bounding_box}
        if confirmed_by_user is not None: row["confirmed_by_user"] = confirmed_by_user
        response = self.client.table("object_sightings").update(row).eq("id", str(sighting_id)).eq("owner_id", str(user.id)).execute()
        return SightPoint.model_validate(self._one(response, "sighting"))

    def location_path(self, user: User, location_id: UUID):
        path = []
        current = self.get_location(user, location_id)
        visited = set()
        while current and current.id not in visited:
            visited.add(current.id); path.append(current.name)
            current = self.get_location(user, current.parent_id) if current.parent_id else None
        return list(reversed(path))

    def latest_scan_for_location(self, user: User, location_id: UUID):
        response = self.client.table("scans").select("*").eq("location_id", str(location_id)).eq("owner_id", str(user.id)).order("created_at", desc=True).limit(1).execute()
        return ScanRecord.model_validate(response.data[0]) if response.data else None

    def search_objects(self, user: User, query: str, query_embedding, threshold: float, limit: int = 20):
        objects = self.list_objects(user)
        semantic_scores = {}
        if query_embedding:
            response = self.client.rpc("match_objects", {"query_embedding": json.dumps(query_embedding), "match_threshold": threshold, "match_count": limit, "requesting_user": str(user.id)}).execute()
            semantic_scores = {str(row["object_id"]): float(row["similarity"]) for row in response.data}
        terms = {term for term in query.lower().split() if len(term) > 1}
        ranked = []
        for item in objects:
            text = " ".join([item.name, item.category or "", item.description or "", item.color or "", " ".join(item.aliases), " ".join(item.possible_uses)]).lower()
            keyword = sum(1 for term in terms if term in text) / max(len(terms), 1)
            score = max(keyword, semantic_scores.get(str(item.id), 0.0))
            if score >= threshold or keyword > 0: ranked.append((score, item))
        return [item for _, item in sorted(ranked, key=lambda pair: pair[0], reverse=True)[:limit]]
