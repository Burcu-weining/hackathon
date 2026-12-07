# Where Did I Put It?

> A search engine for your physical world.

Phase 1 is a mobile-first React + TypeScript + Vite frontend with a clearly labelled **Demo mode**. It lets you explore the core product journey with sample memories without API credentials or a backend.

## Project structure

```text
.
├── frontend/              # React/Vite app (Phase 1)
│   ├── src/
│   │   ├── components/    # Reusable UI pieces
│   │   ├── data/          # Demo-only sample memories and spaces
│   │   ├── pages/         # Home, search, scan, spaces, profile
│   │   ├── App.tsx        # App shell and client-side view state
│   │   └── index.css      # Design system and responsive styles
│   └── package.json
└── README.md
```

## Run locally on macOS

```bash
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite, usually `http://localhost:5173`.

Other commands:

```bash
npm run build      # Type-check and create a production build
npm run test       # Run the Phase 1 unit tests once
npm run test:watch # Run tests in watch mode
```

## Phase 1 scope

- Responsive application shell with bottom navigation.
- Home, Search, Scan, My Spaces, and Profile views.
- Demo search over sample object memories.
- Demo scan flow with a simulated, explicitly labelled analysis state.
- Reusable cards, object preview, freshness badges, empty states, and toast feedback.
- PWA-ready metadata and manifest placeholder.

Phase 2 adds a FastAPI backend, a credential-free local repository for development/tests, Supabase adapters, private image validation/storage, and SQL migrations with RLS. The browser can now open the native camera/file picker and show a selected image locally. Automatic AI recognition is still not implemented.

## Phase 2 backend

The backend lives in `backend/` and is organized as API routes, Pydantic models, services, repository/storage adapters, and tests. With no Supabase credentials, it uses an in-memory repository and local private storage so the API can be tested safely. With `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`, the app selects the Supabase repository and storage adapter.

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements-dev.txt
cp .env.example .env
PYTHONPATH=. python3 -m uvicorn app.main:app --reload --port 8000
```

The health endpoint is `http://localhost:8000/health`. The OpenAPI page is `http://localhost:8000/docs`.

## Supabase setup

1. Create a free Supabase project at [supabase.com](https://supabase.com).
2. In Project Settings → API, copy the Project URL into `SUPABASE_URL` and the anon public key into `SUPABASE_ANON_KEY`.
3. Copy the service-role key into `SUPABASE_SERVICE_ROLE_KEY`. This is backend-only; never put it in `frontend/.env` or commit it.
4. In Project Settings → API/JWT, copy the JWT secret into `SUPABASE_JWT_SECRET` for backend token verification.
5. Run `backend/migrations/001_initial_schema.sql` in the Supabase SQL Editor.
6. Copy `backend/.env.example` to `backend/.env` and fill the values.

Supabase Auth handles email registration, login, session tokens, and email confirmation settings. The backend exposes `/auth/register` and `/auth/login`; the Profile screen exposes the optional real account form. A real session is required before private API requests can succeed.

For the frontend, copy `frontend/.env.example` to `frontend/.env` and set `VITE_API_URL=http://localhost:8000`. Leave the file absent or unset to keep Demo mode. The frontend never receives the service-role key.

## Phase 2 tests

```bash
cd backend
PYTHONPATH=. python3 -m pytest -q

cd ../frontend
npm run test
npm run build
```

Backend tests currently exercise the local/mock repository and image validation. They do not claim a live Supabase integration; that requires your project credentials and a separately configured integration-test environment.

## Phase 3 AI and search

Phase 3 uses the official `google-genai` Python SDK. The default vision model is configurable as `VISION_MODEL` and currently defaults to `gemini-3.8-flash`, a multimodal model. The default text embedding model is `gemini-embedding-001`, with `EMBEDDING_DIMENSIONS=3072`. The backend validates the provider’s JSON response with Pydantic before a user can confirm detections.

The AI flow is deliberately two-step: analysis returns editable suggestions, then `/api/v1/scans/{scan_id}/confirm` creates physical objects and sightings. Embedding failures mark the object as `failed` and do not discard the confirmed object; `/api/v1/objects/{object_id}/embedding` retries the job.

Search uses keyword matching plus vector similarity. Query embeddings use `RETRIEVAL_QUERY`, object documents use `RETRIEVAL_DOCUMENT`, and the default minimum similarity is `0.35`. The threshold is configurable because it should be tuned with real household examples rather than treated as a universal truth. Supabase search uses the RLS-safe `match_objects` SQL function from `backend/migrations/002_phase3_ai_search.sql`; local tests use an equivalent in-memory ranking path.

To enable genuine AI analysis:

1. Create a Gemini API key in [Google AI Studio](https://aistudio.google.com/apikey).
2. Put it only in `backend/.env` as `GEMINI_API_KEY=...`.
3. Keep the key out of frontend environment files and Git.
4. Apply both SQL migrations to Supabase, then start the backend and frontend as described above.
5. Sign in through Profile, open Scan, choose an image, review the returned detections, and confirm them.

Without `GEMINI_API_KEY`, the backend returns a clear `ai_not_configured` error and the frontend stays in Demo mode. The automated Phase 3 tests use a fake provider; no live Gemini request was made during local validation.

## Architecture direction

The frontend will eventually call a FastAPI backend. The backend will own authentication, Supabase access, image processing, AI provider calls, embeddings, and authorization. The browser will never receive provider secrets. Phase 1 keeps the demo data behind a small data module so it can later be replaced by typed API clients without rewriting the UI.

## Phase 5 release preparation

Phase 5 adds a PWA manifest, spatial-memory icons, a static-shell service worker, offline status messaging, an install prompt for supported browsers, iOS Safari Add to Home Screen guidance, a privacy information screen, CI, Render/Vercel configuration, and release documentation.

Run locally:

```bash
cd backend
PYTHONPATH=. python3 -m pytest -q

cd ../frontend
npm ci
npm run build
npm run test
```

The frontend must receive `VITE_API_URL` at build time for production. The backend must receive Supabase credentials, `GEMINI_API_KEY`, and an exact `FRONTEND_ORIGINS` value from the deployment environment. The service worker caches only the application shell; it deliberately does not cache API responses, private photographs, or authenticated data.

See [DEPLOYMENT.md](DEPLOYMENT.md), [HACKATHON.md](HACKATHON.md), and [PORTFOLIO.md](PORTFOLIO.md) for deployment steps, presentation guidance, and portfolio-safe claims.

## Phase 4 increment implemented

This increment adds private scan-image retrieval, highlighted search results with original/highlighted toggle, zoom, fullscreen, labels, and manual bounding-box correction; freshness labels and enriched chronological object details; personal object fields including aliases, owner labels, and private notes; explicit Lost Object Mode based only on recorded history; a careful smart-rescan comparison API; and browser-native voice search with explicit microphone activation, editable transcription, English/Traditional Chinese choice, cancellation, and typed fallback.

Apply migrations 001 through 004 in order. No voice recordings are stored and no paid speech service is used. The local credential-free adapter computes comparison results in memory; the additive comparison table is prepared for a persistent Supabase adapter.

Remaining Phase 4 work is deliberately not labelled complete: a full live Spaces hierarchy with scan summaries, persisted preference APIs, full history/timeline presentation in the browser, richer detection add/remove editing, and device-specific phone testing. The automated suite uses local storage and mocked AI providers, so live Supabase/Gemini and iPhone/Android behavior still require manual verification.

## Manual Phase 4 checks

With both servers running, sign in and search for a confirmed object. Open its result, toggle Original/Highlighted, zoom/fullscreen, and use Correct to save a box adjustment. Open Lost Object Mode, mark recorded locations checked, and mark the item found. Tap the microphone only after granting browser permission; edit the transcript before searching, then test both voice-language options. Test the same flow on a phone separately; it is not claimed as device-verified by the automated tests.

## AI Declaration
The coding part of the project was assisted by Chatgpt in terms of function, correctness and 
effeciency.
