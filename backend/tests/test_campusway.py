from __future__ import annotations

import asyncio
import json
import os
import tempfile
from pathlib import Path

import httpx
import pytest

# Configure isolated temporary SQLite DB before importing app
_tmp_dir = tempfile.mkdtemp(prefix="campusway_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_tmp_dir) / 'test.db'}"
os.environ["SECRET_KEY"] = "test-secret-key-at-least-32-characters-long"
os.environ["ADMIN_BOOTSTRAP_USERNAME"] = "testadmin"
os.environ["ADMIN_BOOTSTRAP_PASSWORD"] = "test-pass-123"
os.environ["SEED_DEMO_DATA"] = "true"

from app.auth import ensure_bootstrap_admin  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import create_app  # noqa: E402
from app.seed import seed_demo_data  # noqa: E402


class SyncASGIClient:
    """Synchronous wrapper around httpx.AsyncClient + ASGITransport."""

    def __init__(self, app):
        self._loop = asyncio.new_event_loop()
        self._client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://testserver",
        )

    def request(self, method: str, url: str, **kwargs):
        return self._loop.run_until_complete(self._client.request(method, url, **kwargs))

    def get(self, url: str, **kwargs):
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs):
        return self.request("POST", url, **kwargs)

    def patch(self, url: str, **kwargs):
        return self.request("PATCH", url, **kwargs)

    def delete(self, url: str, **kwargs):
        return self.request("DELETE", url, **kwargs)

    def close(self):
        self._loop.run_until_complete(self._client.aclose())
        self._loop.close()


@pytest.fixture(scope="module")
def client():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        ensure_bootstrap_admin(db)
        seed_demo_data(db)
    finally:
        db.close()

    app = create_app()
    c = SyncASGIClient(app)
    try:
        yield c
    finally:
        c.close()


def _login_headers(client: SyncASGIClient) -> dict[str, str]:
    resp = client.post(
        "/api/admin/login",
        json={"username": "testadmin", "password": "test-pass-123"},
    )
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_institutions_and_campus_list(client: SyncASGIClient):
    resp = client.get("/api/institutions")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 2
    slugs = {i["slug"] for i in data}
    assert "horizon-sample-tech" in slugs
    assert "crescent-valley-demo" in slugs
    assert all(i["is_demo"] is True for i in data)

    # Search filter
    resp_q = client.get("/api/institutions?q=Crescent")
    assert resp_q.status_code == 200
    assert len(resp_q.json()) == 1
    assert resp_q.json()[0]["slug"] == "crescent-valley-demo"


def test_campus_scoping_and_search_filters(client: SyncASGIClient):
    insts = client.get("/api/institutions").json()
    horizon = next(i for i in insts if i["slug"] == "horizon-sample-tech")
    crescent = next(i for i in insts if i["slug"] == "crescent-valley-demo")

    h_campus_id = horizon["campuses"][0]["id"]
    c_campus_id = crescent["campuses"][0]["id"]

    # Alias search on Horizon campus ("LHC" -> Lecture Hall Complex)
    res = client.get(f"/api/campuses/{h_campus_id}/search?q=LHC")
    assert res.status_code == 200
    items = res.json()["items"]
    assert len(items) == 1
    assert "Lecture Hall Complex" in items[0]["name"]

    # Room search ("B-204" -> CSE Dept)
    res_room = client.get(f"/api/campuses/{h_campus_id}/search?q=B-204")
    assert res_room.status_code == 200
    assert len(res_room.json()["items"]) == 1
    assert res_room.json()["items"][0]["building"] == "Academic Tower B"

    # Campus isolation: Horizon locations must NOT appear in Crescent campus search
    res_cross = client.get(f"/api/campuses/{c_campus_id}/search?q=Lecture Hall Complex")
    assert res_cross.status_code == 200
    assert res_cross.json()["total"] == 0

    # Cross-campus location ID lookup returns 404
    h_loc_id = items[0]["id"]
    cross_detail = client.get(f"/api/campuses/{c_campus_id}/locations/{h_loc_id}")
    assert cross_detail.status_code == 404

    # Accessibility filter excludes the stairs-only Terrace Overlook
    all_locs = client.get(f"/api/campuses/{h_campus_id}/locations").json()["items"]
    acc_locs = client.get(f"/api/campuses/{h_campus_id}/locations?accessible=true").json()["items"]
    assert len(acc_locs) < len(all_locs)
    assert all(loc["wheelchair_accessible"] is True for loc in acc_locs)


def test_routing_valid_accessible_missing_and_unreachable(client: SyncASGIClient):
    insts = client.get("/api/institutions").json()
    horizon = next(i for i in insts if i["slug"] == "horizon-sample-tech")
    crescent = next(i for i in insts if i["slug"] == "crescent-valley-demo")

    h_campus_id = horizon["campuses"][0]["id"]
    c_west_id = next(c["id"] for c in crescent["campuses"] if c["slug"] == "west-ridge")

    locs = client.get(f"/api/campuses/{h_campus_id}/locations").json()["items"]
    library = next(l for l in locs if l["external_id"] == "demo-central-library")
    cse = next(l for l in locs if l["external_id"] == "demo-cse-dept")

    # Standard route (can take shorter stairs shortcut)
    r_std = client.post(
        f"/api/campuses/{h_campus_id}/routes",
        json={
            "start_location_id": library["id"],
            "end_location_id": cse["id"],
            "accessible_only": False,
        },
    )
    assert r_std.status_code == 200
    std_data = r_std.json()
    assert std_data["status"] == "ok"
    assert std_data["total_distance_meters"] > 0
    assert len(std_data["geometry"]) >= 2

    # Accessible route must avoid stairs and take ramp (longer or different steps)
    r_acc = client.post(
        f"/api/campuses/{h_campus_id}/routes",
        json={
            "start_location_id": library["id"],
            "end_location_id": cse["id"],
            "accessible_only": True,
        },
    )
    assert r_acc.status_code == 200
    acc_data = r_acc.json()
    assert acc_data["status"] == "ok"
    assert acc_data["total_distance_meters"] >= std_data["total_distance_meters"]
    assert all(s["wheelchair_accessible"] is not False for s in acc_data["steps"])

    # GPS snap out of range
    r_far = client.post(
        f"/api/campuses/{h_campus_id}/routes",
        json={
            "start_coords": {"latitude": 28.6139, "longitude": 77.2090},
            "end_location_id": cse["id"],
            "accessible_only": False,
        },
    )
    assert r_far.status_code == 200
    assert r_far.json()["status"] == "snap_out_of_range"

    # Campus without route network
    c_locs = client.get(f"/api/campuses/{c_west_id}/locations").json()["items"]
    r_missing = client.post(
        f"/api/campuses/{c_west_id}/routes",
        json={
            "start_location_id": c_locs[0]["id"],
            "end_location_id": c_locs[1]["id"],
        },
    )
    assert r_missing.status_code == 200
    assert r_missing.json()["status"] == "no_route_network"
    assert r_missing.json()["geometry"] == []


def test_admin_auth_required_and_import_preview_vs_publish(client: SyncASGIClient):
    # Unauthenticated admin call must fail
    unauth = client.get("/api/admin/institutions")
    assert unauth.status_code == 401

    bad_login = client.post(
        "/api/admin/login",
        json={"username": "testadmin", "password": "wrong-password"},
    )
    assert bad_login.status_code == 401

    headers = _login_headers(client)

    # Create a brand new non-demo institution & campus via admin API
    inst_resp = client.post(
        "/api/admin/institutions",
        headers=headers,
        json={
            "name": "National Testing Institute",
            "slug": "national-testing-inst",
            "short_name": "NTI",
            "primary_color": "#1E3A8A",
            "accent_color": "#059669",
            "is_demo": False,
        },
    )
    assert inst_resp.status_code == 201
    inst_id = inst_resp.json()["id"]

    campus_resp = client.post(
        "/api/admin/campuses",
        headers=headers,
        json={
            "institution_id": inst_id,
            "name": "Engineering Campus",
            "slug": "eng-campus",
            "city": "Bengaluru",
            "country": "India",
            "data_status": "verified",
            "source": "Campus Survey 2026",
            "license": "ODbL",
            "is_demo": False,
        },
    )
    assert campus_resp.status_code == 201
    campus_id = campus_resp.json()["id"]

    # Reject image/PDF maps honestly
    pdf_resp = client.post(
        f"/api/admin/campuses/{campus_id}/imports/preview",
        headers=headers,
        files={"file": ("campus_map.pdf", b"%PDF-1.4 mock", "application/pdf")},
        data={"format": "geojson", "data_status": "unverified"},
    )
    assert pdf_resp.status_code == 400
    assert "not georeferenced" in pdf_resp.json()["detail"].lower()

    # CSV with 2 valid rows, 1 duplicate ID, 1 invalid coordinate
    csv_content = (
        "id,name,category,description,latitude,longitude,aliases,wheelchair_accessible\n"
        "loc-1,Main Auditorium,academic,Large hall,12.9716,77.5946,Audi;Main Hall,true\n"
        "loc-2,Workshop Bay,department,Mechanical labs,12.9722,77.5951,Mech Bay,false\n"
        "loc-1,Duplicate Auditorium,academic,Dup,12.9730,77.5960,,true\n"
        "loc-bad,Bad Lat Place,general,Out of bounds,125.0,77.59,,true\n"
    ).encode("utf-8")

    preview_resp = client.post(
        f"/api/admin/campuses/{campus_id}/imports/preview",
        headers=headers,
        files={"file": ("locations.csv", csv_content, "text/csv")},
        data={
            "format": "csv",
            "source": "Estates Office CSV",
            "license": "CC-BY-4.0",
            "data_status": "verified",
        },
    )
    assert preview_resp.status_code == 200
    job = preview_resp.json()
    assert job["status"] == "preview"
    assert job["summary_json"]["valid_locations"] == 2
    assert job["summary_json"]["duplicate_ids"] == 1
    assert job["summary_json"]["skipped_or_invalid"] == 2

    # Preview MUST NOT publish locations yet
    locs_before = client.get(f"/api/campuses/{campus_id}/locations").json()
    assert locs_before["total"] == 0

    # Strict publish fails when errors exist unless allow_partial=true
    strict_pub = client.post(
        f"/api/admin/campuses/{campus_id}/imports/{job['id']}/publish",
        headers=headers,
    )
    assert strict_pub.status_code == 400

    # Partial publish succeeds for the 2 valid rows
    pub_resp = client.post(
        f"/api/admin/campuses/{campus_id}/imports/{job['id']}/publish?allow_partial=true",
        headers=headers,
    )
    assert pub_resp.status_code == 200
    assert pub_resp.json()["status"] == "published"

    locs_after = client.get(f"/api/campuses/{campus_id}/locations").json()
    assert locs_after["total"] == 2
    assert locs_after["items"][0]["data_status"] == "verified"

    # Now import a Route Network JSON with an isolated disconnected node to test unreachable
    network_doc = {
        "nodes": [
            {"id": "rn-1", "latitude": 12.9716, "longitude": 77.5946, "label": "Audi Plaza", "wheelchair_accessible": True},
            {"id": "rn-2", "latitude": 12.9722, "longitude": 77.5951, "label": "Workshop Gate", "wheelchair_accessible": True},
            {"id": "rn-isolated", "latitude": 12.9790, "longitude": 77.6010, "label": "Isolated Gate", "wheelchair_accessible": True},
        ],
        "edges": [
            {"id": "re-1", "from_node": "rn-1", "to_node": "rn-2", "bidirectional": True, "wheelchair_accessible": True}
        ],
    }
    net_prev = client.post(
        f"/api/admin/campuses/{campus_id}/imports/preview",
        headers=headers,
        files={"file": ("network.json", json.dumps(network_doc).encode("utf-8"), "application/json")},
        data={"format": "route_network", "source": "Estates Survey", "data_status": "verified"},
    )
    assert net_prev.status_code == 200
    net_job_id = net_prev.json()["id"]
    net_pub = client.post(
        f"/api/admin/campuses/{campus_id}/imports/{net_job_id}/publish",
        headers=headers,
    )
    assert net_pub.status_code == 200

    # Valid route on newly imported campus
    r_ok = client.post(
        f"/api/campuses/{campus_id}/routes",
        json={
            "start_coords": {"latitude": 12.9716, "longitude": 77.5946},
            "end_coords": {"latitude": 12.9722, "longitude": 77.5951},
        },
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["status"] == "ok"

    # Unreachable route to isolated node
    r_unreach = client.post(
        f"/api/campuses/{campus_id}/routes",
        json={
            "start_coords": {"latitude": 12.9716, "longitude": 77.5946},
            "end_coords": {"latitude": 12.9790, "longitude": 77.6010},
        },
    )
    assert r_unreach.status_code == 200
    assert r_unreach.json()["status"] == "unreachable"


def test_geojson_and_kml_imports(client: SyncASGIClient):
    headers = _login_headers(client)
    insts = client.get("/api/institutions").json()
    nti = next(i for i in insts if i["slug"] == "national-testing-inst")
    campus_id = nti["campuses"][0]["id"]

    geojson_doc = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "id": "geo-lib",
                "properties": {"name": "NTI Library", "category": "library", "wheelchair_accessible": True},
                "geometry": {"type": "Point", "coordinates": [77.5948, 12.9719]},
            },
            {
                "type": "Feature",
                "id": "geo-path-1",
                "properties": {"name": "Library Walk", "feature_kind": "path", "wheelchair_accessible": True},
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[77.5946, 12.9716], [77.5948, 12.9719]],
                },
            },
        ],
    }

    prev = client.post(
        f"/api/admin/campuses/{campus_id}/imports/preview",
        headers=headers,
        files={"file": ("campus.geojson", json.dumps(geojson_doc).encode("utf-8"), "application/geo+json")},
        data={"format": "geojson", "source": "OSM Export", "license": "ODbL", "data_status": "approximate"},
    )
    assert prev.status_code == 200
    assert prev.json()["summary_json"]["valid_locations"] == 1
    assert prev.json()["summary_json"]["valid_edges"] == 1
    assert prev.json()["summary_json"]["valid_layers"] == 1

    pub = client.post(
        f"/api/admin/campuses/{campus_id}/imports/{prev.json()['id']}/publish",
        headers=headers,
    )
    assert pub.status_code == 200

    # Test KML import
    kml_content = """<?xml version="1.0" encoding="UTF-8"?>
    <kml xmlns="http://www.opengis.net/kml/2.2">
      <Document>
        <Placemark>
          <name>KML Sports Ground</name>
          <description>Outdoor field</description>
          <ExtendedData>
            <Data name="id"><value>kml-sports</value></Data>
            <Data name="category"><value>sports</value></Data>
          </ExtendedData>
          <Point><coordinates>77.5955,12.9725,0</coordinates></Point>
        </Placemark>
      </Document>
    </kml>""".encode("utf-8")

    kml_prev = client.post(
        f"/api/admin/campuses/{campus_id}/imports/preview",
        headers=headers,
        files={"file": ("spots.kml", kml_content, "application/vnd.google-earth.kml+xml")},
        data={"format": "kml", "source": "Campus KML", "data_status": "unverified"},
    )
    assert kml_prev.status_code == 200
    assert kml_prev.json()["summary_json"]["valid_locations"] == 1
