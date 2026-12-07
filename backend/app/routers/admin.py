from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..auth import (
    SESSION_COOKIE_NAME,
    create_session_token,
    get_current_admin,
    verify_password,
)
from ..config import get_settings
from ..database import get_db
from ..models import (
    AdminUser,
    AuditLog,
    Campus,
    ImportJob,
    Institution,
    Location,
    MapLayer,
    RouteEdge,
    RouteNode,
)
from ..schemas import (
    AdminSessionOut,
    AuditLogOut,
    CampusCreate,
    CampusSummary,
    CampusUpdate,
    ImportJobOut,
    InstitutionCreate,
    InstitutionOut,
    InstitutionUpdate,
    LocationCreate,
    LocationOut,
    LocationUpdate,
    LoginRequest,
)
from ..services.importers import parse_import_payload
from .public import _location_to_out

router = APIRouter(prefix="/api/admin", tags=["Admin"])


def _log_audit(
    db: Session,
    *,
    actor: str,
    action: str,
    target_type: str,
    target_id: str,
    campus_id: Optional[str] = None,
    details: Optional[dict] = None,
) -> None:
    db.add(
        AuditLog(
            actor=actor,
            action=action,
            target_type=target_type,
            target_id=target_id,
            campus_id=campus_id,
            details_json=details,
        )
    )


def _import_job_to_out(job: ImportJob) -> ImportJobOut:
    payload = job.preview_payload_json or {}
    return ImportJobOut(
        id=job.id,
        campus_id=job.campus_id,
        filename=job.filename,
        format=job.format,
        source=job.source,
        license=job.license,
        data_status=job.data_status,
        status=job.status,
        field_mapping_json=job.field_mapping_json,
        summary_json=job.summary_json or {},
        errors_json=job.errors_json or [],
        preview_items={
            "locations": (payload.get("locations") or [])[:50],
            "nodes_count": len(payload.get("nodes") or []),
            "edges_count": len(payload.get("edges") or []),
            "layers_count": len(payload.get("layers") or []),
        },
        created_by=job.created_by,
        created_at=job.created_at,
        published_at=job.published_at,
    )


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------


@router.post("/login", response_model=AdminSessionOut)
def admin_login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(
        select(AdminUser).where(
            AdminUser.username == payload.username.strip(),
            AdminUser.is_active.is_(True),
        )
    )
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    token = create_session_token(user.username, user.role)
    settings = get_settings()
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.is_production,
        max_age=settings.session_ttl_minutes * 60,
    )
    _log_audit(
        db,
        actor=user.username,
        action="admin_login",
        target_type="admin_user",
        target_id=user.id,
    )
    db.commit()
    return AdminSessionOut(username=user.username, role=user.role, access_token=token)


@router.post("/logout")
def admin_logout(response: Response):
    response.delete_cookie(SESSION_COOKIE_NAME)
    return {"status": "logged_out"}


@router.get("/me", response_model=AdminSessionOut)
def admin_me(admin: AdminUser = Depends(get_current_admin)):
    return AdminSessionOut(username=admin.username, role=admin.role)


# ---------------------------------------------------------------------------
# Institutions & Campuses
# ---------------------------------------------------------------------------


@router.get("/institutions", response_model=list[InstitutionOut])
def admin_list_institutions(
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    institutions = list(
        db.scalars(
            select(Institution)
            .options(selectinload(Institution.campuses))
            .order_by(Institution.name.asc())
        )
    )
    return [
        InstitutionOut(
            id=i.id,
            name=i.name,
            slug=i.slug,
            short_name=i.short_name,
            logo_url=i.logo_url,
            primary_color=i.primary_color,
            accent_color=i.accent_color,
            description=i.description,
            website_url=i.website_url,
            status=i.status,
            is_demo=i.is_demo,
            created_at=i.created_at,
            updated_at=i.updated_at,
            campuses=[CampusSummary.model_validate(c) for c in sorted(i.campuses, key=lambda x: x.name)],
        )
        for i in institutions
    ]


@router.post("/institutions", response_model=InstitutionOut, status_code=status.HTTP_201_CREATED)
def admin_create_institution(
    body: InstitutionCreate,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    existing = db.scalar(select(Institution).where(Institution.slug == body.slug))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"An institution with slug '{body.slug}' already exists.",
        )
    inst = Institution(
        name=body.name.strip(),
        slug=body.slug.strip(),
        short_name=body.short_name.strip() if body.short_name else None,
        logo_url=body.logo_url.strip() if body.logo_url else None,
        primary_color=body.primary_color,
        accent_color=body.accent_color,
        description=body.description,
        website_url=body.website_url,
        is_demo=body.is_demo,
        status="active",
    )
    db.add(inst)
    db.flush()
    _log_audit(
        db,
        actor=admin.username,
        action="create_institution",
        target_type="institution",
        target_id=inst.id,
        details={"slug": inst.slug, "name": inst.name},
    )
    db.commit()
    db.refresh(inst)
    return InstitutionOut(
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
        campuses=[],
    )


@router.patch("/institutions/{institution_id}", response_model=InstitutionOut)
def admin_update_institution(
    institution_id: str,
    body: InstitutionUpdate,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    inst = db.scalar(
        select(Institution)
        .options(selectinload(Institution.campuses))
        .where(Institution.id == institution_id)
    )
    if inst is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Institution not found.")

    changes = body.model_dump(exclude_unset=True)
    for k, v in changes.items():
        setattr(inst, k, v)
    _log_audit(
        db,
        actor=admin.username,
        action="update_institution",
        target_type="institution",
        target_id=inst.id,
        details={"updated_fields": list(changes.keys())},
    )
    db.commit()
    db.refresh(inst)
    return InstitutionOut(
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
        campuses=[CampusSummary.model_validate(c) for c in inst.campuses],
    )


@router.post("/campuses", response_model=CampusSummary, status_code=status.HTTP_201_CREATED)
def admin_create_campus(
    body: CampusCreate,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    inst = db.scalar(select(Institution).where(Institution.id == body.institution_id))
    if inst is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Institution not found.")
    existing = db.scalar(
        select(Campus).where(
            Campus.institution_id == body.institution_id,
            Campus.slug == body.slug,
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Campus slug '{body.slug}' already exists for this institution.",
        )

    campus = Campus(**body.model_dump(), status="active")
    db.add(campus)
    db.flush()
    _log_audit(
        db,
        actor=admin.username,
        action="create_campus",
        target_type="campus",
        target_id=campus.id,
        campus_id=campus.id,
        details={"slug": campus.slug, "name": campus.name},
    )
    db.commit()
    db.refresh(campus)
    return CampusSummary.model_validate(campus)


@router.patch("/campuses/{campus_id}", response_model=CampusSummary)
def admin_update_campus(
    campus_id: str,
    body: CampusUpdate,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    campus = db.scalar(select(Campus).where(Campus.id == campus_id))
    if campus is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campus not found.")
    changes = body.model_dump(exclude_unset=True)
    for k, v in changes.items():
        setattr(campus, k, v)
    _log_audit(
        db,
        actor=admin.username,
        action="update_campus",
        target_type="campus",
        target_id=campus.id,
        campus_id=campus.id,
        details={"updated_fields": list(changes.keys())},
    )
    db.commit()
    db.refresh(campus)
    return CampusSummary.model_validate(campus)


# ---------------------------------------------------------------------------
# Campus Locations CRUD
# ---------------------------------------------------------------------------


@router.get("/campuses/{campus_id}/locations", response_model=list[LocationOut])
def admin_list_locations(
    campus_id: str,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    campus = db.scalar(select(Campus).where(Campus.id == campus_id))
    if campus is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campus not found.")
    locs = list(
        db.scalars(
            select(Location)
            .where(Location.campus_id == campus_id)
            .order_by(Location.name.asc())
        )
    )
    return [_location_to_out(loc) for loc in locs]


@router.post(
    "/campuses/{campus_id}/locations",
    response_model=LocationOut,
    status_code=status.HTTP_201_CREATED,
)
def admin_create_location(
    campus_id: str,
    body: LocationCreate,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    campus = db.scalar(select(Campus).where(Campus.id == campus_id))
    if campus is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campus not found.")

    if body.external_id:
        dup = db.scalar(
            select(Location).where(
                Location.campus_id == campus_id,
                Location.external_id == body.external_id,
            )
        )
        if dup is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Location with external_id '{body.external_id}' already exists on this campus.",
            )

    loc = Location(
        campus_id=campus_id,
        external_id=body.external_id,
        name=body.name.strip(),
        aliases_json=body.aliases,
        category=body.category,
        description=body.description,
        latitude=body.latitude,
        longitude=body.longitude,
        building=body.building,
        floor=body.floor,
        room=body.room,
        status=body.status,
        wheelchair_accessible=body.wheelchair_accessible,
        accessibility_notes=body.accessibility_notes,
        opening_hours=body.opening_hours,
        source=body.source,
        license=body.license,
        data_status=body.data_status,
        is_popular=body.is_popular,
    )
    db.add(loc)
    db.flush()
    _log_audit(
        db,
        actor=admin.username,
        action="create_location",
        target_type="location",
        target_id=loc.id,
        campus_id=campus_id,
        details={"name": loc.name},
    )
    db.commit()
    db.refresh(loc)
    return _location_to_out(loc)


@router.patch("/campuses/{campus_id}/locations/{location_id}", response_model=LocationOut)
def admin_update_location(
    campus_id: str,
    location_id: str,
    body: LocationUpdate,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    loc = db.scalar(
        select(Location).where(Location.id == location_id, Location.campus_id == campus_id)
    )
    if loc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Location not found on this campus.",
        )

    changes = body.model_dump(exclude_unset=True)
    if "aliases" in changes:
        loc.aliases_json = changes.pop("aliases") or []
    for k, v in changes.items():
        setattr(loc, k, v)
    _log_audit(
        db,
        actor=admin.username,
        action="update_location",
        target_type="location",
        target_id=loc.id,
        campus_id=campus_id,
        details={"updated_fields": list(body.model_dump(exclude_unset=True).keys())},
    )
    db.commit()
    db.refresh(loc)
    return _location_to_out(loc)


@router.delete("/campuses/{campus_id}/locations/{location_id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_delete_location(
    campus_id: str,
    location_id: str,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    loc = db.scalar(
        select(Location).where(Location.id == location_id, Location.campus_id == campus_id)
    )
    if loc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Location not found on this campus.",
        )
    name = loc.name
    db.delete(loc)
    _log_audit(
        db,
        actor=admin.username,
        action="delete_location",
        target_type="location",
        target_id=location_id,
        campus_id=campus_id,
        details={"name": name},
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# Map & Data Import (Preview -> Validate -> Publish)
# ---------------------------------------------------------------------------


@router.post("/campuses/{campus_id}/imports/preview", response_model=ImportJobOut)
async def preview_campus_import(
    campus_id: str,
    file: UploadFile = File(...),
    format: str = Form(...),
    source: Optional[str] = Form(default=None),
    license: Optional[str] = Form(default=None),
    data_status: str = Form(default="unverified"),
    field_mapping_json: Optional[str] = Form(default=None),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    campus = db.scalar(select(Campus).where(Campus.id == campus_id))
    if campus is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campus not found.")

    settings = get_settings()
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(raw_bytes) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed upload size of {settings.max_upload_bytes // (1024 * 1024)} MB.",
        )

    mapping: dict[str, str] = {}
    if field_mapping_json:
        try:
            parsed_map = json.loads(field_mapping_json)
            if isinstance(parsed_map, dict):
                mapping = {str(k): str(v) for k, v in parsed_map.items() if v}
        except json.JSONDecodeError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid field_mapping_json: {exc}",
            ) from exc

    existing_loc_ids = set(
        db.scalars(
            select(Location.external_id).where(
                Location.campus_id == campus_id,
                Location.external_id.is_not(None),
            )
        )
    )
    existing_node_ids = set(
        db.scalars(select(RouteNode.external_id).where(RouteNode.campus_id == campus_id))
    )

    try:
        parsed = parse_import_payload(
            filename=file.filename or "upload",
            raw_bytes=raw_bytes,
            fmt=format,
            default_source=source,
            default_license=license,
            default_data_status=data_status,
            field_mapping=mapping,
            existing_location_ext_ids=existing_loc_ids,
            existing_node_ext_ids=existing_node_ids,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    job = ImportJob(
        campus_id=campus_id,
        filename=file.filename or "upload",
        format=format.strip().lower(),
        source=source,
        license=license,
        data_status=data_status,
        status="preview",
        field_mapping_json=mapping or None,
        summary_json=parsed["summary"],
        errors_json=parsed["errors"],
        preview_payload_json=parsed["payload"],
        created_by=admin.username,
    )
    db.add(job)
    db.flush()
    _log_audit(
        db,
        actor=admin.username,
        action="preview_import",
        target_type="import_job",
        target_id=job.id,
        campus_id=campus_id,
        details={"filename": job.filename, "format": job.format, "summary": parsed["summary"]},
    )
    db.commit()
    db.refresh(job)
    return _import_job_to_out(job)


@router.post("/campuses/{campus_id}/imports/{job_id}/publish", response_model=ImportJobOut)
def publish_campus_import(
    campus_id: str,
    job_id: str,
    allow_partial: bool = Query(default=False),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    campus = db.scalar(select(Campus).where(Campus.id == campus_id))
    if campus is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campus not found.")

    job = db.scalar(
        select(ImportJob).where(ImportJob.id == job_id, ImportJob.campus_id == campus_id)
    )
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Import job not found on this campus.",
        )
    if job.status == "published":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This import job has already been published.",
        )

    errors = [e for e in (job.errors_json or []) if e.get("severity") == "error"]
    if errors and not allow_partial:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Import has {len(errors)} validation error(s). Fix the source file or "
                "explicitly confirm publishing valid records only (allow_partial=true)."
            ),
        )

    payload = job.preview_payload_json or {}
    locs = payload.get("locations") or []
    nodes = payload.get("nodes") or []
    edges = payload.get("edges") or []
    layers = payload.get("layers") or []

    if not locs and not nodes and not edges and not layers:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Import contains zero valid records to publish.",
        )

    # Upsert Locations scoped strictly to campus_id
    for item in locs:
        ext_id = item.get("external_id")
        existing_loc = None
        if ext_id:
            existing_loc = db.scalar(
                select(Location).where(
                    Location.campus_id == campus_id,
                    Location.external_id == ext_id,
                )
            )
        if existing_loc is not None:
            existing_loc.name = item["name"]
            existing_loc.aliases_json = item.get("aliases") or []
            existing_loc.category = item.get("category") or "general"
            existing_loc.description = item.get("description")
            existing_loc.latitude = item["latitude"]
            existing_loc.longitude = item["longitude"]
            existing_loc.geometry_json = item.get("geometry_json")
            existing_loc.building = item.get("building")
            existing_loc.floor = item.get("floor")
            existing_loc.room = item.get("room")
            existing_loc.opening_hours = item.get("opening_hours")
            existing_loc.wheelchair_accessible = item.get("wheelchair_accessible")
            existing_loc.accessibility_notes = item.get("accessibility_notes")
            existing_loc.status = item.get("status") or "active"
            existing_loc.source = item.get("source")
            existing_loc.license = item.get("license")
            existing_loc.data_status = item.get("data_status") or job.data_status
            existing_loc.is_popular = bool(item.get("is_popular", False))
        else:
            db.add(
                Location(
                    campus_id=campus_id,
                    external_id=ext_id,
                    name=item["name"],
                    aliases_json=item.get("aliases") or [],
                    category=item.get("category") or "general",
                    description=item.get("description"),
                    latitude=item["latitude"],
                    longitude=item["longitude"],
                    geometry_json=item.get("geometry_json"),
                    building=item.get("building"),
                    floor=item.get("floor"),
                    room=item.get("room"),
                    opening_hours=item.get("opening_hours"),
                    wheelchair_accessible=item.get("wheelchair_accessible"),
                    accessibility_notes=item.get("accessibility_notes"),
                    status=item.get("status") or "active",
                    source=item.get("source"),
                    license=item.get("license"),
                    data_status=item.get("data_status") or job.data_status,
                    is_popular=bool(item.get("is_popular", False)),
                )
            )

    # Upsert RouteNodes
    node_map: dict[str, RouteNode] = {
        n.external_id: n
        for n in db.scalars(select(RouteNode).where(RouteNode.campus_id == campus_id))
    }
    for n_item in nodes:
        ext_id = n_item["external_id"]
        existing_n = node_map.get(ext_id)
        if existing_n is not None:
            existing_n.latitude = n_item["latitude"]
            existing_n.longitude = n_item["longitude"]
            existing_n.floor = n_item.get("floor")
            existing_n.building = n_item.get("building")
            existing_n.label = n_item.get("label")
            existing_n.wheelchair_accessible = n_item.get("wheelchair_accessible")
            existing_n.source = n_item.get("source")
            existing_n.data_status = n_item.get("data_status") or job.data_status
        else:
            node = RouteNode(
                campus_id=campus_id,
                external_id=ext_id,
                latitude=n_item["latitude"],
                longitude=n_item["longitude"],
                floor=n_item.get("floor"),
                building=n_item.get("building"),
                label=n_item.get("label"),
                wheelchair_accessible=n_item.get("wheelchair_accessible"),
                source=n_item.get("source"),
                data_status=n_item.get("data_status") or job.data_status,
            )
            db.add(node)
            db.flush()
            node_map[ext_id] = node

    # Upsert RouteEdges
    for e_item in edges:
        u = node_map.get(e_item["from_node_external_id"])
        v = node_map.get(e_item["to_node_external_id"])
        if u is None or v is None:
            continue
        existing_e = db.scalar(
            select(RouteEdge).where(
                RouteEdge.campus_id == campus_id,
                RouteEdge.external_id == e_item["external_id"],
            )
        )
        if existing_e is not None:
            existing_e.from_node_id = u.id
            existing_e.to_node_id = v.id
            existing_e.distance_meters = e_item["distance_meters"]
            existing_e.bidirectional = bool(e_item.get("bidirectional", True))
            existing_e.wheelchair_accessible = e_item.get("wheelchair_accessible")
            existing_e.surface_type = e_item.get("surface_type")
            existing_e.instruction_hint = e_item.get("instruction_hint")
            existing_e.geometry_json = e_item.get("geometry_json")
            existing_e.source = e_item.get("source")
            existing_e.license = e_item.get("license")
            existing_e.data_status = e_item.get("data_status") or job.data_status
        else:
            db.add(
                RouteEdge(
                    campus_id=campus_id,
                    external_id=e_item["external_id"],
                    from_node_id=u.id,
                    to_node_id=v.id,
                    distance_meters=e_item["distance_meters"],
                    bidirectional=bool(e_item.get("bidirectional", True)),
                    wheelchair_accessible=e_item.get("wheelchair_accessible"),
                    surface_type=e_item.get("surface_type"),
                    instruction_hint=e_item.get("instruction_hint"),
                    geometry_json=e_item.get("geometry_json"),
                    source=e_item.get("source"),
                    license=e_item.get("license"),
                    data_status=e_item.get("data_status") or job.data_status,
                )
            )

    # Add MapLayers
    for layer_item in layers:
        db.add(
            MapLayer(
                campus_id=campus_id,
                name=layer_item["name"],
                layer_type=layer_item.get("layer_type") or "geojson_overlay",
                geojson_json=layer_item.get("geojson_json"),
                source=layer_item.get("source") or job.source,
                license=layer_item.get("license") or job.license,
                data_status=layer_item.get("data_status") or job.data_status,
                visible_by_default=bool(layer_item.get("visible_by_default", True)),
            )
        )

    # If campus center was not set yet, compute centroid from imported points
    if (campus.center_lat is None or campus.center_lng is None) and (locs or nodes):
        pts = [(x["latitude"], x["longitude"]) for x in locs] or [
            (n["latitude"], n["longitude"]) for n in nodes
        ]
        campus.center_lat = sum(p[0] for p in pts) / len(pts)
        campus.center_lng = sum(p[1] for p in pts) / len(pts)

    if job.source and not campus.source:
        campus.source = job.source
    if job.license and not campus.license:
        campus.license = job.license
    if campus.data_status == "unverified" and job.data_status:
        campus.data_status = job.data_status

    job.status = "published"
    job.published_at = datetime.now(timezone.utc)
    _log_audit(
        db,
        actor=admin.username,
        action="publish_import",
        target_type="import_job",
        target_id=job.id,
        campus_id=campus_id,
        details={
            "filename": job.filename,
            "published_locations": len(locs),
            "published_nodes": len(nodes),
            "published_edges": len(edges),
            "published_layers": len(layers),
        },
    )
    db.commit()
    db.refresh(job)
    return _import_job_to_out(job)


@router.get("/campuses/{campus_id}/imports", response_model=list[ImportJobOut])
def list_campus_imports(
    campus_id: str,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    campus = db.scalar(select(Campus).where(Campus.id == campus_id))
    if campus is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campus not found.")
    jobs = list(
        db.scalars(
            select(ImportJob)
            .where(ImportJob.campus_id == campus_id)
            .order_by(ImportJob.created_at.desc())
        )
    )
    return [_import_job_to_out(j) for j in jobs]


@router.get("/audit-logs", response_model=list[AuditLogOut])
def list_audit_logs(
    campus_id: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    stmt = select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
    if campus_id:
        stmt = (
            select(AuditLog)
            .where(AuditLog.campus_id == campus_id)
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
        )
    return [AuditLogOut.model_validate(a) for a in db.scalars(stmt)]
