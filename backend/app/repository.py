from collections import defaultdict
from datetime import UTC, datetime
from uuid import UUID

from .errors import AppError
from .models import Location, LocationCreate, LocationUpdate, ObjectCreate, ObjectRecord, ObjectUpdate, ScanRecord, SightPoint, User, new_id


def now() -> datetime:
    return datetime.now(UTC)


class MemoryRepository:
    """Deterministic local repository for tests and credential-free development."""

    def __init__(self):
        self.locations: dict[UUID, Location] = {}
        self.objects: dict[UUID, ObjectRecord] = {}
        self.scans: dict[UUID, ScanRecord] = {}
        self.sightings: dict[UUID, list[SightPoint]] = defaultdict(list)

    def create_location(self, user: User, data: LocationCreate) -> Location:
        if data.parent_id and not self.get_location(user, data.parent_id):
            raise AppError(404, "Parent location not found.", "parent_location_not_found")
        stamp = now()
        item = Location(id=new_id(), owner_id=user.id, created_at=stamp, updated_at=stamp, **data.model_dump())
        self.locations[item.id] = item
        return item

    def list_locations(self, user: User) -> list[Location]:
        return sorted((x for x in self.locations.values() if x.owner_id == user.id), key=lambda x: x.name.lower())

    def get_location(self, user: User, location_id: UUID) -> Location | None:
        item = self.locations.get(location_id)
        return item if item and item.owner_id == user.id else None

    def update_location(self, user: User, location_id: UUID, data: LocationUpdate) -> Location:
        item = self.get_location(user, location_id)
        if not item:
            raise AppError(404, "Location not found.", "location_not_found")
        updated = item.model_copy(update={**data.model_dump(exclude_unset=True), "updated_at": now()})
        self.locations[location_id] = updated
        return updated

    def delete_location(self, user: User, location_id: UUID) -> None:
        if not self.get_location(user, location_id):
            raise AppError(404, "Location not found.", "location_not_found")
        if any(x.parent_id == location_id and x.owner_id == user.id for x in self.locations.values()):
            raise AppError(409, "Delete child locations first.", "location_has_children")
        del self.locations[location_id]

    def create_object(self, user: User, data: ObjectCreate) -> ObjectRecord:
        stamp = now()
        item = ObjectRecord(id=new_id(), owner_id=user.id, created_at=stamp, updated_at=stamp, **data.model_dump())
        self.objects[item.id] = item
        return item

    def list_objects(self, user: User) -> list[ObjectRecord]:
        return sorted((x for x in self.objects.values() if x.owner_id == user.id), key=lambda x: x.updated_at, reverse=True)

    def get_object(self, user: User, object_id: UUID) -> ObjectRecord | None:
        item = self.objects.get(object_id)
        return item if item and item.owner_id == user.id else None

    def update_object(self, user: User, object_id: UUID, data: ObjectUpdate) -> ObjectRecord:
        item = self.get_object(user, object_id)
        if not item:
            raise AppError(404, "Object not found.", "object_not_found")
        updated = item.model_copy(update={**data.model_dump(exclude_unset=True), "updated_at": now()})
        self.objects[object_id] = updated
        return updated

    def delete_object(self, user: User, object_id: UUID) -> None:
        if not self.get_object(user, object_id):
            raise AppError(404, "Object not found.", "object_not_found")
        del self.objects[object_id]

    def create_scan(self, user: User, location_id: UUID, image_path: str, captured_at: datetime | None) -> ScanRecord:
        if not self.get_location(user, location_id):
            raise AppError(404, "Location not found.", "location_not_found")
        item = ScanRecord(id=new_id(), owner_id=user.id, location_id=location_id, image_path=image_path, captured_at=captured_at or now(), created_at=now())
        self.scans[item.id] = item
        return item

    def list_scans(self, user: User) -> list[ScanRecord]:
        return sorted((x for x in self.scans.values() if x.owner_id == user.id), key=lambda x: x.created_at, reverse=True)

    def get_scan(self, user: User, scan_id: UUID) -> ScanRecord | None:
        item = self.scans.get(scan_id)
        return item if item and item.owner_id == user.id else None

    def delete_scan(self, user: User, scan_id: UUID) -> None:
        if not self.get_scan(user, scan_id):
            raise AppError(404, "Scan not found.", "scan_not_found")
        del self.scans[scan_id]
        self.sightings.pop(scan_id, None)

    def create_sighting(self, user: User, scan_id: UUID, data: SightPoint) -> SightPoint:
        scan = self.get_scan(user, scan_id)
        if not scan or not self.get_object(user, data.object_id):
            raise AppError(404, "Scan or object not found.", "resource_not_found")
        self.sightings[scan_id].append(data)
        return data

    def list_sightings(self, user: User, scan_id: UUID) -> list[SightPoint]:
        if not self.get_scan(user, scan_id):
            raise AppError(404, "Scan not found.", "scan_not_found")
        return self.sightings.get(scan_id, [])

    def object_history(self, user: User, object_id: UUID) -> list[SightPoint]:
        if not self.get_object(user, object_id):
            raise AppError(404, "Object not found.", "object_not_found")
        return sorted((s for values in self.sightings.values() for s in values if s.object_id == object_id), key=lambda x: x.observed_at, reverse=True)

    def update_sighting(self, user: User, sighting_id: UUID, bounding_box: dict[str, float] | None, confirmed_by_user: bool | None = None) -> SightPoint:
        for scan_id, values in self.sightings.items():
            for index, sighting in enumerate(values):
                if sighting.id == sighting_id and sighting.location_id and self.get_scan(user, scan_id):
                    updated = sighting.model_copy(update={"bounding_box": bounding_box, **({"confirmed_by_user": confirmed_by_user} if confirmed_by_user is not None else {})})
                    values[index] = updated
                    return updated
        raise AppError(404, "Sighting not found.", "sighting_not_found")

    def location_path(self, user: User, location_id: UUID) -> list[str]:
        path: list[str] = []
        current = self.get_location(user, location_id)
        visited: set[UUID] = set()
        while current and current.id not in visited:
            visited.add(current.id)
            path.append(current.name)
            current = self.get_location(user, current.parent_id) if current.parent_id else None
        return list(reversed(path))

    def latest_scan_for_location(self, user: User, location_id: UUID) -> ScanRecord | None:
        scans = [scan for scan in self.list_scans(user) if scan.location_id == location_id]
        return scans[0] if scans else None

    def search_objects(self, user: User, query: str, query_embedding: list[float] | None, threshold: float, limit: int = 20):
        from .ai import cosine_similarity
        terms = {term for term in query.lower().split() if len(term) > 1}
        ranked = []
        for item in self.list_objects(user):
            text = " ".join([item.name, item.category or "", item.description or "", item.color or "", " ".join(item.aliases), " ".join(item.possible_uses)]).lower()
            keyword = sum(1 for term in terms if term in text) / max(len(terms), 1)
            semantic = cosine_similarity(query_embedding, item.embedding) if query_embedding and item.embedding else 0.0
            score = max(keyword, semantic)
            if score >= threshold or keyword > 0:
                ranked.append((score, item))
        return [item for _, item in sorted(ranked, key=lambda pair: pair[0], reverse=True)[:limit]]
