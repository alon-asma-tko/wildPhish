# Project notes for agents

## README maintenance

`README.md` contains a **TODO** section at the bottom. Keep it up to date:
mark items `[x]` when completed and add new items as they arise. The README
is the project's source of truth for status — update it in the same commit
as the work it describes.

## Key commands

- Backend deps: `cd backend && pip install -r requirements.txt` (venv at `backend/.venv`)
- Run API: `cd backend && .venv/bin/uvicorn app.main:app --port 8000`
- Frontend dev: `cd frontend && npm run dev` (proxies `/api` → :8000)
- Frontend build: `cd frontend && npm run build`
- Backend tests: `./wildPhish test` (or `cd backend && .venv/bin/python -m pytest tests/ -q`) — 10 tests
- All-in-one: `cp .env.example .env && docker compose up --build`

## Conventions

- Secrets only via `.env` (gitignored); placeholders in `.env.example`
- Runtime data in `data/` (gitignored): `uploads/`, `processed/`, `app.db`
- Pipeline modules in `backend/app/pipeline/` are pure functions over
  per-class dirs; network lookups must go through the SQLite caches in
  `app/db.py` — never repeat a DNS/WHOIS/geo call that is already cached
- Chart endpoints return JSON (see `pipeline/charts.py`); the frontend
  renders with Chart.js/Leaflet — do not reintroduce matplotlib PNG output
- Keep this file updated: every significant change gets a **Decision log**
  entry (what + why) and a **Progress log** entry (what was done). README
  TODO stays in sync.

---

## Decision log

| Date | Decision | Rationale |
|---|---|---|
| 2026-12-30 | New repo `wildPhish`, old `bad-links` retired | Old repo was a mess of one-off scripts with hardcoded Windows paths and duplicated per-class copies; clean-slate rewrite chosen by user |
| 2026-12-30 | FastAPI backend + React/Vite/TS frontend | User wants a real webapp with migration ambitions; Python backend reuses pandas pipeline directly; React chosen over Jinja for longevity |
| 2026-12-30 | Interactive JS charts (Chart.js + Leaflet) instead of matplotlib PNGs | Web-native, zoomable/shareable; chart math ported to JSON so logic stays identical |
| 2026-12-30 | Charts computed server-side as JSON | Keeps z-score normalization, top-25 selection, and name-truncation logic in one tested place (`pipeline/charts.py`) |
| 2026-12-30 | SQLite for jobs + persistent lookup caches | Original scripts re-ran every DNS/WHOIS/geo call per run (hours for 10k URLs); caching makes re-uploads cheap and jobs resumable |
| 2026-12-30 | Merged WHOIS into one pass per domain | Original `get_whois_DATES.py` + `run_whois.py` queried WHOIS twice per domain; port does dates+registrar+registrant in a single lookup |
| 2026-12-30 | Single in-process job worker, one job at a time | Pipeline is network-bound and rate-limited; parallelism buys little. Upgrade path: APScheduler for schedules, Celery/RQ if multi-worker needed |
| 2026-12-30 | Secrets via `.env` + pydantic-settings only | Replaces hardcoded `API_TOKEN` in old `get_GEO.py`; `.env` gitignored, `.env.example` committed |
| 2026-12-30 | No auth in v1 | Local/personal use for now; must add bearer token or host-level auth before public deploy (README TODO) |
| 2026-12-30 | Initial 30k-URL corpus to be seeded locally | WHOIS/DNS at polite rates takes hours; free-tier hosts sleep/timeout. Webapp targets *new* exports going forward |
| 2026-12-30 | Seed datasets committed in `seed/<class>/urls.txt`; uploads override | User wants URL lists always present on fresh clones (e.g. new Windows PC). Class = directory name; `settings.source_urls_path()` prefers `data/uploads/` then falls back to `seed/` |
| 2026-12-30 | Seed files trimmed to 10 URLs/class | Full 10k corpus makes first run take hours (WHOIS ~1s/domain); 10-row seeds let any clone smoke-test the whole pipeline in minutes. Full lists remain in the retired `bad-links` repo if needed |
| 2026-12-30 | `data/processed/` CSVs committed; `uploads/`+`app.db` stay ignored | Charts render immediately on fresh clones. Trade-off: processed CSVs show as modified after every pipeline run — commit them deliberately, not accidentally |

## Progress log

- **2026-12-30** — Fixed frontend blank-screen crash: registered Chart.js `LogarithmicScale` for the stacked-bar charts; verified production build renders all panels in headless Chromium
- **2026-12-30** — Seed trimmed to 10 URLs/class; 10-URL smoke test verified end-to-end: all 3 classes processed, lexical/host-radar/registrars charts populated (geo+orgs await `IPINFO_TOKEN`)
- **2026-12-30** — "Process existing data" trigger:
  - Charts were empty on fresh clones because seed files are inputs only — nothing ran the pipeline without a file upload
  - Added `POST /api/runs {url_class}` (no file needed; uses `source_urls_path()` = upload→seed fallback) + "Process existing data" button in the UI
  - Summary API now reports `source` (upload/seed) + `url_count` per class
- **2026-12-30** — Seed data + override logic:
  - Copied 10k `urls.txt` per class from old repo into `seed/{benign,malware,phish}/`
  - `Settings.source_urls_path()`: upload wins, seed fallback; runner + `/api/summary` updated
  - Frontend summary chips show `seed data` vs `uploaded` vs `processed`
- **2026-12-30** — Repo pushed to GitHub (SSH auth as alon-asma-tko)

- **2026-12-31** — Fixed stale favicon: removed default Vite `favicon.svg` (was still linked first in `index.html`); `:8000` serves `frontend/dist`, so run `npm run build` after frontend changes for the backend-served UI to pick them up; `wildPhish start <target>` now prints only that target's URL
- **2026-12-31** — `./wildPhish` launcher: `start|stop|restart|status [backend|frontend|all]`; runs services in background (logs `data/logs/`, pids `.pids/`, both gitignored); `scripts/dev.sh` remains for foreground auto-reload dev
- **2026-12-31** — Start scripts in `scripts/`: `dev.sh` (backend+frontend), `start-backend.sh` (uvicorn --reload :8000), `start-frontend.sh` (vite :5173); auto-create venv/node_modules on first run
- **2026-12-31** — Favicon: copied `favicon_io` assets into `frontend/public/` (ico/16/32px + apple-touch-icon) and wired `<link>` tags in `index.html`; 512px PNG committed at `docs/favicon-512.png` and embedded in README header

- **2026-12-30** — Initial build complete and verified:
  - Repo scaffolded: `backend/` (FastAPI), `frontend/` (React+TS), `docs/`, Docker files
  - Pipeline ported: `urls → lexical → dns → geo → whois → combine`
  - All 5 chart endpoints return JSON; verified against sample uploads
  - Upload → background job → charts updated flow tested end-to-end (real DNS/WHOIS)
  - Frontend builds clean; `pytest` 3/3 passing
  - `IPINFO_TOKEN` not yet set → geo map & AS-org chart return empty until configured
  - Git: no commits yet (identity unset); files staged-ready but uncommitted

## Next steps

1. ~~User: set git identity, commit, push~~ — done (SSH as alon-asma-tko)
2. User: add `IPINFO_TOKEN` to `.env`; verify geo map + top-organizations chart
3. Process the seeded 30k-URL corpus locally — expect a long first run (WHOIS ~1s/domain)
4. Implement the three source fetchers (`ingestion/sources/`), then APScheduler for scheduled runs
5. Add auth, then deploy via Docker to free hosting
