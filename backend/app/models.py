from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class Institution(Base):
    __tablename__ = "institutions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    short_name: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    logo_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    primary_color: Mapped[str] = mapped_column(String(20), nullable=False, default="#1B4D3E")
    accent_color: Mapped[str] = mapped_column(String(20), nullable=False, default="#D97706")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    website_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )

    campuses: Mapped[list["Campus"]] = relationship(
        "Campus", back_populates="institution", cascade="all, delete-orphan"
    )


class Campus(Base):
    __tablename__ = "campuses"
    __table_args__ = (
        UniqueConstraint("institution_id", "slug", name="uq_campus_institution_slug"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    institution_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), nullable=False)
    city: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    state: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    country: Mapped[str] = mapped_column(String(120), nullable=False, default="India")
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    center_lat: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    center_lng: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    default_zoom: Mapped[int] = mapped_column(Integer, nullable=False, default=16)
    bounds_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    tile_url: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        default="https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    )
    tile_attribution: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        default="© OpenStreetMap contributors",
    )
    data_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unverified")
    source: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    license: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )

    institution: Mapped["Institution"] = relationship("Institution", back_populates="campuses")
    locations: Mapped[list["Location"]] = relationship(
        "Location", back_populates="campus", cascade="all, delete-orphan"
    )
    route_nodes: Mapped[list["RouteNode"]] = relationship(
        "RouteNode", back_populates="campus", cascade="all, delete-orphan"
    )
    route_edges: Mapped[list["RouteEdge"]] = relationship(
        "RouteEdge", back_populates="campus", cascade="all, delete-orphan"
    )
    map_layers: Mapped[list["MapLayer"]] = relationship(
        "MapLayer", back_populates="campus", cascade="all, delete-orphan"
    )
    import_jobs: Mapped[list["ImportJob"]] = relationship(
        "ImportJob", back_populates="campus", cascade="all, delete-orphan"
    )


class MapLayer(Base):
    __tablename__ = "map_layers"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    campus_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("campuses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    layer_type: Mapped[str] = mapped_column(String(40), nullable=False, default="geojson_overlay")
    geojson_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    source: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    license: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    data_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unverified")
    visible_by_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    campus: Mapped["Campus"] = relationship("Campus", back_populates="map_layers")


class Location(Base):
    __tablename__ = "locations"
    __table_args__ = (
        UniqueConstraint("campus_id", "external_id", name="uq_location_campus_external_id"),
        Index("ix_locations_campus_category", "campus_id", "category"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    campus_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("campuses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    external_id: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    aliases_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    category: Mapped[str] = mapped_column(String(80), nullable=False, default="general")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geometry_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    building: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    floor: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    room: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    wheelchair_accessible: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    accessibility_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    opening_hours: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    source: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    license: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    data_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unverified")
    is_popular: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )

    campus: Mapped["Campus"] = relationship("Campus", back_populates="locations")


class RouteNode(Base):
    __tablename__ = "route_nodes"
    __table_args__ = (
        UniqueConstraint("campus_id", "external_id", name="uq_route_node_campus_external_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    campus_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("campuses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    external_id: Mapped[str] = mapped_column(String(120), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    floor: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    building: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    label: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    wheelchair_accessible: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    source: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    data_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unverified")

    campus: Mapped["Campus"] = relationship("Campus", back_populates="route_nodes")


class RouteEdge(Base):
    __tablename__ = "route_edges"
    __table_args__ = (
        UniqueConstraint("campus_id", "external_id", name="uq_route_edge_campus_external_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    campus_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("campuses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    external_id: Mapped[str] = mapped_column(String(120), nullable=False)
    from_node_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("route_nodes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    to_node_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("route_nodes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    distance_meters: Mapped[float] = mapped_column(Float, nullable=False)
    bidirectional: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    wheelchair_accessible: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    surface_type: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    instruction_hint: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    geometry_json: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    source: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    license: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    data_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unverified")

    campus: Mapped["Campus"] = relationship("Campus", back_populates="route_edges")


class ImportJob(Base):
    __tablename__ = "import_jobs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    campus_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("campuses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    filename: Mapped[str] = mapped_column(String(260), nullable=False)
    format: Mapped[str] = mapped_column(String(40), nullable=False)
    source: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    license: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    data_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unverified")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="preview")
    field_mapping_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    summary_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    errors_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    preview_payload_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_by: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    campus: Mapped["Campus"] = relationship("Campus", back_populates="import_jobs")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    actor: Mapped[str] = mapped_column(String(120), nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    target_type: Mapped[str] = mapped_column(String(80), nullable=False)
    target_id: Mapped[str] = mapped_column(String(120), nullable=False)
    campus_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    details_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class AdminUser(Base):
    __tablename__ = "admin_users"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    username: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(300), nullable=False)
    role: Mapped[str] = mapped_column(String(40), nullable=False, default="admin")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
