from datetime import datetime, timedelta, UTC
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class User(BaseModel):
    id: UUID
    email: str | None = None


class LocationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    location_type: str = Field(default="room", min_length=1, max_length=40)
    parent_id: UUID | None = None


class LocationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    location_type: str | None = Field(default=None, min_length=1, max_length=40)


class Location(LocationCreate):
    id: UUID
    owner_id: UUID
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class ObjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    category: str | None = Field(default=None, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    color: str | None = Field(default=None, max_length=80)
    visual_characteristics: str | None = Field(default=None, max_length=2000)
    materials: list[str] = Field(default_factory=list)
    possible_uses: list[str] = Field(default_factory=list)
    aliases: list[str] = Field(default_factory=list)
    owner_label: str | None = Field(default=None, max_length=160)
    personal_notes: str | None = Field(default=None, max_length=2000)


class ObjectUpdate(ObjectCreate):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    embedding: list[float] | None = None
    embedding_status: str | None = None
    embedding_error: str | None = None


class ObjectRecord(ObjectCreate):
    id: UUID
    owner_id: UUID
    created_at: datetime
    updated_at: datetime
    embedding_status: str = "pending"
    embedding_error: str | None = None
    embedding: list[float] | None = None


class SightPoint(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    object_id: UUID
    scan_id: UUID
    location_id: UUID
    observed_description: str | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)
    bounding_box: dict[str, float] | None = None
    nearby_objects: list[str] = Field(default_factory=list)
    relative_position: str | None = None
    confirmed_by_user: bool = False
    observed_at: datetime


class SightPointCreate(BaseModel):
    object_id: UUID
    observed_description: str | None = Field(default=None, max_length=2000)
    confidence: float | None = Field(default=None, ge=0, le=1)
    bounding_box: dict[str, float] | None = None
    nearby_objects: list[str] = Field(default_factory=list)
    relative_position: str | None = Field(default=None, max_length=1000)
    confirmed_by_user: bool = False


class SightingCorrection(BaseModel):
    bounding_box: dict[str, float] | None = None
    confirmed_by_user: bool = True

    from pydantic import field_validator
    @field_validator("bounding_box")
    @classmethod
    def validate_box(cls, box):
        if box is None: return None
        if set(box) != {"x_min", "y_min", "x_max", "y_max"} or not all(0 <= value <= 1 for value in box.values()) or box["x_min"] >= box["x_max"] or box["y_min"] >= box["y_max"]:
            raise ValueError("Bounding boxes must be normalized and ordered between 0 and 1.")
        return box


class Freshness(BaseModel):
    label: str
    age_seconds: int
    is_outdated: bool


class HistoryEntry(SightPoint):
    image_path: str | None = None
    image_url: str | None = None
    location_path: list[str] = Field(default_factory=list)
    freshness: Freshness


class ObjectDetails(ObjectRecord):
    history: list[HistoryEntry] = Field(default_factory=list)
    freshness: Freshness | None = None


class UserPreferences(BaseModel):
    language: str = Field(default="en", pattern="^(en|zh-TW)$")
    voice_language: str = Field(default="en-US", pattern="^(en-US|zh-TW)$")
    simplified_interface: bool = False


class ScanComparison(BaseModel):
    scan_id: UUID
    previous_scan_id: UUID | None = None
    previously_recorded_detected: list[UUID] = Field(default_factory=list)
    newly_detected: list[str] = Field(default_factory=list)
    not_detected_in_latest_scan: list[UUID] = Field(default_factory=list)
    note: str = "Not detected does not mean missing; the object may be hidden or outside the frame."


class CompareScanRequest(BaseModel):
    detected_names: list[str] = Field(default_factory=list, max_length=100)
    previous_scan_id: UUID | None = None


class LostSearchSuggestion(BaseModel):
    location_id: UUID
    location_path: list[str] = Field(default_factory=list)
    evidence: str
    times_recorded: int
    last_seen: datetime | None = None
    checked: bool = False


class LostSearchSession(BaseModel):
    id: UUID
    object_id: UUID
    status: str = "active"
    checked_location_ids: list[UUID] = Field(default_factory=list)
    suggestions: list[LostSearchSuggestion] = Field(default_factory=list)
    created_at: datetime


class ScanCreate(BaseModel):
    location_id: UUID
    captured_at: datetime | None = None


class ScanRecord(ScanCreate):
    id: UUID
    owner_id: UUID
    image_path: str
    image_url: str | None = None
    created_at: datetime


class ScanWithObjects(ScanRecord):
    sightings: list[SightPoint] = Field(default_factory=list)


class AuthCredentials(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=128)


class AuthSession(BaseModel):
    access_token: str
    refresh_token: str | None = None
    user: User


class DetectedObject(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    category: str | None = Field(default=None, max_length=120)
    description: str = Field(default="", max_length=2000)
    colors: list[str] = Field(default_factory=list, max_length=5)
    materials: list[str] = Field(default_factory=list, max_length=5)
    distinguishing_features: list[str] = Field(default_factory=list, max_length=10)
    possible_uses: list[str] = Field(default_factory=list, max_length=10)
    nearby_objects: list[str] = Field(default_factory=list, max_length=20)
    relative_position: str | None = Field(default=None, max_length=1000)
    bounding_box: dict[str, float] | None = None
    uncertainty: str | None = Field(default=None, max_length=200)

    @classmethod
    def validate_box(cls, box):
        if box is None: return None
        if set(box) != {"x_min", "y_min", "x_max", "y_max"} or not all(0 <= value <= 1 for value in box.values()) or box["x_min"] >= box["x_max"] or box["y_min"] >= box["y_max"]:
            raise ValueError("Bounding boxes must be normalized and ordered between 0 and 1.")
        return box

    from pydantic import field_validator
    _box_validator = field_validator("bounding_box")(validate_box)


class AnalysisResult(BaseModel):
    objects: list[DetectedObject] = Field(default_factory=list, max_length=100)
    analysis_note: str | None = Field(default=None, max_length=1000)


class ConfirmedDetection(BaseModel):
    detection: DetectedObject
    existing_object_id: UUID | None = None


class ConfirmScanRequest(BaseModel):
    detections: list[ConfirmedDetection] = Field(max_length=100)


class SearchResult(BaseModel):
    object: ObjectRecord
    score: float
    last_sighting: SightPoint | None = None
    location_path: list[str] = Field(default_factory=list)


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
    searched_semantically: bool


class Message(BaseModel):
    message: str


def new_id() -> UUID:
    return uuid4()
