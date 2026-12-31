# wildPhish

<img src="docs/favicon-512.png" alt="wildPhish logo" width="96" height="96" />

**Anatomy of a Malicious URL — Comparative Analysis of Phishing and Malware Links**

> ⚠️ **Warning — DO NOT click any links in the datasets.** They are malicious and could compromise your device. The app only ever *parses* URLs; it never visits them.

## What this project is

wildPhish studies what separates malicious URLs from benign ones. It collects
URLs from three classes — **phishing** (e.g. PhishTank), **malware-distributing**
(e.g. Abuse.ch), and **benign** (e.g. Common Crawl, used as a baseline) — and
extracts two families of features from each:

### Lexical features (from the URL string itself)

URL length · hostname length · dot count · path length · digit count in host ·
subdirectory count · average subdirectory length

### Host-based features (from DNS / WHOIS / IP metadata)

Domain age · days until expiration · IP count · NS count · DNS TTL ·
country · latitude/longitude · AS organization · registrar · registrant

The webapp runs this pipeline on demand: upload a `urls.txt` export for a
class, and it produces interactive charts comparing all three classes —
feature radars, a geographic map of resolved IPs, and top-25 breakdowns of
AS organizations and registrars.

## Stack

- **Backend**: FastAPI + pandas pipeline + SQLite (job history & lookup caches)
- **Frontend**: React + Vite + TypeScript · Chart.js · Leaflet
- **Deploy**: single Dockerfile → Render / Railway / Fly.io / any container host

## Quick start

```bash
cp .env.example .env    # set IPINFO_TOKEN etc.

./wildPhish start              # backend :8000 + frontend :5173 in background
./wildPhish start backend      # backend only → http://localhost:8000
                                #   serves the built UI from frontend/dist + API docs at /docs
./wildPhish start frontend     # UI dev server only → http://localhost:5173 (HMR, proxies /api)
./wildPhish status|stop|restart [backend|frontend|all]
./wildPhish test                 # backend pytest suite (10 tests)

# Foreground dev mode (auto-reload backend):
./scripts/dev.sh
# Or individually:
./scripts/start-backend.sh     # uvicorn --reload :8000
./scripts/start-frontend.sh    # vite :5173

# Or all-in-one
cp .env.example .env && docker compose up --build   # http://localhost:8000
```

## Data & uploading

Each class needs a `urls.txt` (one URL per line). Two sources, in priority order:

1. **Upload** — `POST /api/uploads` (multipart): `url_class` = `benign|malware|phish`,
   `file` = `.txt`. Saved to `data/uploads/<class>/urls.txt` and **overrides** the seed.
2. **Seed** — `seed/<class>/urls.txt` is committed to the repo (10 URLs per class,
   sized so a fresh clone's first pipeline run finishes in minutes). The directory
   name is the class label. Swap in larger exports any time via upload.

A background job runs the pipeline (`GET /api/jobs/{id}` for progress). One job
at a time. DNS/WHOIS/geo lookups are cached in `data/app.db`, so repeat domains
are cheap.

## Pipeline stages (per class)

`urls.txt` → extract domains/IPs → lexical features → DNS resolve + DNS
metadata → geo/ASN (ipinfo.io) → WHOIS (dates, registrar, registrant) →
final CSV. All code lives in `backend/app/pipeline/`; source-fetch stubs in
`backend/app/ingestion/sources/`.

## Secrets

`.env` is gitignored — never commit real values. See `.env.example`:
`IPINFO_TOKEN` (required for geo/ASN charts), `PHISHTANK_*`, `ABUSECH_AUTH_KEY`
(for the planned direct-source fetchers), plus tuning vars.

## API

```
POST /api/uploads                 upload urls.txt -> starts job
POST /api/runs                    run pipeline on existing source (upload or seed)
GET  /api/jobs  /api/jobs/{id}    job list / status
GET  /api/charts/lexical-radar    GET /api/charts/host-radar
GET  /api/charts/geo-map          GET /api/charts/top-organizations
GET  /api/charts/top-registrars   GET /api/summary   GET /api/health
```

Docs at `/docs` when the server is running.

## TODO

- [x] Scaffold monorepo (FastAPI backend + React/TS frontend + Docker)
- [x] Port pipeline: URL extraction → lexical → DNS/geo/WHOIS → finalize
- [x] SQLite caches for DNS/WHOIS/geo lookups + job history
- [x] Chart JSON endpoints for all 5 target charts
- [x] Upload UI with background-job progress
- [x] Source fetcher stubs (PhishTank, Abuse.ch, Common Crawl)
- [x] Dockerfile + docker-compose
- [ ] Set `IPINFO_TOKEN` in `.env` and verify geo map + AS-org chart populate
- [ ] Process the seeded 30k-URL corpus locally (first full enrichment is too heavy for free-tier hosts)
- [ ] Implement PhishTank fetcher (verified-phish CSV export)
- [ ] Implement Abuse.ch URLhaus fetcher
- [ ] Implement Common Crawl benign-URL fetcher
- [ ] Add APScheduler (or external cron → authenticated endpoint) for scheduled fetch+pipeline runs
- [ ] Add auth before any public deployment (bearer token or host-level access control)
- [ ] Optional: gitleaks pre-commit / CI secret scanning
- [ ] Deploy to free hosting (Render/Railway/Fly) once initial data is seeded
- [ ] Chart extras from old repo if wanted: per-class bar charts, pie charts, violin/box plots
