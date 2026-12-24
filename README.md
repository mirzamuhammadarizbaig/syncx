# SyncX
React + Vite frontend, FastAPI backend. Needs Python 3.11+ and Node 20.19+ (or 22.12+).

## Terminal 1: backend (PowerShell, first time)
```powershell
cd SyncX\backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
copy .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
notepad .env        # paste that value after JWT_SECRET=
alembic upgrade head
python -m scripts.import_data
python -m scripts.create_admin --institute demo-coaching --email you@example.com --name "Your Name"
uvicorn app.main:app --reload
```
If PowerShell blocks activation: `Set-ExecutionPolicy -Scope Process RemoteSigned`.
Later runs: `cd SyncX\backend`, activate, `uvicorn app.main:app --reload`.

## Terminal 2: frontend
```powershell
cd SyncX\frontend
copy .env.example .env
npm ci              # first time only
npm run dev
```

## URLs
- Website: http://localhost:5173
- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

## Tests
`pytest` inside `backend` (venv active). `npm run build` inside `frontend`.

## Deploying
- Set `VITE_API_BASE_URL=https://your-api-host/api/v1` in Netlify/Vercel, then rebuild.
- On the backend set `APP_ENV=production`, a PostgreSQL `DATABASE_URL`, and `CORS_ORIGINS` to the exact site URL.
- For `npm run preview`, add `http://localhost:4173` to `CORS_ORIGINS`.

## Not connected (no frontend screen or backend endpoint)
- Enquiry form: there is no enquiry endpoint. It still copies the details and says nothing was sent.
- Admin login and course/FAQ management: the frontend has no admin screens. Use `/docs` (log in, then Authorize).
- About and Admissions sections, hero text, footer social handles: no public endpoint, so they stay as written
  in the frontend. Admin edits will not change them.
