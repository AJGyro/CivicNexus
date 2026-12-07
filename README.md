# CIVICNEXUS — AI-Driven Predictive Panchayat Governance

**Subtitle:** An Intelligent Multi-Stakeholder Framework for Village Problem Resolution  
**Program Context:** AICTE Rural Internship — **PAI Theme 8: Panchayat with Good Governance**  
**Primary Target Panchayats:** Moulivakkam (LGD `224091`) & Salamangalam (LGD `224102`), Kundrathur Block (`6484`), Kancheepuram District (`528`), Tamil Nadu (`33`)

---

## 1. Project Overview

CIVICNEXUS adds an AI, GIS, and multi-stakeholder decision-support intelligence layer on top of public Panchayat governance records. Rather than replacing existing government portals such as **Meri Panchayat** or **eGramSwaraj**, CIVICNEXUS turns public baseline data and citizen-reported issues into prioritized queues, DBSCAN cluster alerts, geospatial risk hotspots, predictive 30-day risk estimates, policy-driven resolver recommendations, and evidence-assisted verification.

> *"CIVICNEXUS moves Panchayat governance from reactive complaint tracking toward data-driven, preventive and multi-stakeholder decision support."*

---

## 2. Problem Statement

Existing Panchayat systems publish works, plans, and baseline assets, while traditional grievance portals focus on reactive ticket registration and status tracking. Panchayat officials lack an integrated intelligence layer to answer:
- Which unresolved issues carry the highest community urgency right now?
- Which issues are recurring in the same street or ward?
- Which ward faces elevated seasonal risk ahead of Northeast Monsoon rainfall?
- Which stakeholder (Emergency service, Statutory Panchayat wing, or verified NGO/CSR partner) is policy-aligned to respond?

---

## 3. Objectives

1. Ingest verified official government baseline data (LGD, Census 2011, IMD 1991–2020 normals, eGramSwaraj work formats) without scraping private apps.
2. Provide multilingual (English, தமிழ், हिन्दी) citizen issue intake backed by scikit-learn TF-IDF + LogisticRegression classification.
3. Score urgency transparently using an explainable weighted priority formula.
4. Detect recurring spatial-temporal clusters via scikit-learn DBSCAN (haversine distance).
5. Visualize multi-layer village GIS boundaries, works, and hotspots on Leaflet + OpenStreetMap.
6. Support human-in-the-loop Panchayat approval across three policy tracks (`EMERGENCY`, `STATUTORY`, `SUPPORT`).
7. Maintain strict academic & data honesty across Official Data, CIVICNEXUS AI Analysis, and Synthetic Prototype Data.

---

## 4. Architecture

```text
OFFICIAL PUBLIC SOURCES (LGD, Census 2011, IMD, eGramSwaraj CSV/Schema, data.gov.in env API)
        │
        ▼
Python Data Ingestion Layer (backend/ingestion/*)
        │
        ▼
SQLAlchemy Database (PostgreSQL + PostGIS / SQLite Dev Fallback)
        │
        ▼
AI/ML & GIS Services (TF-IDF Classifier, Priority Engine, DBSCAN, IMD Risk Trend, Resolver Match, Evidence Scoring)
        │
        ▼
FastAPI REST API (/api/*) with Role-Based Access & Public Privacy Sanitization
        │
        ▼
React + Vite + Tailwind + Recharts + Leaflet Web Dashboard (English / தமிழ் / हिन्दी)
```

---

## 5. Technology Stack

- **Frontend:** React 19, Vite, Tailwind CSS v4, Recharts, Leaflet + React Leaflet, Lucide React, jsPDF
- **Backend:** Python 3.12+ / 3.15, FastAPI, Uvicorn, SQLAlchemy, Pydantic
- **AI / ML:** pandas, NumPy, scikit-learn (`TfidfVectorizer`, `LogisticRegression`, `DBSCAN`, `LinearRegression`)
- **Database:** PostgreSQL + PostGIS (`docker-compose.yml` + `schema_postgis.sql`) with zero-setup SQLite local fallback (`civicnexus.db`)
- **GIS:** Leaflet, OpenStreetMap, GeoJSON polygons, PostGIS-compatible `WKT` / `GEOGRAPHY(Point, 4326)`

---

## 6. AI Methodology

1. **Multilingual Issue Classification (`backend/ai/classifier.py`):** Hybrid rule + `TfidfVectorizer(analyzer="char_wb")` + `LogisticRegression` across 13 categories (`Water`, `Drainage`, `Roads`, `Sanitation`, `Waste`, `Street Lighting`, `Public Safety`, `Education`, `Health`, `Welfare`, `Livelihood`, `Infrastructure`, `Other`), supporting English, Tamil (`தமிழ்`), and Hindi (`हिन्दी`).
2. **Explainable Priority Engine (`backend/ai/priority.py`):**  
   `Priority Score = 100 × (0.25 Severity + 0.20 PeopleAffected + 0.15 Vulnerability + 0.15 SafetyRisk + 0.10 Recurrence + 0.10 DaysPending + 0.05 Frequency)`  
   Bands: `0–30 LOW`, `31–60 MEDIUM`, `61–80 HIGH`, `81–100 CRITICAL`.
3. **Recurring Detection (`backend/ai/recurrence.py`):** `DBSCAN(metric="haversine", eps=160m, min_samples=3)` grouped by `(panchayat_id, category)`.
4. **Predictive Risk (`backend/ai/prediction.py`):** `LinearRegression` trend combined with official IMD 1991–2020 monthly rainfall normals (e.g., Chennai Nungambakkam Oct `300.3 mm`, Nov `373.6 mm`). Always labelled as *Estimated risk*.
5. **Policy-Driven Resolver Matching (`backend/ai/resolver.py`):** Three tracks (`EMERGENCY`, `STATUTORY`, `SUPPORT`) using `0.30 CategoryFit + 0.20 GeographicCoverage + 0.20 PastSuccess + 0.15 ResponseSpeed + 0.10 Capacity + 0.05 Consent`.
6. **Evidence-Assisted Verification (`backend/ai/evidence.py`):** Checks before/after presence, SHA-256 duplicate prevention, GPS distance (`<= 250m`), and timestamp metadata. Never claims forensic proof of authenticity.

---

## 7. GIS Methodology

`backend/gis/spatial.py` generates multi-layer GIS GeoJSON payloads combining verified Panchayat centroids (`13.0215° N, 80.1443° E` for Moulivakkam; `12.88696° N, 80.00269° E` for Salamangalam), modelled 9-ward polygons, eGramSwaraj work markers, individual synthetic complaint pins, and `GREEN / YELLOW / ORANGE / RED` DBSCAN risk hotspot circles.

---

## 8. Data Sources & 9. Official vs Synthetic Data

- **OFFICIAL DATA (`data/official/`):**
  - Local Government Directory (LGD): State `33`, Kancheepuram District `528`, Kundrathur Block `6484`, Moulivakkam `224091`, Salamangalam `224102`.
  - Census of India 2011: Salamangalam Pop `2,547` (Households `633`, Literacy `82.30%`), Moulivakkam village PCA Pop `2,130` (with notes on merged OG tracts and Mangadu urban transition).
  - IMD 1991–2020 Climatological Normals (`imd_weather_normals.json`).
  - eGramSwaraj & TN Tender reference work templates + CSV importer (`egramswaraj_loader.py`).
  - `data.gov.in` API connector via `DATA_GOV_API_KEY` environment variable.
- **SYNTHETIC PROTOTYPE DATA (`data/synthetic/synthetic_issues.json`):**
  - 380 deterministic synthetic complaints (190 Moulivakkam + 190 Salamangalam), clearly tagged `data_type = "synthetic"`.
- **Meri Panchayat Policy:** No scraping, reverse-engineering, or private API access is attempted.

---

## 10. Database Schema

SQLAlchemy ORM (`backend/models/orm.py`) + PostGIS extension DDL (`backend/database/schema_postgis.sql`):
`panchayats`, `villages`, `wards`, `streets`, `government_works`, `fund_records`, `development_plans`, `issues`, `issue_evidence`, `issue_locations`, `issue_clusters`, `priority_scores`, `predictions`, `resolver_organisations`, `resolver_assignments`, `initiatives`, `funding_offers`, `verifications`, `panchayat_actions`, `data_sources`, `emergency_contacts`, `users`, `roles`, `bounties`, `workers`, `bounty_applications`, `rewards`, `reward_ledger`.

---

## 11. API Documentation

Interactive Swagger/OpenAPI docs available at `http://localhost:8000/docs`. Key endpoints:
- `GET /api/panchayats`, `POST /api/panchayats`, `GET /api/panchayats/{id}`
- `GET /api/wards`, `GET /api/works`, `GET /api/works/{id}`, `POST /api/works/import-csv`
- `GET /api/issues`, `POST /api/issues`, `GET /api/issues/{id}`
- `GET /api/priority`, `GET /api/recurring-problems`, `GET /api/hotspots`, `GET /api/predictions`
- `GET /api/resolvers`, `POST /api/resolver-match`, `POST /api/resolver-approve`
- `POST /api/evidence`, `POST /api/evidence/analyse`, `POST /api/verification`
- `GET /api/dashboard`, `GET /api/reports/village-priority`
- `GET /api/data-sources`, `GET /api/emergency-contacts`
- `GET /api/initiatives`, `POST /api/initiatives/interest`, `GET /api/bounties`, `POST /api/demo/reset`

---

## 12. Installation & 13. Local Development

### Backend (FastAPI + SQLite Fallback)
```bash
cd "c:\SIT rural internship\civicnexus"
C:\Users\johne\AppData\Local\Python\pythoncore-3.15-64\python.exe -m uvicorn backend.main:app --reload --port 8000
```

### Frontend (React + Vite)
```bash
cd "c:\SIT rural internship\civicnexus\frontend"
npm run dev
```
Open `http://localhost:5173`. Vite automatically proxies `/api/*` to `http://127.0.0.1:8000`.

---

## 14. Docker Setup (PostgreSQL + PostGIS + FastAPI + React)

```bash
cd civicnexus
docker compose up --build
```

---

## 15. Demo Instructions (16-Step Guided Story)

1. Click **LAUNCH CIVICNEXUS DEMO** in the sidebar or overview header.
2. Watch the live pipeline execute end-to-end against FastAPI:
   - Opens **Moulivakkam** official baseline (`LGD 224091`).
   - Submits `"Blocked drainage near government school causing overflow during rain"` in **Ward 3**.
   - Classifies via TF-IDF + LogisticRegression, calculates Priority Score, detects **7+ related DBSCAN reports**, updates **Ward 3 GIS Hotspot** & **30-day Predictive Risk**, approves **Panchayat Sanitation & Drainage Wing** (`STATUTORY`), scores simulated before/after evidence (`~91%`), verifies resolution, and refreshes the **Village Priority Report**.

---

## 16. Deployment

- **Frontend:** Deploy `frontend/` to **Vercel** (`VITE_API_URL=<backend_url>`).
- **Backend:** Deploy `backend/` to **Render / Railway** with `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`.
- **Database:** Managed **PostgreSQL + PostGIS** via `DATABASE_URL`.

---

## 17. Limitations & 18. Future Scope

- **Limitations:** Synthetic citizen complaint records; estimated (non-guaranteed) risk scores; eGramSwaraj live work sync requires user CSV upload where unauthenticated JSON APIs do not exist; evidence confidence does not prove authenticity.
- **Future Scope:** Live eGramSwaraj/Gram Manchitra spatial polygon integration, multilingual voice-to-text intake, mobile PWA offline caching, and multi-year Gram Panchayat longitudinal forecasting.

