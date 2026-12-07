from contextlib import asynccontextmanager
from pathlib import Path
from uuid import UUID

import httpx
from fastapi import Depends, FastAPI, File, Form, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

from .ai import GeminiProvider, RateLimiter
from .auth import get_current_user
from .config import Settings, get_settings
from .errors import AppError
from .models import AnalysisResult, AuthCredentials, AuthSession, CompareScanRequest, ConfirmScanRequest, Location, LocationCreate, LocationUpdate, LostSearchSession, Message, ObjectCreate, ObjectDetails, ObjectRecord, ObjectUpdate, ScanCreate, ScanRecord, ScanWithObjects, ScanComparison, SearchResponse, SightPoint, SightPointCreate, SightingCorrection, User
from .repository import MemoryRepository
from .supabase_adapter import SupabaseRepository, make_client
from .supabase_storage import SupabaseImageStorage
from .services import AppServices
from .storage import ImageStorage


@asynccontextmanager
async def lifespan(app: FastAPI):
    Path(app.state.settings.local_storage_dir).mkdir(parents=True, exist_ok=True)
    yield


def create_app(repository: MemoryRepository | None = None, settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    if repository:
        repo = repository
        storage = ImageStorage(settings)
    elif settings.supabase_url and settings.supabase_service_role_key:
        repo = SupabaseRepository(make_client(settings))
        storage = SupabaseImageStorage(settings)
    else:
        repo = MemoryRepository()
        storage = ImageStorage(settings)
    ai_provider = GeminiProvider(settings) if settings.gemini_api_key else None
    services = AppServices(repo, storage, vision=ai_provider, embeddings=ai_provider, limiter=RateLimiter(settings.ai_rate_limit_per_minute), similarity_threshold=settings.semantic_similarity_threshold)
    app = FastAPI(title="Where Did I Put It? API", version="0.2.0", lifespan=lifespan)
    app.state.services = services
    app.state.settings = settings
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError):
        return JSONResponse(status_code=exc.status_code, content={"error": {"code": exc.code, "message": exc.message}})

    @app.get("/health")
    async def health():
        return {"status": "ok", "service": "where-did-i-put-it-api", "mode": settings.app_env}

    @app.post("/auth/register", response_model=AuthSession)
    async def register(credentials: AuthCredentials):
        if not settings.supabase_url or not settings.supabase_anon_key:
            raise AppError(503, "Supabase authentication is not configured.", "auth_not_configured")
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(f"{settings.supabase_url}/auth/v1/signup", headers={"apikey": settings.supabase_anon_key}, json=credentials.model_dump())
        if response.status_code >= 400:
            raise AppError(400, response.json().get("msg", "Unable to register."), "registration_failed")
        payload = response.json()
        return AuthSession(access_token=payload.get("access_token", ""), refresh_token=payload.get("refresh_token"), user=User(id=payload["user"]["id"], email=payload["user"].get("email")))

    @app.post("/auth/login", response_model=AuthSession)
    async def login(credentials: AuthCredentials):
        if not settings.supabase_url or not settings.supabase_anon_key:
            raise AppError(503, "Supabase authentication is not configured.", "auth_not_configured")
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(f"{settings.supabase_url}/auth/v1/token?grant_type=password", headers={"apikey": settings.supabase_anon_key}, json=credentials.model_dump())
        if response.status_code >= 400:
            raise AppError(401, response.json().get("msg", "Unable to log in."), "login_failed")
        payload = response.json()
        return AuthSession(access_token=payload["access_token"], refresh_token=payload.get("refresh_token"), user=User(id=payload["user"]["id"], email=payload["user"].get("email")))

    @app.delete("/auth/account", response_model=Message)
    async def delete_account(current: User = Depends(get_current_user)):
        client = getattr(services.repository, "client", None)
        if not client:
            raise AppError(501, "Account deletion requires the Supabase production adapter.", "account_deletion_unavailable")
        try:
            client.auth.admin.delete_user(str(current.id))
        except Exception as exc:
            raise AppError(502, "The account could not be deleted. No local deletion was attempted.", "account_deletion_failed") from exc
        return Message(message="Account and its owned records were scheduled for deletion.")

    prefix = settings.api_prefix

    @app.post(f"{prefix}/locations", response_model=Location, status_code=201)
    async def create_location(data: LocationCreate, current: User = Depends(get_current_user)):
        return services.create_location(current, data)

    @app.get(f"{prefix}/locations", response_model=list[Location])
    async def list_locations(current: User = Depends(get_current_user)):
        return services.list_locations(current)

    @app.patch(f"{prefix}/locations/{{location_id}}", response_model=Location)
    async def update_location(location_id: UUID, data: LocationUpdate, current: User = Depends(get_current_user)):
        return services.update_location(current, location_id, data)

    @app.delete(f"{prefix}/locations/{{location_id}}", response_model=Message)
    async def delete_location(location_id: UUID, current: User = Depends(get_current_user)):
        services.delete_location(current, location_id)
        return Message(message="Location deleted.")

    @app.post(f"{prefix}/objects", response_model=ObjectRecord, status_code=201)
    async def create_object(data: ObjectCreate, current: User = Depends(get_current_user)):
        return services.create_object(current, data)

    @app.get(f"{prefix}/objects", response_model=list[ObjectRecord])
    async def list_objects(current: User = Depends(get_current_user)):
        return services.list_objects(current)

    @app.patch(f"{prefix}/objects/{{object_id}}", response_model=ObjectRecord)
    async def update_object(object_id: UUID, data: ObjectUpdate, current: User = Depends(get_current_user)):
        updated = services.update_object(current, object_id, data)
        if services.embeddings and any(value is not None for value in (data.name, data.category, data.description, data.color, data.visual_characteristics, data.aliases, data.owner_label, data.personal_notes)):
            try:
                updated = await services.regenerate_embedding(current, object_id)
            except AppError:
                pass
        return updated

    @app.delete(f"{prefix}/objects/{{object_id}}", response_model=Message)
    async def delete_object(object_id: UUID, current: User = Depends(get_current_user)):
        services.delete_object(current, object_id)
        return Message(message="Object deleted.")

    @app.post(f"{prefix}/scans", response_model=ScanRecord, status_code=201)
    async def create_scan(location_id: UUID = Form(...), captured_at: str | None = Form(None), image: UploadFile = File(...), current: User = Depends(get_current_user)):
        return await services.create_scan(current, ScanCreate(location_id=location_id, captured_at=captured_at), image)

    @app.get(f"{prefix}/scans", response_model=list[ScanRecord])
    async def list_scans(current: User = Depends(get_current_user)):
        return services.list_scans(current)

    @app.get(f"{prefix}/scans/{{scan_id}}", response_model=ScanWithObjects)
    async def get_scan(scan_id: UUID, current: User = Depends(get_current_user)):
        scan = services.get_scan(current, scan_id)
        return ScanWithObjects(**scan.model_dump(), sightings=services.sightings(current, scan_id))

    @app.delete(f"{prefix}/scans/{{scan_id}}", response_model=Message)
    async def delete_scan(scan_id: UUID, current: User = Depends(get_current_user)):
        services.delete_scan(current, scan_id)
        return Message(message="Scan deleted.")

    @app.get(f"{prefix}/scans/{{scan_id}}/image")
    async def scan_image(scan_id: UUID, current: User = Depends(get_current_user)):
        scan = services.get_scan(current, scan_id)
        suffix = scan.image_path.rsplit(".", 1)[-1].lower()
        media_type = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}.get(suffix, "application/octet-stream")
        return Response(content=services.storage.read(scan.image_path), media_type=media_type, headers={"Cache-Control": "private, max-age=300"})

    @app.post(f"{prefix}/scans/{{scan_id}}/analyze", response_model=AnalysisResult)
    async def analyze_scan(scan_id: UUID, current: User = Depends(get_current_user)):
        return await services.analyze_scan(current, scan_id)

    @app.post(f"{prefix}/scans/{{scan_id}}/confirm", response_model=list[ObjectRecord], status_code=201)
    async def confirm_scan(scan_id: UUID, data: ConfirmScanRequest, current: User = Depends(get_current_user)):
        return await services.confirm_scan(current, scan_id, data)

    @app.post(f"{prefix}/scans/{{scan_id}}/compare", response_model=ScanComparison)
    async def compare_scan(scan_id: UUID, data: CompareScanRequest, current: User = Depends(get_current_user)):
        return services.compare_scan(current, scan_id, data)

    @app.post(f"{prefix}/scans/{{scan_id}}/sightings", response_model=SightPoint, status_code=201)
    async def create_sighting(scan_id: UUID, data: SightPointCreate, current: User = Depends(get_current_user)):
        return services.create_sighting(current, scan_id, data)

    @app.get(f"{prefix}/scans/{{scan_id}}/sightings", response_model=list[SightPoint])
    async def list_sightings(scan_id: UUID, current: User = Depends(get_current_user)):
        return services.sightings(current, scan_id)

    @app.get(f"{prefix}/objects/{{object_id}}/history", response_model=list[SightPoint])
    async def object_history(object_id: UUID, current: User = Depends(get_current_user)):
        return services.history(current, object_id)

    @app.get(f"{prefix}/objects/{{object_id}}/details", response_model=ObjectDetails)
    async def object_details(object_id: UUID, current: User = Depends(get_current_user)):
        return services.object_details(current, object_id)

    @app.patch(f"{prefix}/sightings/{{sighting_id}}", response_model=SightPoint)
    async def correct_sighting(sighting_id: UUID, data: SightingCorrection, current: User = Depends(get_current_user)):
        return services.correct_sighting(current, sighting_id, data.bounding_box, data.confirmed_by_user)

    @app.post(f"{prefix}/objects/{{object_id}}/lost-search", response_model=LostSearchSession)
    async def start_lost_search(object_id: UUID, current: User = Depends(get_current_user)):
        return services.lost_search(current, object_id)

    @app.post(f"{prefix}/lost-search/{{session_id}}/check/{{location_id}}", response_model=LostSearchSession)
    async def check_lost_location(session_id: UUID, location_id: UUID, current: User = Depends(get_current_user)):
        return services.check_lost_location(current, session_id, location_id)

    @app.post(f"{prefix}/lost-search/{{session_id}}/found", response_model=LostSearchSession)
    async def mark_found(session_id: UUID, current: User = Depends(get_current_user)):
        return services.mark_found(current, session_id)

    @app.get(f"{prefix}/objects/{{object_id}}/potential-matches", response_model=list[ObjectRecord])
    async def potential_matches(object_id: UUID, current: User = Depends(get_current_user)):
        current_object = services.repository.get_object(current, object_id)
        if not current_object: from .errors import AppError; raise AppError(404, "Object not found.", "object_not_found")
        return services.potential_matches(current, current_object.name, current_object.description)

    @app.post(f"{prefix}/objects/{{object_id}}/embedding", response_model=ObjectRecord)
    async def regenerate_embedding(object_id: UUID, current: User = Depends(get_current_user)):
        return await services.regenerate_embedding(current, object_id)

    @app.get(f"{prefix}/search", response_model=SearchResponse)
    async def search_objects(q: str, current: User = Depends(get_current_user)):
        if not q.strip(): raise AppError(422, "Search query cannot be empty.", "empty_query")
        return await services.search(current, q.strip())

    return app


app = create_app()
