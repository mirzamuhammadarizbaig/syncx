# Frontend ↔ backend
- Backend address: `VITE_API_BASE_URL` in `.env` (read only by `src/api/config.js`). Rebuild after changing it.
- `src/api/adapters.js` converts API data into the shapes the components render.
- Chat: `POST /chat` with `institute_slug`, `session_id`, `message`. The session id is kept in sessionStorage.
- Full API reference: `../backend/docs/API.md`.
- `src/data/handbook.json` now supplies only the About and Admissions text.
