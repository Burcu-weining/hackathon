# Portfolio case study: Where Did I Put It?

## Short description

Where Did I Put It? is a mobile-first personal memory assistant that turns photographs of real spaces into searchable, private object memories.

## Case study

The project explores a common failure of traditional inventory tools: they require users to predict the metadata they will need later. This application starts with a photograph and lets users search by name, appearance, purpose, or a personal nickname. A two-step workflow keeps AI suggestions reviewable before objects become part of the user's memory.

The system combines a React/TypeScript/Vite frontend, a FastAPI service layer, Supabase Auth/PostgreSQL/Storage, pgvector, and the official Google GenAI Python SDK. Bounding boxes are normalized to the image, so the same coordinates can be rendered across responsive layouts. The backend treats object locations as sightings rather than guaranteed current positions.

## Engineering challenges and solutions

- Private images: authenticated scan-image retrieval and owner checks keep storage access behind the API.
- Uncertain AI output: structured Pydantic validation, editable detections, explicit uncertainty, and confirmation before persistence.
- Search quality: keyword matching handles exact terms while embeddings support vague descriptions and intended use.
- Human correction: normalized bounding boxes can be corrected and saved against the relevant sighting.
- Responsible “lost” behavior: Lost Object Mode ranks recorded history without inventing locations or probabilities.
- Deployment safety: secrets are environment variables, demo data is clearly separate, and CI runs mocked-provider tests.

## Technologies and demonstrated skills

React, TypeScript, Vite, responsive CSS, PWA APIs, FastAPI, Pydantic, JWT validation, Supabase Auth, PostgreSQL/RLS, Supabase Storage, pgvector, Gemini multimodal analysis, embeddings, automated testing, CI configuration, security review, and technical documentation.

## CV bullets

- Built a mobile-first React and FastAPI application that turns private space photographs into reviewable, searchable object memories.
- Integrated structured multimodal vision analysis and embedding-based hybrid search while keeping provider credentials server-side.
- Designed owner-scoped storage, JWT authentication, PostgreSQL RLS migrations, freshness-aware sightings, and corrective bounding-box workflows.
- Added PWA installation/offline-shell support, browser voice search, Lost Object Mode, CI checks, and automated backend/frontend tests.

## LinkedIn description

Built “Where Did I Put It?”, a privacy-conscious visual memory assistant for finding physical belongings. The project combines React, FastAPI, Supabase, pgvector, and Gemini structured vision/embeddings, with human review, visual evidence, freshness limits, voice search, and a PWA-ready mobile experience.

All statements above describe implemented code or explicitly documented configuration. No user counts, accuracy claims, awards, or production performance claims are implied.
