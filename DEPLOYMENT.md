# Deployment runbook

## Frontend on Vercel

1. Push this repository to GitHub and import it into Vercel.
2. Set the project root to `frontend`.
3. Use `npm run build` as the build command and `dist` as the output directory.
4. Add `VITE_API_URL` with the public HTTPS Render API URL.
5. Deploy again after changing an environment variable. Vite exposes only variables prefixed with `VITE_` to the browser.

## Backend on Render

Use the included `render.yaml`, or create a Python Web Service with root directory `backend`:

- Build: `pip install -r requirements.txt`
- Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health check: `/health`

Set `FRONTEND_ORIGINS` to the exact Vercel HTTPS origin. Add Supabase and Gemini secrets in Render's environment settings; never add them to Git or frontend settings. Render's public web service must bind to `0.0.0.0` and `$PORT`.

## Supabase checklist

Run migrations `001_initial_schema.sql` through `004_phase4_comparisons.sql` in order. Configure Auth redirect URLs for the Vercel origin, verify the vector extension, verify private Storage policies, and confirm the production project—not a development project—is selected. Do not reset the database.

## Current deployment status

No Vercel, Render, Supabase production, or public application URL was available to this coding session. Deployment is configured but NOT VERIFIED. After deployment, test `/health`, sign-in, upload, AI analysis, search, private image retrieval, logout, and a second account's inability to access the first account's resources.
