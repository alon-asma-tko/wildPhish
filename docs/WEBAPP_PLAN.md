# BadLinks Webapp — Architecture & Implementation Plan

## Goal

Turn the current research repo into a maintainable webapp that:

- Accepts **per-class URL exports** (`phishing`, `malware`, `benign`) via upload
- Runs the existing Python feature-extraction pipeline automatically after upload
- Displays the five key charts as **interactive visualizations**
- Is structured so **direct source API fetchers** (PhishTank, Abuse.ch, Common Crawl) and **scheduled runs** can be added later
- Deploys to **free hosting** and keeps secrets out of git

---

## 1. Repository layout (monorepo)

```
bad-links/
├── backend/                     # FastAPI application
│   ├── app/
│   │   ├── main.py              # App factory, router registration, static file serving
│   │   ├── config.py            # pydantic-settings: env vars, paths, limits
│   │   ├── db.py                # SQLite: pipeline runs, lookup caches
│   │   ├── pipeline/            # Ported/refactored research scripts
│   │   │   ├── lexical.py       # extract_IPs_and_domains + get_top_lexical + get_more_features
│   │   │   ├── host_features.py # get_IP + get_DNS + get_GEO + whois (dates & registrar)
│   │   │   ├── combine.py       # combine_CSVs + addDates equivalents
│   │   │   ├── charts.py        # Computes chart JSON payloads (replaces matplotlib)
│   │   │   └── runner.py        # Orchestrates a full per-class run, progress reporting
│   │   ├── ingestion/
│   │   │   ├── uploads.py       # Save/validate uploaded urls.txt per class
│   │   │   └── sources/         # Future direct-API fetchers (placeholders now)
│   │   │       ├── base.py
│   │   │       ├── phishtank.py
│   │   │       ├── abusech.py
│   │   │       └── commoncrawl.py
│   │   ├── jobs.py              # Background job runner + status tracking
│   │   └── api/
│   │       ├── uploads.py       # POST /api/uploads
│   │       ├── jobs.py          # GET /api/jobs/{id}
│   │       └── charts.py        # GET /api/charts/*
│   ├── requirements.txt
│   └── tests/
├── frontend/                    # React + Vite + TypeScript
│   └── src/
│       ├── pages/Dashboard.tsx
│       ├── components/UploadForm.tsx, JobStatus.tsx
│       ├── charts/              # Chart.js (react-chartjs-2) + react-leaflet
│       └── api/client.ts
├── data/                        # Runtime data — gitignored
│   ├── uploads/{benign,malware,phish}/urls.txt
│   ├── processed/{benign,malware,phish}/   # intermediate + final CSVs
│   └── app.db                   # SQLite: run history + DNS/WHOIS/geo caches
├── datasets_work/               # Original scripts — kept for reference, untouched
├── docs/WEBAPP_PLAN.md          # This file
├── .env.example                 # Committed template of required env vars
├── .gitignore                   # Adds .env, data/, node_modules, etc.
├── Dockerfile                   # Multi-stage: build frontend, run backend
└── docker-compose.yml           # Optional local dev convenience
```

**Key decision:** the original scripts in `datasets_work/` stay untouched as reference. The pipeline code is *ported* into `backend/app/pipeline/` as importable functions — not copied verbatim where possible, so it can accept paths/parameters instead of hardcoded filenames and CWD-relative paths (the current scripts all assume a specific working directory, which breaks under a web server).

---

## 2. Tech stack

| Layer | Choice | Why |
|---|---|---|
| Backend | **FastAPI** (Python) | Reuses pandas/sklearn logic directly; async job support; auto API docs; easy Docker deploy |
| Frontend | **React + Vite + TypeScript** | Your stated preference; Chart.js for radar/bar, Leaflet for map |
| Charts | **Chart.js** (`react-chartjs-2`) + **react-leaflet** | Radar, stacked bar (log scale), and slippy map all supported; far lighter than Plotly |
| Jobs | Background thread + SQLite status (phase 1) | Simple; upgrade path to APScheduler (scheduling) / Celery or RQ (queue) documented |
| Storage | Filesystem CSVs + **SQLite** | Matches existing file-based pipeline; SQLite adds run history and — importantly — **persistent caches** |
| Config/secrets | `pydantic-settings` + `.env` | `.env` gitignored, `.env.example` committed |
| Hosting | Docker container → Render / Railway / Fly.io free tier | See §7 for caveats |

---

## 3. Pipeline port — what changes vs. the scripts

The five target charts need these stages per class:

| Stage | Source script(s) | Port notes |
|---|---|---|
| URL → IP/Domain extraction | `domain-vs_ip_hostnames/extract_IPs_and_domains.py` | Pure regex/csv — trivial port, fast |
| Lexical features | `top_lexical_features/get_top_lexical.py`, `get_more_features.py` | Pure pandas — trivial port |
| IP resolution | `host-based-features/get_IP.py` | `socket.gethostbyname`; add **SQLite cache** keyed by domain |
| DNS features | `host-based-features/get_DNS.py` | dnspython; add cache keyed by domain |
| Geo/ASN | `host-based-features/get_GEO.py` | ipinfo.io — `API_TOKEN` becomes `IPINFO_TOKEN` env var; add cache keyed by IP |
| WHOIS dates | `get_whois_DATES.py` | python-whois; add cache keyed by domain |
| WHOIS registrar/registrant | `run_whois.py` | Merge into the same WHOIS pass (currently two separate scripts hit WHOIS twice — port merges them into one lookup per domain) |
| Combine + dates | `combine_CSVs.py`, `addDates.py` | Reimplemented as a pandas merge step |
| Chart data | `visualise.py`, `hostBasedRadar.py`, `ASs/stackedBars.py`, `registrars/stackedBars.py`, `make_map1.py` | **Reimplemented as JSON payloads** — see §4 |

### Important performance note

The current scripts are *slow by design*: WHOIS lookups sleep 1s/domain and GEO sleeps 0.5s/IP. For 10k URLs/class that is many hours per run. Mitigations built into the plan:

- **Persistent lookup caches** (SQLite): DNS, WHOIS, and ipinfo results cached by domain/IP across runs — re-uploads and overlapping domains become nearly free.
- **Incremental processing**: skip rows whose domain/IP already has cached host features.
- **Background jobs with progress**: the UI shows per-stage progress; a run is never a blocking request.
- Configurable rate-limit sleeps via env vars so you can tune politeness vs. speed.
- For the initial 30k-URL corpus, the first full run should be seeded **locally** (or via a one-off script), not through the hosted UI — free-tier hosts will sleep/timeout long before it finishes.

---

## 4. Chart JSON contract (backend → frontend)

`charts.py` reproduces the exact logic of the matplotlib scripts but emits JSON:

1. **Lexical Features Radar** — mean of 7 lexical features per class → z-score normalize across classes (same `StandardScaler` semantics) → `{labels, datasets:[{label, data}]}`
2. **Host-Based Features Radar** — same, for `Domain Age (days)`, `DNS TTL`, `IP Count`, `NS Count`, `Days Until Expiration`
3. **Geo Map** — `{points: [{lat, lon, label}]}` for rows with valid coordinates; frontend uses Leaflet `circleMarker`s colored by class. ~30k points is fine with `react-leaflet` + `supercluster` plugin (will include if needed).
4. **Top 25 AS Organizations** — groupby Organization×Label counts, top 25 by total, stacked-bar payload with the same name-truncation logic; frontend renders log-scale stacked bars (Chart.js `logarithmic` axis)
5. **Top 25 Registrars** — identical, on `Registrar` (including the mojibake replacement map from `registrars/stackedBars.py`)

Endpoints:

```
POST   /api/uploads                 multipart: class (benign|malware|phish) + urls.txt file
GET    /api/jobs/{job_id}           status + per-stage progress
GET    /api/jobs                    list recent runs
GET    /api/charts/lexical-radar
GET    /api/charts/host-radar
GET    /api/charts/geo-map
GET    /api/charts/top-organizations
GET    /api/charts/top-registrars
GET    /api/summary                 row counts, last-run info, cache stats
```

Charts read the latest *completed* dataset snapshot; a new upload triggers a job and the UI polls `/api/jobs/{id}` until done, then refetches charts.

---

## 5. Upload & job flow

1. User picks class + drops `urls.txt` → `POST /api/uploads`
2. Server validates (extension, size cap ~50 MB, one-job-at-a-time lock), writes to `data/uploads/<class>/urls.txt`, records run in SQLite, returns `job_id`
3. Background runner executes stages sequentially per class, updating `jobs` row (`queued → extracting → lexical → host-features → combining → charts-ready → done/failed`) with progress counters
4. On completion, chart endpoints serve the new data automatically

Future source fetchers implement the same interface — `fetch(class) -> urls.txt` — and scheduled jobs simply call the same `runner` entrypoint (APScheduler or an external cron hitting an authenticated endpoint).

---

## 6. Secrets & security

- `.env.example` committed with placeholders: `IPINFO_TOKEN`, `PHISHTANK_USERNAME`, `PHISHTANK_PASSWORD`, `ABUSECH_AUTH_KEY`, `COMMONCRAWL_INDEX_URL`, `MAX_UPLOAD_MB`, rate-limit tunables
- `.gitignore` adds `.env`, `data/`, `frontend/node_modules`, `frontend/dist`
- The existing `get_GEO.py` hardcodes `API_TOKEN = "XXXXX"` — ported version reads env only; nothing secret is ever written to the repo or logs
- Upload hardening: class whitelist, filename sanitized to fixed `urls.txt`, path-traversal-proof joins, size limit, content sniffing (must look like text/URLs)
- No auth in phase 1; if the app is ever publicly hosted before you add auth, put it behind a simple token or the host's access controls — flagged as a follow-up

---

## 7. Free hosting reality check

| Option | Fit |
|---|---|
| **Render / Railway / Fly.io free tier** | Fine for the webapp + small uploads. Caveat: free instances **sleep** and have limited RAM/CPU — acceptable for UI + chart serving, **not** for the first 30k-URL enrichment run |
| Always-on free options (Oracle Cloud free tier, a cheap VPS) | Better fit once scheduled source-fetch jobs exist |
| Architecture hedge | All heavy state lives on the filesystem/SQLite, so the app is portable; pipeline is resumable via caches, so a killed job can restart |

Deployment artifact: single `Dockerfile` (multi-stage: Node build → Python runtime serving API + built frontend). `docker-compose.yml` for local parity.

---

## 8. Implementation phases

1. **Scaffold** — repo layout, `.env.example`, `.gitignore`, backend skeleton (health check), Vite React app skeleton
2. **Pipeline port** — `lexical.py` first (fast, no network); run against existing `urls.txt` files, verify outputs match current CSV logic
3. **Host features port** — DNS/WHOIS/GEO with caches and env-var secrets
4. **Chart JSON layer** — `charts.py`; verify numbers match the existing PNG outputs
5. **Upload + jobs** — endpoints, background runner, progress UI
6. **Frontend pages** — dashboard with 5 interactive charts + upload form + job status
7. **Source fetcher stubs + scheduler hook** — interfaces only, documented env vars
8. **Docker + deploy docs** — Dockerfile, README updates, deploy notes for Render/Railway/Fly

---

## 9. Open questions / risks

- **First full-corpus run**: needs to happen locally (or on a beefy one-off environment) — confirm you're OK seeding initial processed data locally and only using uploads for *new* exports going forward
- **WHOIS politeness**: merged single-WHOIS-pass halves lookups vs. current scripts; rate-limit env vars let you tune
- **Geo map volume**: if point count hurts Leaflet, we'll add `supercluster` or server-side grid aggregation — decided during phase 6
- **Auth**: none in v1; revisit before public exposure
