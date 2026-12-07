# Phase 5 release report

Date: December 7, 2026

## Evidence-based acceptance checklist

| Criterion | Status | Evidence or reason |
|---|---|---|
| Frontend production build | PASS | `npm run build` succeeds locally. |
| Backend starts/imports | PASS | FastAPI app imports and backend tests start it through TestClient. |
| Automated tests | PASS | 9 backend tests and 3 frontend tests pass. |
| Real Gemini recognition | NOT VERIFIED | No live provider request was made in this session. |
| Semantic search | PASS (mock/local), NOT VERIFIED (live) | Fake-provider and local ranking tests pass; live Supabase RPC still needs deployment verification. |
| Authentication | PASS (local contract), NOT VERIFIED (live) | Protected-route tests pass; Supabase Auth needs account testing. |
| Database persistence | NOT VERIFIED | SQL is additive and reviewed, but no production Supabase project was connected. |
| Private image storage | PASS (local), NOT VERIFIED (live) | Local ownership path is tested; Supabase Storage policies need live verification. |
| Object highlighting/correction | PASS (implemented) | Responsive normalized boxes, correction API, and frontend component are present; browser/device inspection remains manual. |
| Object history/freshness | PASS (backend) | Enriched history and stale-memory tests pass. |
| Lost Object Mode | PASS (local backend flow) | Recorded suggestions, checked locations, and found status are tested. |
| Smart rescan comparison | PASS (local backend flow) | Comparison test confirms “not detected” wording; persistent comparison storage is prepared but not wired in the local adapter. |
| Mobile layouts | NOT VERIFIED | Responsive CSS exists; no real phone was available for this session. |
| PWA installation | PASS (configured), NOT VERIFIED (browser install) | Manifest, icons, service worker, offline indicator, and install instructions are present. |
| Production deployment | NOT VERIFIED | No Vercel/Render account, URLs, or deployment permission was available. |
| Production environment variables | NOT VERIFIED | Must be entered in Vercel/Render/Supabase manually. |
| Credential exposure | PASS for current working tree | `.env` files are ignored and values were not printed; there is no commit history to audit. Rotate any key if it was ever committed elsewhere. |
| Cross-user isolation | PASS (local ownership tests), NOT VERIFIED (live) | Local resource ownership checks pass; live RLS and storage policy tests remain. |
| Documentation and demo flow | PASS | README, deployment runbook, hackathon script, and portfolio case study added. |

## Actual checks run

```text
backend:  PYTHONPATH=. python3 -m pytest -q  -> 9 passed, 2 warnings
frontend: npm run build                     -> passed
frontend: npm run test                      -> 3 passed
```

Warnings are existing dependency deprecations from pytest-asyncio/AnyIO/Supabase auth packages; they did not fail the suite.

## Security review summary

- Protected API routes require a bearer token and owner-scoped repository access.
- Supabase migrations enable RLS for application tables and private Storage policies.
- Upload size/type/content checks remain enabled and EXIF is stripped on local normalization.
- Gemini and Supabase service-role credentials remain backend-only.
- The service worker does not cache API responses or private photographs.
- The Supabase adapter now includes Phase 4 sighting fields and repository operations used by history, correction, location hierarchy, and hybrid search.
- Live JWT, RLS, Storage, dependency vulnerability, and cross-account tests are still required before public release.

## Release decision

Not ready to claim as publicly deployed. The codebase is locally buildable, tested, PWA-configured, and deployment-prepared, but real AI, Supabase persistence, browser installation, real-device compatibility, and production URLs are not verified.
