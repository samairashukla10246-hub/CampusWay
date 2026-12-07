from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


DataStatus = Literal["verified", "approximate", "unverified", "mock"]
LocationStatus = Literal["active", "temporarily_closed", "permanently_closed"]
EntityStatus = Literal["active", "archived"]
ImportFormat = Literal["csv", "geojson", "route_network", "kml"]


# ---------------------------------------------------------------------------
# Institutions & Campuses
# ---------------------------------------------------------------------------


class CampusSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    institution_id: str
    name: str
    slug: str
    city: Optional[str] = None
    state: Optional[str] = None
    country: str
    address: Optional[str] = None
    center_lat: Optional[float] = None
    center_lng: Optional[float] = None
    default_zoom: int
    tile_url: str
    tile_attribution: str
    data_status: str
    source: Optional[str] = None
    license: Optional[str] = None
    is_demo: bool
    status: str


class InstitutionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    slug: str
    short_name: Optional[str] = None
    logo_url: Optional[str] = None
    primary_color: str
    accent_color: str
    description: Optional[str] = None
    website_url: Optional[str] = None
    status: str
    is_demo: bool
    created_at: datetime
    updated_at: datetime
    campuses: list[CampusSummary] = Field(default_factory=list)


class InstitutionCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    slug: str = Field(min_length=2, max_length=120, pattern=r"^[a-z0-9-]+$")
    short_name: Optional[str] = Field(default=None, max_length=40)
    logo_url: Optional[str] = Field(default=None, max_length=500)
    primary_color: str = Field(default="#1B4D3E", pattern=r"^#[0-9A-Fa-f]{6}$")
    accent_color: str = Field(default="#D97706", pattern=r"^#[0-9A-Fa-f]{6}$")
    description: Optional[str] = None
    website_url: Optional[str] = Field(default=None, max_length=500)
    is_demo: bool = False


class InstitutionUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    short_name: Optional[str] = Field(default=None, max_length=40)
    logo_url: Optional[str] = Field(default=None, max_length=500)
    primary_color: Optional[str] = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    accent_color: Optional[str] = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    description: Optional[str] = None
    website_url: Optional[str] = Field(default=None, max_length=500)
    status: Optional[EntityStatus] = None
    is_demo: Optional[bool] = None


class MapLayerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    campus_id: str
    name: str
    layer_type: str
    geojson_json: Optional[dict[str, Any]] = None
    source: Optional[str] = None
    license: Optional[str] = None
    data_status: str
    visible_by_default: bool
    created_at: datetime


class CampusDetailOut(CampusSummary):
    bounds_json: Optional[dict[str, Any]] = None
    institution_name: Optional[str] = None
    institution_slug: Optional[str] = None
    institution_short_name: Optional[str] = None
    primary_color: Optional[str] = None
    accent_color: Optional[str] = None
    logo_url: Optional[str] = None
    location_count: int = 0
    route_node_count: int = 0
    route_edge_count: int = 0
    has_routing: bool = False
    categories: list[str] = Field(default_factory=list)
    map_layers: list[MapLayerOut] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class CampusCreate(BaseModel):
    institution_id: str
    name: str = Field(min_length=2, max_length=200)
    slug: str = Field(min_length=2, max_length=120, pattern=r"^[a-z0-9-]+$")
    city: Optional[str] = Field(default=None, max_length=120)
    state: Optional[str] = Field(default=None, max_length=120)
    country: str = Field(default="India", max_length=120)
    address: Optional[str] = None
    center_lat: Optional[float] = Field(default=None, ge=-90, le=90)
    center_lng: Optional[float] = Field(default=None, ge=-180, le=180)
    default_zoom: int = Field(default=16, ge=2, le=20)
    tile_url: str = Field(
        default="https://tile.openstreetmap.org/{z}/{x}/{y}.png", max_length=500
    )
    tile_attribution: str = Field(
        default="© OpenStreetMap contributors", max_length=500
    )
    data_status: DataStatus = "unverified"
    source: Optional[str] = Field(default=None, max_length=300)
    license: Optional[str] = Field(default=None, max_length=200)
    is_demo: bool = False


class CampusUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    city: Optional[str] = Field(default=None, max_length=120)
    state: Optional[str] = Field(default=None, max_length=120)
    country: Optional[str] = Field(default=None, max_length=120)
    address: Optional[str] = None
    center_lat: Optional[float] = Field(default=None, ge=-90, le=90)
    center_lng: Optional[float] = Field(default=None, ge=-180, le=180)
    default_zoom: Optional[int] = Field(default=None, ge=2, le=20)
    tile_url: Optional[str] = Field(default=None, max_length=500)
    tile_attribution: Optional[str] = Field(default=None, max_length=500)
    data_status: Optional[DataStatus] = None
    source: Optional[str] = Field(default=None, max_length=300)
    license: Optional[str] = Field(default=None, max_length=200)
    status: Optional[EntityStatus] = None
    is_demo: Optional[bool] = None


# ---------------------------------------------------------------------------
# Locations
# ---------------------------------------------------------------------------


class LocationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    campus_id: str
    external_id: Optional[str] = None
    name: str
    aliases: list[str] = Field(default_factory=list)
    category: str
    description: Optional[str] = None
    latitude: float
    longitude: float
    geometry_json: Optional[dict[str, Any]] = None
    building: Optional[str] = None
    floor: Optional[str] = None
    room: Optional[str] = None
    status: str
    wheelchair_accessible: Optional[bool] = None
    accessibility_notes: Optional[str] = None
    opening_hours: Optional[str] = None
    source: Optional[str] = None
    license: Optional[str] = None
    data_status: str
    is_popular: bool
    created_at: datetime
    updated_at: datetime


class LocationListOut(BaseModel):
    campus_id: str
    total: int
    categories: list[str]
    items: list[LocationOut]


class LocationCreate(BaseModel):
    external_id: Optional[str] = Field(default=None, max_length=120)
    name: str = Field(min_length=1, max_length=200)
    aliases: list[str] = Field(default_factory=list)
    category: str = Field(default="general", min_length=1, max_length=80)
    description: Optional[str] = None
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    building: Optional[str] = Field(default=None, max_length=160)
    floor: Optional[str] = Field(default=None, max_length=40)
    room: Optional[str] = Field(default=None, max_length=80)
    status: LocationStatus = "active"
    wheelchair_accessible: Optional[bool] = None
    accessibility_notes: Optional[str] = None
    opening_hours: Optional[str] = Field(default=None, max_length=200)
    source: Optional[str] = Field(default=None, max_length=300)
    license: Optional[str] = Field(default=None, max_length=200)
    data_status: DataStatus = "unverified"
    is_popular: bool = False

    @field_validator("category")
    @classmethod
    def normalize_category(cls, v: str) -> str:
        return v.strip().lower().replace(" ", "_")


class LocationUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    aliases: Optional[list[str]] = None
    category: Optional[str] = Field(default=None, min_length=1, max_length=80)
    description: Optional[str] = None
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    building: Optional[str] = Field(default=None, max_length=160)
    floor: Optional[str] = Field(default=None, max_length=40)
    room: Optional[str] = Field(default=None, max_length=80)
    status: Optional[LocationStatus] = None
    wheelchair_accessible: Optional[bool] = None
    accessibility_notes: Optional[str] = None
    opening_hours: Optional[str] = Field(default=None, max_length=200)
    source: Optional[str] = Field(default=None, max_length=300)
    license: Optional[str] = Field(default=None, max_length=200)
    data_status: Optional[DataStatus] = None
    is_popular: Optional[bool] = None


# ---------------------------------------------------------------------------
# Routing
# ---------------------------------------------------------------------------


class CoordinatePoint(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class RouteRequest(BaseModel):
    start_location_id: Optional[str] = None
    start_coords: Optional[CoordinatePoint] = None
    end_location_id: Optional[str] = None
    end_coords: Optional[CoordinatePoint] = None
    accessible_only: bool = False


class RouteStepOut(BaseModel):
    index: int
    instruction: str
    distance_meters: float
    estimated_seconds: int
    from_label: Optional[str] = None
    to_label: Optional[str] = None
    surface_type: Optional[str] = None
    wheelchair_accessible: Optional[bool] = None


class RouteEndpointOut(BaseModel):
    label: str
    latitude: float
    longitude: float
    snapped_node_id: str
    snap_distance_meters: float
    location_id: Optional[str] = None


class RouteResponse(BaseModel):
    campus_id: str
    status: Literal["ok", "no_route_network", "unreachable", "snap_out_of_range", "invalid_request"]
    message: Optional[str] = None
    accessible_only: bool
    accessibility_complete: bool = False
    accessibility_warning: Optional[str] = None
    data_status: str = "unverified"
    source_summary: Optional[str] = None
    walking_speed_mps: float
    total_distance_meters: Optional[float] = None
    estimated_duration_seconds: Optional[int] = None
    start: Optional[RouteEndpointOut] = None
    end: Optional[RouteEndpointOut] = None
    geometry: list[list[float]] = Field(default_factory=list)  # [[lat, lng], ...]
    steps: list[RouteStepOut] = Field(default_factory=list)
    steps_supported: bool = False


# ---------------------------------------------------------------------------
# Imports & Audit
# ---------------------------------------------------------------------------


class ImportErrorItem(BaseModel):
    row_or_feature: str
    field: Optional[str] = None
    message: str
    severity: Literal["error", "warning"] = "error"


class ImportPreviewSummary(BaseModel):
    total_records: int
    valid_locations: int = 0
    valid_nodes: int = 0
    valid_edges: int = 0
    valid_layers: int = 0
    skipped_or_invalid: int = 0
    duplicate_ids: int = 0
    detected_categories: list[str] = Field(default_factory=list)
    detected_headers: list[str] = Field(default_factory=list)
    crs_note: str = "WGS 84 (EPSG:4326)"


class ImportJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    campus_id: str
    filename: str
    format: str
    source: Optional[str] = None
    license: Optional[str] = None
    data_status: str
    status: str
    field_mapping_json: Optional[dict[str, Any]] = None
    summary_json: dict[str, Any]
    errors_json: list[dict[str, Any]]
    preview_items: dict[str, Any] = Field(default_factory=dict)
    created_by: str
    created_at: datetime
    published_at: Optional[datetime] = None


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    actor: str
    action: str
    target_type: str
    target_id: str
    campus_id: Optional[str] = None
    details_json: Optional[dict[str, Any]] = None
    created_at: datetime


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=200)


class AdminSessionOut(BaseModel):
    username: str
    role: str
    access_token: Optional[str] = None
