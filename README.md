# CampusWay — Multi-Institution Campus Navigation Platform

CampusWay is a map-first, multi-institution campus guide and walking-navigation web application. Any college or university (including IITs, multi-campus universities, and independent institutions) can onboard its own campuses, locations, map overlays, and walkable route networks through the Admin interface without modifying source code.

CampusWay is an independent platform and is not affiliated with any institution unless operated and configured by that institution.

## Project Information

- **Project title:** CampusWay — Multi-Institution Campus Navigation Platform
- **Institution:** DIT University
- **Programme/Course:** B.Tech — Computer Science and Engineering (CSE)

### Project Objective

The objective of CampusWay is to provide a centralized, map-based platform that helps students, visitors, faculty, and other campus users discover important places within a college or university and obtain practical walking directions between locations. The platform is designed to support multiple institutions and campuses, searchable campus information, accessible-route preferences, and administrator-managed campus map data.

### Course Objective / Learning Alignment

As a B.Tech CSE project, CampusWay applies core computer-science and software-development concepts in a practical application. Its learning objectives are to: 

1. Apply programming and software-engineering practices to design and build a full-stack web application.
2. Understand client-server architecture and communication between a React frontend and REST API.
3. Apply database concepts and ORM-based data modelling to manage institutions, campuses, locations, and route networks.
4. Use data structures and graph algorithms, particularly Dijkstra's shortest-path algorithm, to calculate walking routes.
5. Practice API design, input validation, authentication, and role-based administrative operations.
6. Understand testing, deployment configuration, documentation, and maintenance of a software project.

*Note: These are project learning objectives aligned with the B.Tech CSE programme, not a quotation from an official DIT University course syllabus.*

### Project Team

| S. No. | Team Member |
|---:|---|
| 1 | Samaira Shukla |
| 2 | Avni |
| 3 | Shikha Chauhan |
| 4 | Mantisha Fatima |
| 5 | Archie |

---

## Demo Data Notice

The backend seeds clearly labeled sample institutions and campuses when the database is empty and `SEED_DEMO_DATA=true`. The bundled sample campus names and coordinates are simulated demonstration data, not a verified map of DIT University. Before presenting the deployed site as live DIT campus navigation, import verified DIT locations and a verified walkable route network through the Admin interface, and identify the data source and licence.

## Architecture Overview

- **Frontend (`frontend/`)**: React 18, TypeScript, Vite, React Router, and Leaflet with OpenStreetMap-compatible tile layers.
  - Responsive layout with institution-specific CSS theming (`primary_color`, `accent_color`, short name), accessible keyboard navigation, skip links, focus rings, and mobile map/list toggling.
  - Pages: Institution/Campus Selector (`/`), Campus Home (`/campus/:campusId`), Explore & Search (`/campus/:campusId/explore`), Place Details (`/campus/:campusId/places/:locationId`), Walking Directions (`/campus/:campusId/directions`), About & Data Formats (`/about`), Admin Dashboard (`/admin`), and 404.
- **Backend (`backend/`)**: Python FastAPI with typed Pydantic v2 request/response schemas and SQLAlchemy 2.x ORM.
  - Campus-scoped public read/search/route endpoints and authenticated admin CRUD + two-step `preview` → `publish` import pipeline.
  - Dijkstra shortest-path routing (`backend/app/services/routing.py`) supporting accessibility filtering, documented walking-speed estimation, GPS snapping within a bounded radius, and honest missing/unreachable responses.
- **Database**: SQLite by default for local development (`DATABASE_URL=sqlite:///./campusway.db`), configurable via `DATABASE_URL` to PostgreSQL/PostGIS in production.

---

## Prerequisites

- **Python** 3.11+ (tested on Python 3.12)
- **Node.js** 20+ and **npm** (tested on Node 24 / npm 11)

---

## Local Setup & Running

### 1. Backend (FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend/.env` before running in shared or production environments:
- `SECRET_KEY`: Random string >= 32 characters (required when `ENVIRONMENT=production`).
- `ADMIN_BOOTSTRAP_USERNAME`: Initial local admin username (default `admin`).
- `ADMIN_BOOTSTRAP_PASSWORD`: Initial local admin password (must be changed in production).
- `DATABASE_URL`: Defaults to `sqlite:///./campusway.db`. For PostgreSQL, set `postgresql+psycopg://user:password@host:5432/campusway`.
- `CORS_ORIGINS`: Comma-separated frontend origins (default `http://localhost:5173,http://127.0.0.1:5173`).
- `WALKING_SPEED_MPS`: Walking speed assumption for time estimates (default `1.25` m/s = 4.5 km/h).
- `GPS_SNAP_MAX_METERS`: Max snap distance from GPS/location to nearest route node (default `200.0` m).
- `SEED_DEMO_DATA`: `true` to seed clearly labeled demo campuses if the database is empty.

Start the backend API:

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Interactive OpenAPI documentation is available at `http://127.0.0.1:8000/docs`.

### 2. Frontend (React + Vite)

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. Vite proxies `/api/*` requests to `http://127.0.0.1:8000`.

---

## Running Tests & Production Build

### Backend tests (pytest)

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

### Frontend build & tests (Vitest + TypeScript + Vite)

```powershell
cd frontend
npm run build
npm test
```

---

## Deployment (Render)

A Render Blueprint is included at the repository root in `render.yaml`. It defines a FastAPI web service, a static Vite frontend, and a PostgreSQL database.

1. Push this repository to GitHub.
2. Sign in to [Render](https://render.com/) and choose **New → Blueprint**.
3. Connect the GitHub repository containing `render.yaml`.
4. During setup, provide a strong, unique value for `ADMIN_BOOTSTRAP_PASSWORD` when prompted. Do not commit this password or any secret to GitHub.
5. Review the services and database, then apply the Blueprint. The first deployment may take several minutes.
6. Open the frontend service URL. Test institution/campus selection, search, place details, directions, and the admin login. Check the backend at `/api/health` and its API documentation at `/docs`.

The Blueprint uses the service names `campusway-api` and `campusway-web`; their expected public URLs are `https://campusway-api.onrender.com` and `https://campusway-web.onrender.com`. If Render assigns different URLs, update `VITE_API_BASE_URL` on the static site and `CORS_ORIGINS` on the API service to match the actual URLs, then redeploy both services. The frontend and API are hosted on Render subdomains so credentialed admin requests remain same-site.

**Free-tier note:** Render free web services can spin down after inactivity. The free Render PostgreSQL database currently expires after 30 days. This setup is suitable for a student demonstration, not long-term production data. Review Render's current limits and pricing before relying on it.

### Production Environment Variables

The API service needs these environment variables (the Blueprint configures them):

- `ENVIRONMENT=production`
- `SECRET_KEY` — generated by Render
- `ADMIN_BOOTSTRAP_USERNAME=admin`
- `ADMIN_BOOTSTRAP_PASSWORD` — set privately in Render; use a strong unique password
- `DATABASE_URL` — supplied by the Render PostgreSQL database
- `CORS_ORIGINS=https://campusway-web.onrender.com`
- `SEED_DEMO_DATA=true`

The frontend needs `VITE_API_BASE_URL=https://campusway-api.onrender.com`. Vite embeds this value during the build, so redeploy the static site after changing it.

## Onboarding a Campus Through the UI

1. Navigate to `/admin` and sign in with your configured administrator credentials (`ADMIN_BOOTSTRAP_USERNAME` / `ADMIN_BOOTSTRAP_PASSWORD`).
2. Open the **Institutions & Campuses** tab:
   - Create an institution (name, URL-safe slug, short name, branding colors, demo flag).
   - Add one or more campuses to that institution (city, state, data status, source, license).
3. Switch the **Active campus workspace** dropdown at the top of the Admin page to your new campus.
4. Open **Import Map & Data**:
   - Choose a format (`csv`, `geojson`, `route_network`, or `kml`), select your file, enter data source, license, and initial verification status (`verified`, `approximate`, `unverified`, or `mock`).
   - Click **Preview & Validate** to inspect detected counts, categories, coordinate system, duplicate IDs, and per-row/feature validation errors.
   - Click **Confirm & Publish to Campus** once reviewed (if there are partial errors, you must explicitly opt in to publish valid records only).
5. You can also add or remove individual locations under the **Locations** tab and review changes in the **Audit Log** tab.

Sample datasets are provided in `docs/samples/sample-locations.csv` and `docs/samples/sample-route-network.json`.

---

## Supported Import Formats

1. **CSV Locations (`csv`)**
   - Required columns (or mapped via optional column mapping): `id`, `name`, `latitude`, `longitude`.
   - Optional columns: `category`, `description`, `aliases` (`;` or `|` separated), `building`, `floor`, `room`, `opening_hours`, `wheelchair_accessible` (`true`/`false`), `accessibility_notes`, `status` (`active`, `temporarily_closed`, `permanently_closed`), `source`, `license`, `data_status`, `is_popular`.
   - Validates WGS 84 coordinate ranges (`-90..90`, `-180..180`), duplicate IDs, and required values.

2. **GeoJSON (`geojson`)**
   - Standard RFC 7946 `[longitude, latitude]` coordinate order (`FeatureCollection` or `Feature`).
   - `Point` features import as searchable locations.
   - `LineString` / `MultiLineString` features are stored as map overlay layers, and features with path metadata (`feature_kind: "path"`, `highway`, `surface`, `surface_type`, or `wheelchair_accessible`) are converted into routable graph nodes and edges.
   - `Polygon` / `MultiPolygon` features are rendered as campus overlay layers.

3. **Route Network JSON (`route_network`)**
   - Explicit graph object with `nodes[]` (`id`, `latitude`, `longitude`, optional `label`, `floor`, `building`, `wheelchair_accessible`) and `edges[]` (`id`, `from_node`, `to_node`, optional `distance_meters`, `bidirectional`, `wheelchair_accessible`, `surface_type`, `instruction_hint`).
   - If `distance_meters` is omitted, Haversine distance is computed from node coordinates.

4. **KML (`kml`)**
   - Supports standard `<Placemark>` elements with `<Point>` (imported as locations, including `<ExtendedData>`) and `<LineString>` (imported as overlay layers).
   - Rejects `<!DOCTYPE` and `<!ENTITY` declarations to prevent XML entity expansion.

5. **PDF, SVG, and Raster Image Maps**
   - **Not directly routable**: CampusWay rejects `.pdf`, `.svg`, `.png`, `.jpg`, `.jpeg`, `.webp`, and `.gif` files from automatic map import and instructs administrators to georeference and digitize them into GeoJSON, CSV, KML, or Route Network JSON first.

---

## Map Attribution, Privacy & Routing Behavior

- **Map Attribution**: Default base tiles use OpenStreetMap (`https://tile.openstreetmap.org/{z}/{x}/{y}.png`) with visible `© OpenStreetMap contributors` attribution in both the map control and site footer. Tile URL and attribution are configurable per campus. For high-traffic production deployments, configure a dedicated tile provider complying with usage policies.
- **Privacy**: Browser geolocation is requested **only** when the user clicks **Use my location** on the Directions page. Coordinates are used only for that route calculation and are never persisted on the backend.
- **Routing**:
  - Uses Dijkstra's shortest-path algorithm over campus-scoped `route_nodes` and `route_edges`.
  - When **Accessible step-free route only** is enabled, edges/nodes marked `wheelchair_accessible = false` are excluded.
  - When route data is missing (`no_route_network`), disconnected (`unreachable`), or outside the snap radius (`snap_out_of_range`), CampusWay reports the limitation clearly and never draws a straight line as a walking route.

---

## Known Limitations & Production Considerations

- **Indoor floor transitions**: While `floor` and `room` metadata are stored on locations and route nodes, multi-floor elevator/stairway graph weights and indoor floorplan switching are not yet modeled separately.
- **Migrations**: Local development auto-creates schema via SQLAlchemy `Base.metadata.create_all`; for zero-downtime production upgrades with PostgreSQL/PostGIS, configure Alembic migrations against `DATABASE_URL`.
- **Rate limiting & HTTPS**: In production, run behind a reverse proxy (Nginx/Caddy/Cloudflare) with TLS enabled so `Secure` session cookies and rate limiting protect `/api/admin/login` and upload endpoints.
