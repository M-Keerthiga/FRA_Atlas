# FRA Atlas — Forest Rights Act Monitoring and Web GIS Dashboard

## Project Overview

FRA Atlas is a full-stack web-based monitoring and decision-support system designed to help officials monitor the implementation of the Forest Rights Act (FRA), 2006.

The system integrates geospatial visualization, FRA-related statistics, beneficiary information, land-use analysis, scheme eligibility, and AI-assisted insights into a centralized interactive dashboard. It aims to support data-driven monitoring, identify implementation gaps, and help officials make informed decisions.

The platform uses a 3D terrain map, location-based filtering, analytical charts, and a backend API designed to connect verified official datasets.

**Important:** The project does not use seeded or fabricated records. Statistics, map features, and insights remain empty or unavailable until the relevant verified datasets and services are connected.

## Objectives

- Develop a centralized dashboard for monitoring FRA implementation.
- Visualize geographical information using interactive 2D and 3D maps.
- Monitor Forest Rights Act claims and implementation progress.
- Present village-level statistics and beneficiary information.
- Analyze land-use distribution and elevation-related information where suitable data is available.
- Support scheme eligibility analysis using verified records and defined eligibility rules.
- Integrate AI-assisted insights to help identify trends, gaps, and potential areas requiring attention.
- Provide a scalable backend and geospatial database for future data integration.

## Key Features

### 1. Interactive Monitoring Dashboard
- Centralized dashboard for FRA monitoring.
- Navigation, account controls, language selection, and notifications.
- Village-level summary and FRA progress indicators.
- Claim-type and community distribution panels.
- Beneficiary statistics and scheme eligibility summaries.
- AI-assisted insights and recent activity panels.

### 2. Interactive 3D Web GIS
- Interactive map with 2D and 3D viewing modes.
- Terrain visualization using a compatible MapLibre map style.
- State, district, block, and village-level location filters.
- Map layers, legends, zoom, reset, and location information popups.
- Map tools for measurement, area calculation, elevation inspection, and printing, subject to implementation and data availability.
- Spatial visualization of verified geographical boundaries and FRA-related features.

### 3. FRA Statistics and Analytics
- Visualization of available FRA implementation statistics.
- Claim categories and community-level analysis.
- Beneficiary and land-related analytics.
- Charts for land-use distribution and elevation profiles when the required data is available.
- Summary panels designed to support monitoring and comparison across locations.

### 4. AI-Assisted Insights
- A dedicated dashboard section for AI-assisted analysis.
- Potential identification of implementation trends and data gaps.
- Support for prioritizing locations for further investigation.
- Insights grounded in available, verified data rather than fabricated figures.

AI-generated insights require the relevant data, analytical logic, and model integration to be implemented and validated.

### 5. Scheme Eligibility Analysis
- A dashboard section for displaying scheme eligibility information.
- Potential matching of beneficiary records against documented eligibility criteria.
- Identification of possible support opportunities based on available records.

Eligibility results depend on verified beneficiary data and the applicable scheme rules. They should not be treated as official determinations without appropriate validation.

### 6. Backend and Database
- REST API using FastAPI.
- PostgreSQL database with PostGIS for geospatial data.
- SQLAlchemy for database integration.
- API routes for locations, dashboard summaries, statistics, map features, data sources, and insights.
- A normalized database schema designed to support location information, statistics, and source provenance.

### 7. Verified Data Integration
- Designed for integration with relevant official FRA datasets.
- Source provenance and reporting-period tracking.
- Validation of location identifiers, statistics, and geographical information.
- No dummy records or invented official statistics.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, TypeScript |
| Map Visualization | MapLibre GL JS |
| 3D Terrain | MapTiler or another compatible terrain-enabled map style |
| Charts | Recharts |
| Icons | Lucide |
| Backend | Python, FastAPI |
| ORM | SQLAlchemy |
| Database | PostgreSQL |
| Geospatial Database | PostGIS |
| API Architecture | REST API |

## System Architecture

The application follows a frontend–backend–database architecture.

1. **Frontend:** Displays the dashboard, map, filters, statistics, charts, and insights.
2. **Backend:** Processes API requests and provides the application’s data-access and analytical services.
3. **Database:** Stores structured location data, validated statistics, and source information.
4. **Geospatial Service:** Provides map rendering and terrain resources through a compatible map service.
5. **Analytics and AI Layer:** Supports statistical processing and AI-assisted insights when the required data and processing components are connected.
6. **Official Data Sources:** Supply the verified records required to populate the dashboard.

## Project Structure

```text
FRA_Atlas/
├── frontend/
│   ├── src/
│   ├── package.json
│   └── .env.example
├── backend/
│   ├── app/
│   │   └── main.py
│   ├── requirements.txt
│   └── .env.example
├── database/
│   └── schema.sql
└── README.md
```

The actual directory structure may vary depending on the current implementation.

## Prerequisites

- Node.js 20 or later
- Python 3.11 or later
- PostgreSQL 15 or later
- PostGIS extension
- Git
- A compatible terrain map service configuration and API key, where required

## Installation and Execution

### 1. Clone the repository

```bash
git clone https://github.com/M-Keerthiga/FRA_Atlas
cd FRA_Atlas
```

Replace the placeholder with your actual GitHub repository URL.

### 2. Configure PostgreSQL

Create the database:

```sql
CREATE DATABASE fra_atlas;
```

Connect to the database and enable PostGIS:

```sql
CREATE EXTENSION IF NOT EXISTS postgis;
```

Execute the database schema:

```bash
psql -U postgres -d fra_atlas -f database/schema.sql
```

Configure the database connection in `backend/.env` using the provided environment template.

### 3. Start the backend

```bash
cd backend
python -m venv .venv
```

Activate the environment.

**Windows:**

```bash
.venv\Scripts\activate
```

**macOS/Linux:**

```bash
source .venv/bin/activate
```

Install dependencies and start the API:

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Backend URL: `http://127.0.0.1:8000`

API documentation: `http://127.0.0.1:8000/docs`

### 4. Start the frontend

Open another terminal:

```bash
cd frontend
npm install
```

Create the `.env` file from `.env.example` and configure the following values:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000/api
VITE_MAPTILER_KEY=your_maptiler_key
```

Start the development server:

```bash
npm run dev
```

Open the local URL provided by Vite, normally `http://localhost:5173`.

## Current Development Status

- [x] Dashboard interface and navigation (10 modules + 11-language `i18next` UI)
- [x] Location filters and search interface (`State -> District -> Block -> Village`)
- [x] Interactive MapLibre GIS workspace (`2D`/`3D` view toggle, 14 layer toggles, PostGIS geodesic measure/area/elevation tools, popups, legend)
- [x] Dashboard analytics panel layouts (`Recharts` connected to `/api/analytics/overview` & `/api/mpr/states`)
- [x] Full FastAPI modular backend (`auth`, `geography`, `claims`, `communities`, `documents`, `schemes`, `gis`, `analytics`, `ai`, `reports`, `tasks`)
- [x] PostgreSQL 18 + PostGIS 3.6 database schema & Alembic migrations (`fra_atlas`)
- [x] Verified official MoTA MPR July 2025 & Odisha Angul/Balangir Fact Sheets imported
- [x] FRA 2006 statutory rules engine, explainable prioritization, & DA-JGUA scheme convergence
- [x] Multilingual OCR pipeline (`OpenCV` + `Tesseract 124 langs` + `pdfplumber` + `Ollama` optional refinement/translation)
- [x] Downloadable official PDF, Excel (`.xlsx`), and CSV reports
- [x] Automated backend integration suite (`backend/tests/test_fra_atlas.py`) and clean frontend production build (`npm run build`)

### Quick Verification Commands

- **Backend**: `.venv-1\Scripts\python.exe -m pytest -v tests/test_fra_atlas.py` (or `.venv\Scripts\python.exe`, inside `backend/`)
- **Backend API**: `.venv-1\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000` (inside `backend/`)
- **Frontend**: `npm run dev` or `npm run build` (inside `frontend/`)

## Three-Portal Role Architecture & Real-Time Sync

The login screen (`/login`) provides three role-scoped portals backed by FastAPI RBAC and WebSocket live sync (`/api/ws/events`):

1. **Super Admin** (`/`, `/atlas`, `/admin`, etc.)
   - Country-wide monitoring (`analytics`, `MPR July 2025`, district/block breakdown, delayed claims >30 days, Block Officer audit trail).
   - User governance at `/admin`: create Block Officers, assign single or multiple blocks (`officer_block_assignments`), activate/deactivate accounts, monitor citizen submissions and grievances.
2. **Viewer / Applicant** (`/portal`)
   - Self-registration at `/login` (`POST /api/auth/register-applicant`), FRA guidelines/FAQs, IFR/CFR/CR claim submission with file uploads, private application tracking + document resubmission, grievance submission/tracking, and public FRA statistics.
   - Enforces strict privacy: applicants can only access their own claims, complaints, and uploaded files.
3. **Block Officer** (`/block-portal`, `/atlas`, `/claims`)
   - Scoped strictly to the officer's assigned block(s) with multi-block switcher when multiple blocks are assigned; cross-block API queries return HTTP `403`.
   - Includes field verification recording, document checklist verification, missing-document requests, village progress monitoring, block grievance handling, and embedded 3D block GIS map. Cannot bypass DLC final approval/rejection (`403`).

### Development Demo Accounts (Usernames Only)

Check or configure passwords securely in `backend/.env` or `backend/app/services/dataset_ingestion.py` and `backend/scripts/apply_portal_migration.py` (never commit production credentials):

- Super Admin: `admin`
- Multi-Block Officer (Araku Valley & Paderu): `officer_araku`
- Single-Block Officer (Talcher): `officer_talcher`
- Viewer / Applicant: `applicant_demo` (or register a new account via the Viewer / Applicant portal)

## 3D GIS Map & Terrain Providers

`AtlasMap.tsx` renders MapLibre GL JS with `terrain` and 3D `fill-extrusion` buildings:

- **Elevation / DEM**: Open AWS Terrain Tiles (`s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png`) by default, or MapTiler `terrain-rgb-v2` when `VITE_MAPTILER_KEY` is configured in `frontend/.env`.
- **Satellite Imagery**: Esri World Imagery (`maxzoom: 16`) with `2D`/`3D` pitch & terrain exaggeration controls (`1.0x`–`2.8x`), live cursor DEM elevation readout, and `hillshade` relief.
- **3D Buildings & Vector Overlays**: OpenFreeMap Planet vector tiles (`tiles.openfreemap.org/planet`, `maxzoom: 14`) for 3D extruded building footprints (`render_height`), waterways, transportation roads, agricultural landuse contours, and mountain/place labels — available in both Satellite+3D and Street 3D views.
- **Geographical Filtering**: `State -> District -> Block -> Village` cascades use `?fra_only=true` to display only locations with verified FRA records/boundaries in PostgreSQL/PostGIS (`EPSG:4326`).

## Data Integrity and Limitations

- Empty values indicate that data has not been connected or returned; they do not mean the actual value is zero.
- Map backgrounds and terrain services may use external map-provider resources, but FRA-specific map features must come from verified data.
- AI insights and eligibility results require implemented processing logic and appropriate validation.
- Official statistics should be traceable to their source and reporting period.
- API endpoints must be connected to actual database queries and verified datasets before they can provide populated results.

## Future Enhancements

- Automated imports and updates from authoritative data sources.
- Advanced geospatial analysis and location-level comparisons.
- Validated AI-assisted identification of implementation gaps.
- Downloadable reports and analytical summaries.
- Role-based access for officials and administrators.
- Data-quality monitoring and source-level validation.

## Project Goal

FRA Atlas aims to provide a unified geospatial monitoring and decision-support platform that helps officials understand FRA implementation, examine available evidence, and identify areas that may require further attention.

---

**FRA Atlas — Geospatial Monitoring and Data-Driven Decision Support for the Forest Rights Act, 2006.**
