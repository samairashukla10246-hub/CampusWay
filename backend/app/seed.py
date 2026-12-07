from __future__ import annotations

import math
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Campus, Institution, Location, MapLayer, RouteEdge, RouteNode


def haversine_meters(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371000.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def seed_demo_data(db: Session) -> None:
    """Populate clearly labeled demo institutions, campuses, locations, and walkable routes.

    Skipped automatically if any institution already exists in the database so
    admin edits or custom institution setups are preserved across restarts.
    """
    existing = db.scalar(select(Institution.id).limit(1))
    if existing is not None:
        return

    # ------------------------------------------------------------------
    # Demo Institution 1: Horizon Sample Institute of Technology (DEMO)
    # ------------------------------------------------------------------
    inst1 = Institution(
        name="Horizon Sample Institute of Technology (Demo)",
        slug="horizon-sample-tech",
        short_name="HSIT Demo",
        primary_color="#0F4C5C",
        accent_color="#D97706",
        description=(
            "Clearly labeled demonstration campus dataset for exploring CampusWay search, "
            "accessibility filters, and graph-based walking directions. Not a real college survey."
        ),
        website_url="https://example.edu/campusway-demo",
        status="active",
        is_demo=True,
    )
    db.add(inst1)
    db.flush()

    # Synthetic campus layout centered near (21.1458, 79.0882)
    base_lat = 21.1458
    base_lng = 79.0882

    campus1 = Campus(
        institution_id=inst1.id,
        name="Main Academic Campus (Demo)",
        slug="main-campus",
        city="Sample Nagar",
        state="Demo State",
        country="India",
        address="Plot 1, Sample Knowledge Park (Simulated Demo Coordinates)",
        center_lat=base_lat,
        center_lng=base_lng,
        default_zoom=17,
        tile_url="https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        tile_attribution="© OpenStreetMap contributors",
        data_status="mock",
        source="CampusWay Sample Dataset (Simulated)",
        license="CC0-1.0 (Sample Data)",
        is_demo=True,
        status="active",
    )
    db.add(campus1)
    db.flush()

    # Campus boundary overlay layer (mock)
    db.add(
        MapLayer(
            campus_id=campus1.id,
            name="Demo Campus Perimeter",
            layer_type="geojson_overlay",
            geojson_json={
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "properties": {"name": "Main Academic Campus Boundary (Demo)"},
                        "geometry": {
                            "type": "Polygon",
                            "coordinates": [
                                [
                                    [base_lng - 0.0028, base_lat - 0.0020],
                                    [base_lng + 0.0032, base_lat - 0.0020],
                                    [base_lng + 0.0032, base_lat + 0.0024],
                                    [base_lng - 0.0028, base_lat + 0.0024],
                                    [base_lng - 0.0028, base_lat - 0.0020],
                                ]
                            ],
                        },
                    }
                ],
            },
            source="CampusWay Sample Dataset (Simulated)",
            license="CC0-1.0 (Sample Data)",
            data_status="mock",
            visible_by_default=True,
        )
    )

    demo_locations = [
        {
            "external_id": "demo-main-gate",
            "name": "Main Entrance Gate",
            "aliases": ["Gate 1", "Security Gate", "Visitor Entry"],
            "category": "entrance",
            "description": "Primary pedestrian and visitor entry point with security desk.",
            "latitude": base_lat - 0.0014,
            "longitude": base_lng - 0.0018,
            "building": "Main Gatehouse",
            "floor": "Ground",
            "room": "Desk 1",
            "wheelchair_accessible": True,
            "accessibility_notes": "Level paved entrance path with tactile paving.",
            "opening_hours": "24/7",
            "is_popular": True,
        },
        {
            "external_id": "demo-admin-block",
            "name": "Administrative & Registrar Block",
            "aliases": ["Admin Building", "Registrar Office", "Dean Office"],
            "category": "administration",
            "description": "Admissions, student records, academic office, and visitor reception.",
            "latitude": base_lat - 0.0005,
            "longitude": base_lng - 0.0008,
            "building": "Admin Block",
            "floor": "Ground & 1st",
            "room": "Room 101-118",
            "wheelchair_accessible": True,
            "accessibility_notes": "Step-free ramp on east side and elevator to upper floor.",
            "opening_hours": "Mon-Fri 09:00-17:30",
            "is_popular": True,
        },
        {
            "external_id": "demo-central-library",
            "name": "Central Knowledge Library",
            "aliases": ["Central Library", "Reading Hall", "Digital Commons"],
            "category": "library",
            "description": "Three-level study complex, print archives, and quiet reading rooms.",
            "latitude": base_lat + 0.0003,
            "longitude": base_lng - 0.0002,
            "building": "Library Building",
            "floor": "All Floors",
            "room": "Reading Room A",
            "wheelchair_accessible": True,
            "accessibility_notes": "Accessible ramp entrance and elevator to study floors.",
            "opening_hours": "Daily 08:00-23:00",
            "is_popular": True,
        },
        {
            "external_id": "demo-lecture-hall",
            "name": "Lecture Hall Complex (LHC)",
            "aliases": ["LHC", "LH-101", "Auditorium Wing"],
            "category": "academic",
            "description": "Large tiered lecture halls (LH-101 to LH-204) and seminar rooms.",
            "latitude": base_lat + 0.0008,
            "longitude": base_lng + 0.0007,
            "building": "Lecture Hall Complex",
            "floor": "Ground - 2nd",
            "room": "LH-101",
            "wheelchair_accessible": True,
            "accessibility_notes": "Lift access from west atrium; designated seating in front row.",
            "opening_hours": "Mon-Sat 07:30-20:00",
            "is_popular": True,
        },
        {
            "external_id": "demo-cse-dept",
            "name": "Computer Science & Engineering Department",
            "aliases": ["CSE", "CS Block", "Computing Labs"],
            "category": "department",
            "description": "Faculty offices, systems labs, and undergraduate project rooms.",
            "latitude": base_lat + 0.0014,
            "longitude": base_lng + 0.0002,
            "building": "Academic Tower B",
            "floor": "2nd Floor",
            "room": "B-204",
            "wheelchair_accessible": True,
            "accessibility_notes": "Accessible via central elevator core.",
            "opening_hours": "Mon-Fri 08:30-19:00",
            "is_popular": True,
        },
        {
            "external_id": "demo-cafeteria",
            "name": "Student Dining & Courtyard Cafe",
            "aliases": ["Mess", "Canteen", "Food Court"],
            "category": "dining",
            "description": "Main student dining hall, coffee kiosk, and shaded courtyard seating.",
            "latitude": base_lat - 0.0002,
            "longitude": base_lng + 0.0010,
            "building": "Student Center",
            "floor": "Ground",
            "room": "Courtyard",
            "wheelchair_accessible": True,
            "accessibility_notes": "Level courtyard entry with wide doorway.",
            "opening_hours": "Daily 07:30-22:00",
            "is_popular": True,
        },
        {
            "external_id": "demo-health-center",
            "name": "Campus Health & Wellness Center",
            "aliases": ["Clinic", "Medical Unit", "Dispensary"],
            "category": "health",
            "description": "Outpatient clinic, first-aid bay, and counseling rooms.",
            "latitude": base_lat - 0.0010,
            "longitude": base_lng + 0.0006,
            "building": "Wellness Pavilion",
            "floor": "Ground",
            "room": "Reception",
            "wheelchair_accessible": True,
            "accessibility_notes": "Step-free ambulance & wheelchair bay.",
            "opening_hours": "24/7 Emergency; OPD 09:00-18:00",
            "is_popular": False,
        },
        {
            "external_id": "demo-hostel-north",
            "name": "North Residence Hostel (Block A)",
            "aliases": ["Hostel A", "North Dorm", "Residence Hall"],
            "category": "hostel",
            "description": "Student residential block with common room and laundry.",
            "latitude": base_lat + 0.0018,
            "longitude": base_lng + 0.0018,
            "building": "Hostel Block A",
            "floor": "Ground - 4th",
            "room": "Warden Office",
            "wheelchair_accessible": True,
            "accessibility_notes": "Ground-floor accessible rooms and ramp.",
            "opening_hours": "24/7 (Residents & Authorized Guests)",
            "is_popular": False,
        },
        {
            "external_id": "demo-sports-field",
            "name": "Athletics Track & Sports Complex",
            "aliases": ["Gymkhana", "Sports Ground", "Indoor Courts"],
            "category": "sports",
            "description": "400m track, multipurpose courts, and fitness center.",
            "latitude": base_lat - 0.0008,
            "longitude": base_lng + 0.0021,
            "building": "Sports Complex",
            "floor": "Ground",
            "room": "Main Pavilion",
            "wheelchair_accessible": True,
            "accessibility_notes": "Paved spectator path around track.",
            "opening_hours": "Daily 06:00-21:00",
            "is_popular": False,
        },
        {
            "external_id": "demo-overlook-terrace",
            "name": "Hilltop Steps & Terrace Overlook",
            "aliases": ["Stepped Plaza", "North Steps"],
            "category": "landmark",
            "description": "Stepped pedestrian shortcut connecting the library quad to the north lawn.",
            "latitude": base_lat + 0.0010,
            "longitude": base_lng - 0.0008,
            "building": None,
            "floor": None,
            "room": None,
            "wheelchair_accessible": False,
            "accessibility_notes": "Accessible only via steep stone stairs (no ramp).",
            "opening_hours": "Open 24/7",
            "is_popular": False,
        },
    ]

    for item in demo_locations:
        db.add(
            Location(
                campus_id=campus1.id,
                external_id=item["external_id"],
                name=item["name"],
                aliases_json=item["aliases"],
                category=item["category"],
                description=item["description"],
                latitude=item["latitude"],
                longitude=item["longitude"],
                building=item["building"],
                floor=item["floor"],
                room=item["room"],
                status="active",
                wheelchair_accessible=item["wheelchair_accessible"],
                accessibility_notes=item["accessibility_notes"],
                opening_hours=item["opening_hours"],
                source="CampusWay Sample Dataset (Simulated)",
                license="CC0-1.0 (Sample Data)",
                data_status="mock",
                is_popular=item["is_popular"],
            )
        )

    # Walkable graph nodes for Main Academic Campus (Demo)
    # Includes an accessible path AND a non-accessible stairs shortcut between Library & CSE
    node_specs = [
        ("n-gate", base_lat - 0.0014, base_lng - 0.0018, "Main Gate Plaza", True),
        ("n-gate-jct", base_lat - 0.0010, base_lng - 0.0012, "South Avenue Junction", True),
        ("n-admin", base_lat - 0.0005, base_lng - 0.0008, "Admin Block Entrance", True),
        ("n-quad-sw", base_lat - 0.0002, base_lng - 0.0004, "Central Quad Southwest", True),
        ("n-library", base_lat + 0.0003, base_lng - 0.0002, "Central Library Plaza", True),
        ("n-steps", base_lat + 0.0009, base_lng - 0.0005, "North Steps (Stairs Only)", False),
        ("n-ramp-west", base_lat + 0.0006, base_lng + 0.0003, "Library East Accessible Walk", True),
        ("n-lhc", base_lat + 0.0008, base_lng + 0.0007, "LHC Forecourt", True),
        ("n-cse", base_lat + 0.0014, base_lng + 0.0002, "Academic Tower B / CSE", True),
        ("n-cafe", base_lat - 0.0002, base_lng + 0.0010, "Student Center Courtyard", True),
        ("n-health", base_lat - 0.0010, base_lng + 0.0006, "Wellness Pavilion Path", True),
        ("n-sports", base_lat - 0.0008, base_lng + 0.0021, "Sports Complex Gate", True),
        ("n-hostel", base_lat + 0.0018, base_lng + 0.0018, "North Residence Walkway", True),
        ("n-east-jct", base_lat + 0.0006, base_lng + 0.0015, "East Ring Walkway", True),
    ]

    nodes_by_ext: dict[str, RouteNode] = {}
    for ext_id, lat, lng, label, accessible in node_specs:
        node = RouteNode(
            campus_id=campus1.id,
            external_id=ext_id,
            latitude=lat,
            longitude=lng,
            label=label,
            wheelchair_accessible=accessible,
            source="CampusWay Sample Dataset (Simulated)",
            data_status="mock",
        )
        db.add(node)
        nodes_by_ext[ext_id] = node
    db.flush()

    edge_specs = [
        ("e-1", "n-gate", "n-gate-jct", True, "paved", "Walk northeast along Main Entrance Boulevard"),
        ("e-2", "n-gate-jct", "n-admin", True, "paved", "Continue toward Administrative Block"),
        ("e-3", "n-gate-jct", "n-health", True, "paved", "Follow South Avenue east toward Wellness Pavilion"),
        ("e-4", "n-admin", "n-quad-sw", True, "paved", "Enter Central Quad"),
        ("e-5", "n-quad-sw", "n-library", True, "paved", "Walk north across Central Quad to Library Plaza"),
        ("e-6", "n-quad-sw", "n-cafe", True, "paved", "Head east along Quad Promenade toward Student Center"),
        ("e-7", "n-library", "n-steps", False, "stairs", "Take North Steps shortcut (stairs, not step-free)"),
        ("e-8", "n-steps", "n-cse", False, "stairs", "Continue past Overlook Terrace to Academic Tower B"),
        ("e-9", "n-library", "n-ramp-west", True, "ramp", "Take step-free ramp walkway east of Library"),
        ("e-10", "n-ramp-west", "n-lhc", True, "paved", "Walk toward Lecture Hall Complex"),
        ("e-11", "n-ramp-west", "n-cse", True, "paved", "Follow accessible path north to Academic Tower B"),
        ("e-12", "n-lhc", "n-cse", True, "paved", "Walk northwest from LHC to Academic Tower B"),
        ("e-13", "n-lhc", "n-cafe", True, "paved", "Walk south from LHC to Student Center Courtyard"),
        ("e-14", "n-lhc", "n-east-jct", True, "paved", "Head east to East Ring Walkway"),
        ("e-15", "n-cafe", "n-health", True, "paved", "Walk south past Student Center to Wellness Pavilion"),
        ("e-16", "n-cafe", "n-east-jct", True, "paved", "Follow path northeast to East Ring Walkway"),
        ("e-17", "n-health", "n-sports", True, "paved", "Walk east along Sports Perimeter Path"),
        ("e-18", "n-east-jct", "n-sports", True, "paved", "Walk south on East Ring Walkway to Sports Complex"),
        ("e-19", "n-east-jct", "n-hostel", True, "paved", "Continue north on East Ring Walkway to Hostel Block A"),
        ("e-20", "n-cse", "n-hostel", True, "paved", "Follow North Campus Link east to Hostel Block A"),
    ]

    for ext_id, u_ext, v_ext, accessible, surface, hint in edge_specs:
        u = nodes_by_ext[u_ext]
        v = nodes_by_ext[v_ext]
        dist = round(haversine_meters(u.latitude, u.longitude, v.latitude, v.longitude), 2)
        db.add(
            RouteEdge(
                campus_id=campus1.id,
                external_id=ext_id,
                from_node_id=u.id,
                to_node_id=v.id,
                distance_meters=dist,
                bidirectional=True,
                wheelchair_accessible=accessible,
                surface_type=surface,
                instruction_hint=hint,
                geometry_json=[[u.latitude, u.longitude], [v.latitude, v.longitude]],
                source="CampusWay Sample Dataset (Simulated)",
                license="CC0-1.0 (Sample Data)",
                data_status="mock",
            )
        )

    # ------------------------------------------------------------------
    # Demo Institution 2: Crescent Valley University (Multi-Campus Demo)
    # Campus A has locations + no route network yet (shows honest missing-route UX)
    # ------------------------------------------------------------------
    inst2 = Institution(
        name="Crescent Valley University (Demo)",
        slug="crescent-valley-demo",
        short_name="CVU Demo",
        primary_color="#312E81",
        accent_color="#0D9488",
        description=(
            "Multi-campus sample institution demonstrating institution switching and "
            "how CampusWay behaves when a campus has locations without a published walking graph."
        ),
        website_url="https://example.edu/cvu-demo",
        status="active",
        is_demo=True,
    )
    db.add(inst2)
    db.flush()

    cvu_lat, cvu_lng = 18.5204, 73.8567
    campus2a = Campus(
        institution_id=inst2.id,
        name="West Ridge Campus (Demo — No Route Graph)",
        slug="west-ridge",
        city="Sample City",
        state="Demo Region",
        country="India",
        address="Ridge Road, Sample City (Simulated Demo Coordinates)",
        center_lat=cvu_lat,
        center_lng=cvu_lng,
        default_zoom=16,
        tile_url="https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        tile_attribution="© OpenStreetMap contributors",
        data_status="mock",
        source="CampusWay Sample Dataset (Simulated)",
        license="CC0-1.0 (Sample Data)",
        is_demo=True,
        status="active",
    )
    campus2b = Campus(
        institution_id=inst2.id,
        name="Downtown Law Annex (Demo — Empty Campus)",
        slug="law-annex",
        city="Sample City",
        state="Demo Region",
        country="India",
        address="Annex Avenue (Awaiting Admin Import)",
        center_lat=cvu_lat + 0.012,
        center_lng=cvu_lng + 0.014,
        default_zoom=16,
        tile_url="https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        tile_attribution="© OpenStreetMap contributors",
        data_status="unverified",
        source="Awaiting campus data import",
        license=None,
        is_demo=True,
        status="active",
    )
    db.add_all([campus2a, campus2b])
    db.flush()

    db.add_all(
        [
            Location(
                campus_id=campus2a.id,
                external_id="cvu-science",
                name="Science & Innovation Wing",
                aliases_json=["Science Block", "Physics Lab"],
                category="academic",
                description="Sample location on a campus without a route network yet.",
                latitude=cvu_lat + 0.0005,
                longitude=cvu_lng - 0.0004,
                building="Science Wing",
                floor="1st",
                room="S-104",
                status="active",
                wheelchair_accessible=True,
                opening_hours="Mon-Fri 09:00-18:00",
                source="CampusWay Sample Dataset (Simulated)",
                license="CC0-1.0 (Sample Data)",
                data_status="mock",
                is_popular=True,
            ),
            Location(
                campus_id=campus2a.id,
                external_id="cvu-auditorium",
                name="Convocation Hall",
                aliases_json=["Main Hall", "Auditorium"],
                category="landmark",
                description="Sample assembly hall demonstrating map-only fallback when routing is unavailable.",
                latitude=cvu_lat - 0.0006,
                longitude=cvu_lng + 0.0008,
                building="Convocation Building",
                floor="Ground",
                room="Main Hall",
                status="active",
                wheelchair_accessible=None,
                opening_hours="By event schedule",
                source="CampusWay Sample Dataset (Simulated)",
                license="CC0-1.0 (Sample Data)",
                data_status="mock",
                is_popular=True,
            ),
        ]
    )

    db.commit()
