from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi import UploadFile

from .errors import AppError
from .ai import EmbeddingProvider, RateLimiter, VisionProvider, searchable_text
from .models import AnalysisResult, CompareScanRequest, ConfirmScanRequest, Freshness, HistoryEntry, Location, LocationCreate, LocationUpdate, LostSearchSession, LostSearchSuggestion, ObjectCreate, ObjectDetails, ObjectRecord, ObjectUpdate, ScanCreate, ScanRecord, ScanComparison, SearchResponse, SearchResult, SightPoint, SightPointCreate, User
from .repository import MemoryRepository
from .storage import ImageStorage


class AppServices:
    def __init__(self, repository: MemoryRepository, storage: ImageStorage, vision: VisionProvider | None = None, embeddings: EmbeddingProvider | None = None, limiter: RateLimiter | None = None, similarity_threshold: float = 0.35):
        self.repository = repository
        self.storage = storage
        self.vision = vision
        self.embeddings = embeddings
        self.limiter = limiter
        self.similarity_threshold = similarity_threshold
        self.lost_sessions: dict[UUID, LostSearchSession] = {}

    def create_location(self, user: User, data: LocationCreate) -> Location: return self.repository.create_location(user, data)
    def list_locations(self, user: User) -> list[Location]: return self.repository.list_locations(user)
    def update_location(self, user: User, item_id: UUID, data: LocationUpdate) -> Location: return self.repository.update_location(user, item_id, data)
    def delete_location(self, user: User, item_id: UUID) -> None: return self.repository.delete_location(user, item_id)
    def create_object(self, user: User, data: ObjectCreate) -> ObjectRecord: return self.repository.create_object(user, data)
    def list_objects(self, user: User) -> list[ObjectRecord]: return self.repository.list_objects(user)
    def update_object(self, user: User, item_id: UUID, data: ObjectUpdate) -> ObjectRecord: return self.repository.update_object(user, item_id, data)
    def delete_object(self, user: User, item_id: UUID) -> None: return self.repository.delete_object(user, item_id)

    async def create_scan(self, user: User, data: ScanCreate, upload: UploadFile) -> ScanRecord:
        path = await self.storage.save(user.id, upload)
        try:
            return self.repository.create_scan(user, data.location_id, path, data.captured_at)
        except Exception:
            self.storage.delete(path)
            raise

    def list_scans(self, user: User) -> list[ScanRecord]: return self.repository.list_scans(user)
    def get_scan(self, user: User, scan_id: UUID) -> ScanRecord:
        scan = self.repository.get_scan(user, scan_id)
        if not scan: raise AppError(404, "Scan not found.", "scan_not_found")
        return scan
    def delete_scan(self, user: User, scan_id: UUID) -> None:
        scan = self.get_scan(user, scan_id)
        self.repository.delete_scan(user, scan_id)
        self.storage.delete(scan.image_path)

    def create_sighting(self, user: User, scan_id: UUID, data: SightPointCreate) -> SightPoint:
        scan = self.get_scan(user, scan_id)
        point = SightPoint(object_id=data.object_id, scan_id=scan_id, location_id=scan.location_id, observed_at=scan.captured_at or scan.created_at, **data.model_dump(exclude={"object_id"}))
        return self.repository.create_sighting(user, scan_id, point)

    def sightings(self, user: User, scan_id: UUID) -> list[SightPoint]: return self.repository.list_sightings(user, scan_id)
    def history(self, user: User, object_id: UUID) -> list[SightPoint]: return self.repository.object_history(user, object_id)

    @staticmethod
    def freshness(observed_at: datetime, now_value: datetime | None = None) -> Freshness:
        current = now_value or datetime.now(UTC)
        age = max(0, int((current - observed_at).total_seconds()))
        minutes = age // 60
        days = age // 86400
        if minutes < 2: label = "Just seen"
        elif minutes < 60: label = f"Seen {minutes} minutes ago"
        elif days < 1: label = f"Seen {age // 3600} hours ago"
        elif days == 1: label = "Last seen yesterday"
        else: label = f"Last seen {days} days ago"
        return Freshness(label=label, age_seconds=age, is_outdated=days >= 30)

    def object_details(self, user: User, object_id: UUID) -> ObjectDetails:
        item = self.repository.get_object(user, object_id)
        if not item: raise AppError(404, "Object not found.", "object_not_found")
        entries: list[HistoryEntry] = []
        for point in self.repository.object_history(user, object_id):
            scan = self.repository.get_scan(user, point.scan_id)
            entries.append(HistoryEntry(**point.model_dump(), image_path=scan.image_path if scan else None, location_path=self.repository.location_path(user, point.location_id), freshness=self.freshness(point.observed_at)))
        return ObjectDetails(**item.model_dump(), history=entries, freshness=entries[0].freshness if entries else None)

    def correct_sighting(self, user: User, sighting_id: UUID, bounding_box: dict[str, float] | None, confirmed_by_user: bool = True) -> SightPoint:
        return self.repository.update_sighting(user, sighting_id, bounding_box, confirmed_by_user)

    def lost_search(self, user: User, object_id: UUID) -> LostSearchSession:
        details = self.object_details(user, object_id)
        grouped: dict[UUID, list[HistoryEntry]] = {}
        for entry in details.history:
            grouped.setdefault(entry.location_id, []).append(entry)
        suggestions = [LostSearchSuggestion(location_id=location_id, location_path=entries[0].location_path, evidence="Recorded sighting in your history", times_recorded=len(entries), last_seen=entries[0].observed_at) for location_id, entries in sorted(grouped.items(), key=lambda pair: pair[1][0].observed_at, reverse=True)]
        session = LostSearchSession(id=uuid4(), object_id=object_id, suggestions=suggestions, created_at=datetime.now(UTC))
        self.lost_sessions[session.id] = session
        return session

    def check_lost_location(self, user: User, session_id: UUID, location_id: UUID) -> LostSearchSession:
        session = self.lost_sessions.get(session_id)
        if not session or not self.repository.get_object(user, session.object_id): raise AppError(404, "Lost-object session not found.", "lost_session_not_found")
        if location_id not in session.checked_location_ids: session.checked_location_ids.append(location_id)
        session.suggestions = [suggestion.model_copy(update={"checked": suggestion.location_id in session.checked_location_ids}) for suggestion in session.suggestions]
        return session

    def mark_found(self, user: User, session_id: UUID) -> LostSearchSession:
        session = self.lost_sessions.get(session_id)
        if not session or not self.repository.get_object(user, session.object_id): raise AppError(404, "Lost-object session not found.", "lost_session_not_found")
        session.status = "found"
        return session

    def compare_scan(self, user: User, scan_id: UUID, request: CompareScanRequest) -> ScanComparison:
        scan = self.get_scan(user, scan_id)
        previous = self.repository.get_scan(user, request.previous_scan_id) if request.previous_scan_id else self.repository.latest_scan_for_location(user, scan.location_id)
        if previous and previous.id == scan.id:
            scans = [item for item in self.repository.list_scans(user) if item.location_id == scan.location_id and item.id != scan.id]
            previous = scans[0] if scans else None
        previous_sightings = self.repository.list_sightings(user, previous.id) if previous else []
        names = {name.strip().lower() for name in request.detected_names if name.strip()}
        detected_ids: list[UUID] = []
        for sighting in previous_sightings:
            item = self.repository.get_object(user, sighting.object_id)
            if item and (item.name.lower() in names or any(alias.lower() in names for alias in item.aliases)):
                detected_ids.append(item.id)
        previous_ids = {sighting.object_id for sighting in previous_sightings}
        newly_detected = [name for name in request.detected_names if not any(name.lower() in (self.repository.get_object(user, object_id).name.lower() if self.repository.get_object(user, object_id) else "") for object_id in previous_ids)]
        return ScanComparison(scan_id=scan_id, previous_scan_id=previous.id if previous else None, previously_recorded_detected=detected_ids, newly_detected=newly_detected, not_detected_in_latest_scan=sorted(previous_ids - set(detected_ids), key=str))

    async def analyze_scan(self, user: User, scan_id: UUID) -> AnalysisResult:
        if not self.vision:
            raise AppError(503, "Gemini is not configured. Add GEMINI_API_KEY before running AI analysis.", "ai_not_configured")
        if self.limiter: self.limiter.check(user.id)
        scan = self.get_scan(user, scan_id)
        image = self.storage.read(scan.image_path)
        mime_type = "image/jpeg"
        if scan.image_path.endswith(".png"): mime_type = "image/png"
        if scan.image_path.endswith(".webp"): mime_type = "image/webp"
        return await self.vision.analyze(image, mime_type)

    async def confirm_scan(self, user: User, scan_id: UUID, request: ConfirmScanRequest) -> list[ObjectRecord]:
        scan = self.get_scan(user, scan_id)
        confirmed: list[ObjectRecord] = []
        for item in request.detections:
            if item.existing_object_id:
                current = self.repository.get_object(user, item.existing_object_id)
                if not current: raise AppError(404, "Selected existing object was not found.", "object_not_found")
                object_record = current
            else:
                d = item.detection
                object_record = self.repository.create_object(user, ObjectCreate(name=d.name, category=d.category, description=d.description, color=", ".join(d.colors) or None, visual_characteristics="; ".join(d.distinguishing_features), materials=d.materials, possible_uses=d.possible_uses))
            point = SightPoint(object_id=object_record.id, scan_id=scan_id, location_id=scan.location_id, observed_description=item.detection.description, bounding_box=item.detection.bounding_box, nearby_objects=item.detection.nearby_objects, relative_position=item.detection.relative_position, observed_at=scan.captured_at or scan.created_at)
            self.repository.create_sighting(user, scan_id, point)
            if self.embeddings:
                try:
                    vector = await self.embeddings.embed_document(searchable_text(object_record.name, object_record.category, object_record.description, object_record.color, object_record.materials, object_record.possible_uses, object_record.aliases, object_record.visual_characteristics))
                    updated = self.repository.update_object(user, object_record.id, ObjectUpdate(embedding=vector, embedding_status="ready", embedding_error=None))
                    object_record = updated
                except AppError as exc:
                    object_record = self.repository.update_object(user, object_record.id, ObjectUpdate(embedding_status="failed", embedding_error=exc.message))
            confirmed.append(object_record)
        return confirmed

    def potential_matches(self, user: User, detection_name: str, description: str | None = None) -> list[ObjectRecord]:
        query = f"{detection_name} {description or ''}".lower()
        return [item for item in self.repository.list_objects(user) if detection_name.lower() in item.name.lower() or (item.description and any(word in item.description.lower() for word in query.split()))][:5]

    async def search(self, user: User, query: str) -> SearchResponse:
        query_embedding = await self.embeddings.embed_query(query) if self.embeddings else None
        objects = self.repository.search_objects(user, query, query_embedding, self.similarity_threshold)
        results = []
        for item in objects:
            history = self.repository.object_history(user, item.id)
            results.append(SearchResult(object=item, score=1.0, last_sighting=history[0] if history else None))
        return SearchResponse(query=query, results=results, searched_semantically=bool(query_embedding))

    async def regenerate_embedding(self, user: User, object_id: UUID) -> ObjectRecord:
        if not self.embeddings: raise AppError(503, "Embedding provider is not configured.", "ai_not_configured")
        item = self.repository.get_object(user, object_id)
        if not item: raise AppError(404, "Object not found.", "object_not_found")
        vector = await self.embeddings.embed_document(searchable_text(item.name, item.category, item.description, item.color, item.materials, item.possible_uses, item.aliases, item.visual_characteristics))
        return self.repository.update_object(user, object_id, ObjectUpdate(embedding=vector, embedding_status="ready", embedding_error=None))
