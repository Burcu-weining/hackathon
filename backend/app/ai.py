import asyncio
import base64
import io
import json
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from PIL import Image

from .config import Settings
from .errors import AppError
from .models import AnalysisResult


VISION_PROMPT = """You are a careful visual inventory assistant. Inspect only what is clearly visible in this image.
Return a JSON object matching the provided schema. Identify useful household belongings, not every texture or part.
Never invent an object, brand, material, owner, relationship, or confidence number. Use null for an uncertain position.
For bounding_box, use normalized x_min, y_min, x_max, y_max values from 0 to 1 only when the object's extent is reliable.
Use qualitative uncertainty such as 'low', 'medium', or 'high' instead of numerical confidence.
Describe relative position only when it is visibly supported by the image. Do not infer hidden contents.
"""


class VisionProvider(Protocol):
    async def analyze(self, image: bytes, mime_type: str) -> AnalysisResult: ...


class EmbeddingProvider(Protocol):
    async def embed_document(self, text: str) -> list[float]: ...
    async def embed_query(self, text: str) -> list[float]: ...


@dataclass
class GeminiProvider:
    settings: Settings

    def __post_init__(self):
        if not self.settings.gemini_api_key:
            raise AppError(503, "Gemini is not configured. Add GEMINI_API_KEY to the backend environment.", "ai_not_configured")
        try:
            from google import genai
            self.client = genai.Client(api_key=self.settings.gemini_api_key, http_options={"timeout": int(self.settings.ai_timeout_seconds * 1000)})
        except ImportError as exc:
            raise AppError(503, "The google-genai package is not installed.", "ai_dependency_missing") from exc

    async def analyze(self, image: bytes, mime_type: str) -> AnalysisResult:
        if len(image) > self.settings.ai_max_image_bytes:
            raise AppError(413, "The image exceeds the configured AI size limit.", "ai_image_too_large")
        contents = [VISION_PROMPT, {"mime_type": mime_type, "data": image}]
        for attempt in range(self.settings.ai_retry_limit + 1):
            try:
                from google.genai import types
                response = await asyncio.to_thread(self.client.models.generate_content, model=self.settings.vision_model, contents=contents, config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=AnalysisResult))
                text = getattr(response, "text", None)
                if not text:
                    raise ValueError("Gemini returned an empty response.")
                return AnalysisResult.model_validate_json(text)
            except AppError:
                raise
            except Exception as exc:
                if attempt >= self.settings.ai_retry_limit:
                    raise AppError(502, "The vision provider could not analyse this image. Try again later.", "ai_provider_error") from exc
                await asyncio.sleep(0.5 * (2**attempt))
        raise AppError(502, "The vision provider could not analyse this image.", "ai_provider_error")

    async def _embed(self, text: str, task_type: str) -> list[float]:
        for attempt in range(self.settings.ai_retry_limit + 1):
            try:
                from google.genai import types
                result = await asyncio.to_thread(self.client.models.embed_content, model=self.settings.embedding_model, contents=text, config=types.EmbedContentConfig(task_type=task_type, output_dimensionality=self.settings.embedding_dimensions))
                values = list(result.embeddings[0].values)
                if len(values) != self.settings.embedding_dimensions:
                    raise ValueError("Embedding dimension did not match configuration.")
                return values
            except Exception as exc:
                if attempt >= self.settings.ai_retry_limit:
                    raise AppError(502, "The embedding provider failed. The object was saved and can be retried.", "embedding_failed") from exc
                await asyncio.sleep(0.5 * (2**attempt))
        raise AppError(502, "Embedding failed.", "embedding_failed")

    async def embed_document(self, text: str) -> list[float]: return await self._embed(text, "RETRIEVAL_DOCUMENT")
    async def embed_query(self, text: str) -> list[float]: return await self._embed(text, "RETRIEVAL_QUERY")


class RateLimiter:
    def __init__(self, limit: int):
        self.limit = limit
        self.events: dict[UUID, deque[float]] = defaultdict(deque)

    def check(self, user_id: UUID):
        now = time.monotonic()
        events = self.events[user_id]
        while events and now - events[0] > 60: events.popleft()
        if len(events) >= self.limit:
            raise AppError(429, "AI analysis rate limit reached. Please wait a minute.", "ai_rate_limited")
        events.append(now)


def searchable_text(name: str, category: str | None, description: str | None, color: str | None, materials: list[str], possible_uses: list[str], aliases: list[str], features: str | None = None) -> str:
    pieces = [name, category or "", color or "", description or "", " ".join(materials), " ".join(possible_uses), " ".join(aliases), features or ""]
    return ", ".join(piece.strip() for piece in pieces if piece and piece.strip())


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right) or not left or not right: return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = sum(a * a for a in left) ** 0.5
    right_norm = sum(b * b for b in right) ** 0.5
    return dot / (left_norm * right_norm) if left_norm and right_norm else 0.0

