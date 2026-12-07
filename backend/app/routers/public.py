from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from ..database import get_db
from ..models import Campus, Institution, Location, MapLayer, RouteEdge, RouteNode
from ..schemas import (
    CampusDetailOut,
    CampusSummary,
    InstitutionOut,
    LocationListOut,
    LocationOut,
    MapLayerOut,
    RouteRequest,
    RouteResponse,
)
from ..services.routing import compute_campus_route

router = APIRouter(prefix="/api", tags=["Public"])


def _location_to_out(loc: Location) -> LocationOut:
    return LocationOut(
        id=loc.id,
        campus_id=loc.campus_id,
        external_id=loc.external_id,
        name=loc.name,
        aliases=list(loc.aliases_json or []),
        category=loc.category,
        description=loc.description,
        latitude=loc.latitude,
        longitude=loc.longitude,
        geometry_json=loc.geometry_json,
        building=loc.building,
        floor=loc.floor,
        room=loc.room,
        status=loc.status,
        wheelchair_accessible=loc.wheelchair_accessible,
        accessibility_notes=loc.accessibility_notes,
        opening_hours=loc.opening_hours,
        source=loc.source,
        license=loc.license,
        data_status=loc.data_status,
        is_popular=loc.is_popular,
        created_at=loc.created_at,
        updated_at=loc.updated_at,
    )


def _get_active_campus_or_404(db: Session, campus_id: str) -> Campus:
    campus = db.scalar(
        select(Campus)
        .options(selectinload(Campus.institution), selectinload(Campus.map_layers))
        .where(Campus.id == campus_id, Campus.status == "active")
    )
    if campus is None or campus.institution.status != "active":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Campus not found or unavailable.",
        )
    return campus


@router.get("/health")
def health_check():
    return {"status": "ok", "service": "CampusWay API"}


@router.get("/institutions", response_model=list[InstitutionOut])
def list_institutions(
    q: Optional[str] = Query(default=None, max_length=120),
    db: Session = Depends(get_db),
):
    stmt = (
        select(Institution)
        .options(selectinload(Institution.campuses))
        .where(Institution.status == "active")
        .order_by(Institution.is_demo.asc(), Institution.name.asc())
    )
    institutions = list(db.scalars(stmt))
    query = (q or "").strip().lower()
    results: list[InstitutionOut] = []
    for inst in institutions:
        active_campuses = [
            CampusSummary.model_validate(c)
            for c in sorted(inst.campuses, key=lambda x: x.name)
            if c.status == "active"
        ]
        if query:
            haystack = " ".join(
                [
                    inst.name,
                    inst.short_name or "",
                    inst.slug,
                    inst.description or "",
                    *[f"{c.name} {c.city or ''} {c.state or ''}" for c in active_campuses],
                ]
            ).lower()
            if query not in haystack:
                continue
        results.append(
            InstitutionOut(
                id=inst.id,
                name=inst.name,
                slug=inst.slug,
                short_name=inst.short_name,
                logo_url=inst.logo_url,
                primary_color=inst.primary_color,
                accent_color=inst.accent_color,
                description=inst.description,
                website_url=inst.website_url,
                status=inst.status,
                is_demo=inst.is_demo,
                created_at=inst.created_at,
                updated_at=inst.updated_at,
                campuses=active_campuses,
            )
        )
    return results


@router.get("/institutions/{institution_slug}/campuses", response_model=list[CampusSummary])
def list_institution_campuses(institution_slug: str, db: Session = Depends(get_db)):
    inst = db.scalar(
        select(Institution)
        .options(selectinload(Institution.campuses))
        .where(Institution.slug == institution_slug, Institution.status == "active")
    )
    if inst is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Institution '{institution_slug}' not found.",
        )
    return [
        CampusSummary.model_validate(c)
        for c in sorted(inst.campuses, key=lambda x: x.name)
        if c.status == "active"
    ]


@router.get("/campuses/{campus_id}", response_model=CampusDetailOut)
def get_campus_detail(campus_id: str, db: Session = Depends(get_db)):
    campus = _get_active_campus_or_404(db, campus_id)
    loc_count = (
        db.scalar(select(func.count(Location.id)).where(Location.campus_id == campus.id)) or 0
    )
    node_count = (
        db.scalar(select(func.count(RouteNode.id)).where(RouteNode.campus_id == campus.id)) or 0
    )
    edge_count = (
        db.scalar(select(func.count(RouteEdge.id)).where(RouteEdge.campus_id == campus.id)) or 0
    )
    cats = list(
        db.scalars(
            select(Location.category)
            .where(Location.campus_id == campus.id)
            .distinct()
            .order_by(Location.category)
        )
    )
    return CampusDetailOut(
        id=campus.id,
        institution_id=campus.institution_id,
        name=campus.name,
        slug=campus.slug,
        city=campus.city,
        state=campus.state,
        country=campus.country,
        address=campus.address,
        center_lat=campus.center_lat,
        center_lng=campus.center_lng,
        default_zoom=campus.default_zoom,
        tile_url=campus.tile_url,
        tile_attribution=campus.tile_attribution,
        data_status=campus.data_status,
        source=campus.source,
        license=campus.license,
        is_demo=campus.is_demo,
        status=campus.status,
        bounds_json=campus.bounds_json,
        institution_name=campus.institution.name,
        institution_slug=campus.institution.slug,
        institution_short_name=campus.institution.short_name,
        primary_color=campus.institution.primary_color,
        accent_color=campus.institution.accent_color,
        logo_url=campus.institution.logo_url,
        location_count=loc_count,
        route_node_count=node_count,
        route_edge_count=edge_count,
        has_routing=node_count > 0 and edge_count > 0,
        categories=cats,
        map_layers=[MapLayerOut.model_validate(l) for l in campus.map_layers],
        created_at=campus.created_at,
        updated_at=campus.updated_at,
    )


def _filter_locations(
    db: Session,
    campus_id: str,
    q: Optional[str] = None,
    category: Optional[str] = None,
    accessible: Optional[bool] = None,
    popular: Optional[bool] = None,
) -> LocationListOut:
    _get_active_campus_or_404(db, campus_id)
    all_locs = list(
        db.scalars(
            select(Location)
            .where(Location.campus_id == campus_id)
            .order_by(Location.is_popular.desc(), Location.name.asc())
        )
    )
    categories = sorted({loc.category for loc in all_locs})
    query = (q or "").strip().lower()
    cat_filter = (category or "").strip().lower()

    filtered: list[LocationOut] = []
    for loc in all_locs:
        if cat_filter and cat_filter != "all" and loc.category.lower() != cat_filter:
            continue
        if accessible is True and loc.wheelchair_accessible is not True:
            continue
        if popular is True and not loc.is_popular:
            continue
        if query:
            aliases = [str(a).lower() for a in (loc.aliases_json or [])]
            searchable = " ".join(
                [
                    loc.name.lower(),
                    " ".join(aliases),
                    loc.category.lower(),
                    (loc.building or "").lower(),
                    (loc.floor or "").lower(),
                    (loc.room or "").lower(),
                    (loc.description or "").lower(),
                ]
            )
            if query not in searchable:
                continue
        filtered.append(_location_to_out(loc))

    return LocationListOut(
        campus_id=campus_id,
        total=len(filtered),
        categories=categories,
        items=filtered,
    )


@router.get("/campuses/{campus_id}/locations", response_model=LocationListOut)
def list_campus_locations(
    campus_id: str,
    category: Optional[str] = Query(default=None),
    accessible: Optional[bool] = Query(default=None),
    popular: Optional[bool] = Query(default=None),
    db: Session = Depends(get_db),
):
    return _filter_locations(
        db, campus_id, category=category, accessible=accessible, popular=popular
    )


@router.get("/campuses/{campus_id}/search", response_model=LocationListOut)
def search_campus_locations(
    campus_id: str,
    q: Optional[str] = Query(default="", max_length=160),
    category: Optional[str] = Query(default=None),
    accessible: Optional[bool] = Query(default=None),
    db: Session = Depends(get_db),
):
    return _filter_locations(
        db, campus_id, q=q, category=category, accessible=accessible
    )


@router.get("/campuses/{campus_id}/locations/{location_id}", response_model=LocationOut)
def get_campus_location(campus_id: str, location_id: str, db: Session = Depends(get_db)):
    _get_active_campus_or_404(db, campus_id)
    loc = db.scalar(
        select(Location).where(
            Location.id == location_id,
            Location.campus_id == campus_id,
        )
    )
    if loc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Location not found on this campus.",
        )
    return _location_to_out(loc)


@router.post("/campuses/{campus_id}/routes", response_model=RouteResponse)
def calculate_route(campus_id: str, req: RouteRequest, db: Session = Depends(get_db)):
    _get_active_campus_or_404(db, campus_id)
    return compute_campus_route(db, campus_id, req)
