from __future__ import annotations

import csv
import io
import json
import math
import re
import xml.etree.ElementTree as ET
from typing import Any, Optional

from ..seed import haversine_meters

VALID_DATA_STATUSES = {"verified", "approximate", "unverified", "mock"}
VALID_LOCATION_STATUSES = {"active", "temporarily_closed", "permanently_closed"}

UNSUPPORTED_IMAGE_EXTENSIONS = {".pdf", ".svg", ".png", ".jpg", ".jpeg", ".webp", ".gif"}


def normalize_id(raw: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", raw.strip().lower()).strip("-")
    return cleaned[:110]


def normalize_category(raw: Optional[str]) -> str:
    if not raw or not raw.strip():
        return "general"
    return re.sub(r"[^a-z0-9_]+", "_", raw.strip().lower().replace("-", "_").replace(" ", "_")).strip("_") or "general"


def parse_bool_optional(val: Any) -> Optional[bool]:
    if val is None or val == "":
        return None
    if isinstance(val, bool):
        return val
    s = str(val).strip().lower()
    if s in {"true", "yes", "y", "1"}:
        return True
    if s in {"false", "no", "n", "0"}:
        return False
    return None


def parse_aliases(val: Any) -> list[str]:
    if val is None or val == "":
        return []
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    return [part.strip() for part in re.split(r"[;|,]", str(val)) if part.strip()]


def validate_lat_lng(lat: Any, lng: Any) -> tuple[Optional[float], Optional[float], Optional[str]]:
    try:
        lat_f = float(lat)
        lng_f = float(lng)
    except (TypeError, ValueError):
        return None, None, "Latitude and longitude must be valid numbers."
    if not (math.isfinite(lat_f) and math.isfinite(lng_f)):
        return None, None, "Latitude and longitude must be finite numbers."
    if lat_f < -90.0 or lat_f > 90.0:
        return None, None, f"Latitude {lat_f} is out of valid WGS 84 range [-90, 90]."
    if lng_f < -180.0 or lng_f > 180.0:
        return None, None, f"Longitude {lng_f} is out of valid WGS 84 range [-180, 180]."
    return lat_f, lng_f, None


def _coord_node_id(lat: float, lng: float) -> str:
    return f"geo_{lat:.6f}_{lng:.6f}".replace(".", "_").replace("-", "m")


def parse_import_payload(
    *,
    filename: str,
    raw_bytes: bytes,
    fmt: str,
    default_source: Optional[str],
    default_license: Optional[str],
    default_data_status: str,
    field_mapping: Optional[dict[str, str]] = None,
    existing_location_ext_ids: Optional[set[str]] = None,
    existing_node_ext_ids: Optional[set[str]] = None,
) -> dict[str, Any]:
    """Parse and validate CSV, GeoJSON, Route Network JSON, or KML without modifying DB."""
    lower_name = filename.lower()
    for ext in UNSUPPORTED_IMAGE_EXTENSIONS:
        if lower_name.endswith(ext):
            raise ValueError(
                f"Files of type '{ext}' cannot be imported automatically. PDF, SVG, and image maps "
                "are not georeferenced or routable. Please georeference and digitize features into "
                "GeoJSON, CSV, KML, or Route Network JSON before uploading."
            )

    if default_data_status not in VALID_DATA_STATUSES:
        default_data_status = "unverified"

    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("Uploaded file must be UTF-8 encoded text.") from exc

    fmt_clean = fmt.strip().lower()
    if fmt_clean == "csv":
        return _parse_csv(
            text=text,
            default_source=default_source,
            default_license=default_license,
            default_data_status=default_data_status,
            field_mapping=field_mapping or {},
            existing_location_ext_ids=existing_location_ext_ids or set(),
        )
    if fmt_clean == "geojson":
        return _parse_geojson(
            text=text,
            default_source=default_source,
            default_license=default_license,
            default_data_status=default_data_status,
            existing_location_ext_ids=existing_location_ext_ids or set(),
        )
    if fmt_clean == "route_network":
        return _parse_route_network(
            text=text,
            default_source=default_source,
            default_license=default_license,
            default_data_status=default_data_status,
            existing_node_ext_ids=existing_node_ext_ids or set(),
        )
    if fmt_clean == "kml":
        return _parse_kml(
            text=text,
            default_source=default_source,
            default_license=default_license,
            default_data_status=default_data_status,
        )

    raise ValueError(
        f"Unsupported import format '{fmt}'. Supported formats: csv, geojson, route_network, kml."
    )


def _parse_csv(
    *,
    text: str,
    default_source: Optional[str],
    default_license: Optional[str],
    default_data_status: str,
    field_mapping: dict[str, str],
    existing_location_ext_ids: set[str],
) -> dict[str, Any]:
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("CSV file is empty or missing a header row.")

    headers = [h.strip() for h in reader.fieldnames if h is not None]

    def col(row: dict[str, Any], target_field: str) -> Any:
        mapped_col = field_mapping.get(target_field) or target_field
        if mapped_col in row:
            return row[mapped_col]
        # case-insensitive fallback
        for k, v in row.items():
            if k and k.strip().lower() == mapped_col.lower():
                return v
        return None

    locations: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    categories: set[str] = set()
    total_rows = 0
    duplicate_count = 0
    invalid_count = 0

    for row_idx, raw_row in enumerate(reader, start=2):
        total_rows += 1
        row_label = f"Row {row_idx}"

        raw_id = col(raw_row, "id")
        raw_name = col(raw_row, "name")
        raw_lat = col(raw_row, "latitude")
        raw_lng = col(raw_row, "longitude")

        if not raw_name or not str(raw_name).strip():
            invalid_count += 1
            errors.append(
                {
                    "row_or_feature": row_label,
                    "field": "name",
                    "message": "Missing required 'name' value.",
                    "severity": "error",
                }
            )
            continue

        if not raw_id or not str(raw_id).strip():
            invalid_count += 1
            errors.append(
                {
                    "row_or_feature": row_label,
                    "field": "id",
                    "message": "Missing required 'id' value for stable campus-scoped identification.",
                    "severity": "error",
                }
            )
            continue

        ext_id = normalize_id(str(raw_id))
        if not ext_id:
            invalid_count += 1
            errors.append(
                {
                    "row_or_feature": row_label,
                    "field": "id",
                    "message": f"Invalid id '{raw_id}'; must contain alphanumeric characters.",
                    "severity": "error",
                }
            )
            continue

        if ext_id in seen_ids:
            duplicate_count += 1
            invalid_count += 1
            errors.append(
                {
                    "row_or_feature": row_label,
                    "field": "id",
                    "message": f"Duplicate id '{ext_id}' within uploaded CSV file.",
                    "severity": "error",
                }
            )
            continue
        seen_ids.add(ext_id)

        if ext_id in existing_location_ext_ids:
            errors.append(
                {
                    "row_or_feature": row_label,
                    "field": "id",
                    "message": f"Location id '{ext_id}' already exists on this campus and will be updated on publish.",
                    "severity": "warning",
                }
            )

        lat, lng, coord_err = validate_lat_lng(raw_lat, raw_lng)
        if coord_err or lat is None or lng is None:
            invalid_count += 1
            errors.append(
                {
                    "row_or_feature": row_label,
                    "field": "latitude/longitude",
                    "message": coord_err or "Invalid coordinates.",
                    "severity": "error",
                }
            )
            continue

        category = normalize_category(col(raw_row, "category"))
        categories.add(category)

        raw_status = str(col(raw_row, "status") or "active").strip().lower()
        if raw_status not in VALID_LOCATION_STATUSES:
            errors.append(
                {
                    "row_or_feature": row_label,
                    "field": "status",
                    "message": f"Unknown status '{raw_status}'; defaulted to 'active'.",
                    "severity": "warning",
                }
            )
            raw_status = "active"

        row_data_status = str(col(raw_row, "data_status") or default_data_status).strip().lower()
        if row_data_status not in VALID_DATA_STATUSES:
            row_data_status = default_data_status

        raw_access = col(raw_row, "wheelchair_accessible")
        accessible = parse_bool_optional(raw_access)

        locations.append(
            {
                "external_id": ext_id,
                "name": str(raw_name).strip(),
                "aliases": parse_aliases(col(raw_row, "aliases")),
                "category": category,
                "description": (str(col(raw_row, "description") or "").strip() or None),
                "latitude": lat,
                "longitude": lng,
                "building": (str(col(raw_row, "building") or "").strip() or None),
                "floor": (str(col(raw_row, "floor") or "").strip() or None),
                "room": (str(col(raw_row, "room") or "").strip() or None),
                "opening_hours": (str(col(raw_row, "opening_hours") or "").strip() or None),
                "wheelchair_accessible": accessible,
                "accessibility_notes": (
                    str(col(raw_row, "accessibility_notes") or "").strip() or None
                ),
                "status": raw_status,
                "source": (str(col(raw_row, "source") or default_source or "").strip() or None),
                "license": (str(col(raw_row, "license") or default_license or "").strip() or None),
                "data_status": row_data_status,
                "is_popular": bool(parse_bool_optional(col(raw_row, "is_popular")) or False),
            }
        )

    return {
        "summary": {
            "total_records": total_rows,
            "valid_locations": len(locations),
            "valid_nodes": 0,
            "valid_edges": 0,
            "valid_layers": 0,
            "skipped_or_invalid": invalid_count,
            "duplicate_ids": duplicate_count,
            "detected_categories": sorted(categories),
            "detected_headers": headers,
            "crs_note": "WGS 84 (EPSG:4326) latitude/longitude",
        },
        "errors": errors,
        "payload": {
            "locations": locations,
            "nodes": [],
            "edges": [],
            "layers": [],
        },
    }


def _parse_geojson(
    *,
    text: str,
    default_source: Optional[str],
    default_license: Optional[str],
    default_data_status: str,
    existing_location_ext_ids: set[str],
) -> dict[str, Any]:
    try:
        doc = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid GeoJSON JSON syntax: {exc}") from exc

    if not isinstance(doc, dict):
        raise ValueError("GeoJSON root must be a JSON object.")

    doc_type = doc.get("type")
    if doc_type == "Feature":
        features = [doc]
    elif doc_type == "FeatureCollection":
        features = doc.get("features")
        if not isinstance(features, list):
            raise ValueError("GeoJSON FeatureCollection must contain a 'features' array.")
    else:
        raise ValueError("GeoJSON must be a FeatureCollection or Feature.")

    locations: list[dict[str, Any]] = []
    nodes_map: dict[str, dict[str, Any]] = {}
    edges: list[dict[str, Any]] = []
    overlay_features: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    seen_loc_ids: set[str] = set()
    categories: set[str] = set()
    duplicate_count = 0
    invalid_count = 0

    for idx, feat in enumerate(features, start=1):
        label = f"Feature #{idx}"
        if not isinstance(feat, dict) or feat.get("type") != "Feature":
            invalid_count += 1
            errors.append(
                {
                    "row_or_feature": label,
                    "field": "type",
                    "message": "Item is not a valid GeoJSON Feature object.",
                    "severity": "error",
                }
            )
            continue

        props = feat.get("properties") or {}
        if not isinstance(props, dict):
            props = {}
        geom = feat.get("geometry")
        if not isinstance(geom, dict) or not geom.get("type"):
            invalid_count += 1
            errors.append(
                {
                    "row_or_feature": label,
                    "field": "geometry",
                    "message": "Missing geometry object.",
                    "severity": "error",
                }
            )
            continue

        gtype = geom.get("type")
        coords = geom.get("coordinates")

        if gtype == "Point":
            if not isinstance(coords, list) or len(coords) < 2:
                invalid_count += 1
                errors.append(
                    {
                        "row_or_feature": label,
                        "field": "geometry.coordinates",
                        "message": "Point coordinates must be [longitude, latitude].",
                        "severity": "error",
                    }
                )
                continue
            lng, lat, err = validate_lat_lng(coords[1], coords[0])
            if err or lat is None or lng is None:
                invalid_count += 1
                errors.append(
                    {
                        "row_or_feature": label,
                        "field": "geometry.coordinates",
                        "message": f"{err} (Remember GeoJSON order is [longitude, latitude]).",
                        "severity": "error",
                    }
                )
                continue

            name = str(props.get("name") or props.get("title") or "").strip()
            if not name:
                invalid_count += 1
                errors.append(
                    {
                        "row_or_feature": label,
                        "field": "properties.name",
                        "message": "Point feature is missing required properties.name.",
                        "severity": "error",
                    }
                )
                continue

            raw_id = feat.get("id") or props.get("id") or f"geo-loc-{idx}-{name}"
            ext_id = normalize_id(str(raw_id))
            if ext_id in seen_loc_ids:
                duplicate_count += 1
                invalid_count += 1
                errors.append(
                    {
                        "row_or_feature": label,
                        "field": "id",
                        "message": f"Duplicate location id '{ext_id}' in GeoJSON.",
                        "severity": "error",
                    }
                )
                continue
            seen_loc_ids.add(ext_id)

            if ext_id in existing_location_ext_ids:
                errors.append(
                    {
                        "row_or_feature": label,
                        "field": "id",
                        "message": f"Location id '{ext_id}' exists and will be updated on publish.",
                        "severity": "warning",
                    }
                )

            cat = normalize_category(props.get("category"))
            categories.add(cat)
            status_val = str(props.get("status") or "active").strip().lower()
            if status_val not in VALID_LOCATION_STATUSES:
                status_val = "active"
            ds_val = str(props.get("data_status") or default_data_status).strip().lower()
            if ds_val not in VALID_DATA_STATUSES:
                ds_val = default_data_status

            locations.append(
                {
                    "external_id": ext_id,
                    "name": name,
                    "aliases": parse_aliases(props.get("aliases")),
                    "category": cat,
                    "description": (str(props.get("description") or "").strip() or None),
                    "latitude": lat,
                    "longitude": lng,
                    "geometry_json": geom,
                    "building": (str(props.get("building") or "").strip() or None),
                    "floor": (str(props.get("floor") or "").strip() or None),
                    "room": (str(props.get("room") or "").strip() or None),
                    "opening_hours": (str(props.get("opening_hours") or "").strip() or None),
                    "wheelchair_accessible": parse_bool_optional(props.get("wheelchair_accessible")),
                    "accessibility_notes": (
                        str(props.get("accessibility_notes") or "").strip() or None
                    ),
                    "status": status_val,
                    "source": (str(props.get("source") or default_source or "").strip() or None),
                    "license": (str(props.get("license") or default_license or "").strip() or None),
                    "data_status": ds_val,
                    "is_popular": bool(parse_bool_optional(props.get("is_popular")) or False),
                }
            )

        elif gtype in {"LineString", "MultiLineString"}:
            lines = [coords] if gtype == "LineString" else (coords or [])
            if not isinstance(lines, list) or not lines:
                invalid_count += 1
                errors.append(
                    {
                        "row_or_feature": label,
                        "field": "geometry.coordinates",
                        "message": f"{gtype} has empty coordinates.",
                        "severity": "error",
                    }
                )
                continue

            is_routable = props.get("routable")
            if is_routable is None:
                # Default LineStrings with path metadata or explicit flag to routable
                is_routable = True if (
                    props.get("routable") is not False
                    and (
                        "highway" in props
                        or "path_type" in props
                        or "surface" in props
                        or "surface_type" in props
                        or "wheelchair_accessible" in props
                        or props.get("feature_kind") == "path"
                    )
                ) else False

            line_valid = True
            for part_idx, line in enumerate(lines):
                if not isinstance(line, list) or len(line) < 2:
                    line_valid = False
                    break
                validated_pts: list[tuple[float, float]] = []
                for pt in line:
                    if not isinstance(pt, list) or len(pt) < 2:
                        line_valid = False
                        break
                    lat, lng, err = validate_lat_lng(pt[1], pt[0])
                    if err or lat is None or lng is None:
                        line_valid = False
                        break
                    validated_pts.append((lat, lng))
                if not line_valid:
                    break

                if is_routable:
                    ds_val = str(props.get("data_status") or default_data_status).strip().lower()
                    if ds_val not in VALID_DATA_STATUSES:
                        ds_val = default_data_status
                    src_val = str(props.get("source") or default_source or "").strip() or None
                    lic_val = str(props.get("license") or default_license or "").strip() or None
                    acc = parse_bool_optional(props.get("wheelchair_accessible"))
                    surface = str(props.get("surface_type") or props.get("surface") or "").strip() or None
                    oneway = parse_bool_optional(props.get("oneway"))
                    bidirectional = not bool(oneway) if oneway is not None else bool(
                        props.get("bidirectional", True)
                    )
                    hint = str(props.get("name") or props.get("instruction_hint") or "").strip() or None

                    # Convert LineString vertices into route nodes & edges (start->end per segment)
                    for seg_idx in range(len(validated_pts) - 1):
                        lat1, lng1 = validated_pts[seg_idx]
                        lat2, lng2 = validated_pts[seg_idx + 1]
                        n1_id = _coord_node_id(lat1, lng1)
                        n2_id = _coord_node_id(lat2, lng2)
                        if n1_id == n2_id:
                            continue
                        nodes_map.setdefault(
                            n1_id,
                            {
                                "external_id": n1_id,
                                "latitude": lat1,
                                "longitude": lng1,
                                "label": None,
                                "wheelchair_accessible": acc,
                                "source": src_val,
                                "data_status": ds_val,
                            },
                        )
                        nodes_map.setdefault(
                            n2_id,
                            {
                                "external_id": n2_id,
                                "latitude": lat2,
                                "longitude": lng2,
                                "label": None,
                                "wheelchair_accessible": acc,
                                "source": src_val,
                                "data_status": ds_val,
                            },
                        )
                        edge_ext = normalize_id(
                            f"{feat.get('id') or props.get('id') or f'geo-{idx}'}-p{part_idx}-s{seg_idx}"
                        )
                        edges.append(
                            {
                                "external_id": edge_ext,
                                "from_node_external_id": n1_id,
                                "to_node_external_id": n2_id,
                                "distance_meters": round(
                                    haversine_meters(lat1, lng1, lat2, lng2), 2
                                ),
                                "bidirectional": bidirectional,
                                "wheelchair_accessible": acc,
                                "surface_type": surface,
                                "instruction_hint": hint,
                                "geometry_json": [[lat1, lng1], [lat2, lng2]],
                                "source": src_val,
                                "license": lic_val,
                                "data_status": ds_val,
                            }
                        )

            if not line_valid:
                invalid_count += 1
                errors.append(
                    {
                        "row_or_feature": label,
                        "field": "geometry.coordinates",
                        "message": f"Invalid coordinates inside {gtype}.",
                        "severity": "error",
                    }
                )
                continue

            overlay_features.append(feat)

        elif gtype in {"Polygon", "MultiPolygon"}:
            overlay_features.append(feat)
        else:
            invalid_count += 1
            errors.append(
                {
                    "row_or_feature": label,
                    "field": "geometry.type",
                    "message": f"Unsupported GeoJSON geometry type '{gtype}'.",
                    "severity": "error",
                }
            )

    layers: list[dict[str, Any]] = []
    if overlay_features:
        layers.append(
            {
                "name": str(doc.get("name") or "Imported GeoJSON Overlay"),
                "layer_type": "geojson_overlay",
                "geojson_json": {"type": "FeatureCollection", "features": overlay_features},
                "source": default_source,
                "license": default_license,
                "data_status": default_data_status,
                "visible_by_default": True,
            }
        )

    return {
        "summary": {
            "total_records": len(features),
            "valid_locations": len(locations),
            "valid_nodes": len(nodes_map),
            "valid_edges": len(edges),
            "valid_layers": len(layers),
            "skipped_or_invalid": invalid_count,
            "duplicate_ids": duplicate_count,
            "detected_categories": sorted(categories),
            "detected_headers": ["GeoJSON FeatureCollection"],
            "crs_note": "WGS 84 (EPSG:4326) [longitude, latitude] order",
        },
        "errors": errors,
        "payload": {
            "locations": locations,
            "nodes": list(nodes_map.values()),
            "edges": edges,
            "layers": layers,
        },
    }


def _parse_route_network(
    *,
    text: str,
    default_source: Optional[str],
    default_license: Optional[str],
    default_data_status: str,
    existing_node_ext_ids: set[str],
) -> dict[str, Any]:
    try:
        doc = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid Route Network JSON syntax: {exc}") from exc

    if not isinstance(doc, dict):
        raise ValueError("Route network document must be a JSON object with 'nodes' and 'edges'.")

    raw_nodes = doc.get("nodes")
    raw_edges = doc.get("edges")
    if not isinstance(raw_nodes, list) or not isinstance(raw_edges, list):
        raise ValueError("Route network JSON must contain 'nodes' (array) and 'edges' (array).")

    nodes: list[dict[str, Any]] = []
    node_coords: dict[str, tuple[float, float]] = {}
    edges: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    seen_node_ids: set[str] = set()
    seen_edge_ids: set[str] = set()
    duplicate_count = 0
    invalid_count = 0

    for idx, n in enumerate(raw_nodes, start=1):
        label = f"Node #{idx}"
        if not isinstance(n, dict) or not n.get("id"):
            invalid_count += 1
            errors.append(
                {
                    "row_or_feature": label,
                    "field": "id",
                    "message": "Node missing required 'id'.",
                    "severity": "error",
                }
            )
            continue
        ext_id = normalize_id(str(n["id"]))
        if ext_id in seen_node_ids:
            duplicate_count += 1
            invalid_count += 1
            errors.append(
                {
                    "row_or_feature": label,
                    "field": "id",
                    "message": f"Duplicate node id '{ext_id}'.",
                    "severity": "error",
                }
            )
            continue
        lat, lng, err = validate_lat_lng(n.get("latitude"), n.get("longitude"))
        if err or lat is None or lng is None:
            invalid_count += 1
            errors.append(
                {
                    "row_or_feature": label,
                    "field": "latitude/longitude",
                    "message": err or "Invalid node coordinates.",
                    "severity": "error",
                }
            )
            continue
        seen_node_ids.add(ext_id)
        node_coords[ext_id] = (lat, lng)
        ds_val = str(n.get("data_status") or default_data_status).strip().lower()
        if ds_val not in VALID_DATA_STATUSES:
            ds_val = default_data_status
        nodes.append(
            {
                "external_id": ext_id,
                "latitude": lat,
                "longitude": lng,
                "floor": (str(n.get("floor") or "").strip() or None),
                "building": (str(n.get("building") or "").strip() or None),
                "label": (str(n.get("label") or "").strip() or None),
                "wheelchair_accessible": parse_bool_optional(n.get("wheelchair_accessible")),
                "source": (str(n.get("source") or default_source or "").strip() or None),
                "data_status": ds_val,
            }
        )

    known_nodes = seen_node_ids | existing_node_ext_ids

    for idx, e in enumerate(raw_edges, start=1):
        label = f"Edge #{idx}"
        if not isinstance(e, dict) or not e.get("id"):
            invalid_count += 1
            errors.append(
                {
                    "row_or_feature": label,
                    "field": "id",
                    "message": "Edge missing required 'id'.",
                    "severity": "error",
                }
            )
            continue
        ext_id = normalize_id(str(e["id"]))
        if ext_id in seen_edge_ids:
            duplicate_count += 1
            invalid_count += 1
            errors.append(
                {
                    "row_or_feature": label,
                    "field": "id",
                    "message": f"Duplicate edge id '{ext_id}'.",
                    "severity": "error",
                }
            )
            continue

        from_id = normalize_id(str(e.get("from_node") or ""))
        to_id = normalize_id(str(e.get("to_node") or ""))
        if not from_id or not to_id:
            invalid_count += 1
            errors.append(
                {
                    "row_or_feature": label,
                    "field": "from_node/to_node",
                    "message": "Edge requires both 'from_node' and 'to_node'.",
                    "severity": "error",
                }
            )
            continue
        if from_id not in known_nodes or to_id not in known_nodes:
            invalid_count += 1
            errors.append(
                {
                    "row_or_feature": label,
                    "field": "from_node/to_node",
                    "message": f"Edge references unknown node(s): '{from_id}' -> '{to_id}'.",
                    "severity": "error",
                }
            )
            continue
        if from_id == to_id:
            invalid_count += 1
            errors.append(
                {
                    "row_or_feature": label,
                    "field": "to_node",
                    "message": "Self-loop edges are not allowed.",
                    "severity": "error",
                }
            )
            continue

        dist_val = e.get("distance_meters")
        if dist_val is not None:
            try:
                dist = float(dist_val)
                if not math.isfinite(dist) or dist <= 0:
                    raise ValueError()
            except (TypeError, ValueError):
                invalid_count += 1
                errors.append(
                    {
                        "row_or_feature": label,
                        "field": "distance_meters",
                        "message": "distance_meters must be a positive number.",
                        "severity": "error",
                    }
                )
                continue
        else:
            if from_id in node_coords and to_id in node_coords:
                lat1, lng1 = node_coords[from_id]
                lat2, lng2 = node_coords[to_id]
                dist = round(haversine_meters(lat1, lng1, lat2, lng2), 2)
            else:
                invalid_count += 1
                errors.append(
                    {
                        "row_or_feature": label,
                        "field": "distance_meters",
                        "message": "distance_meters is required when referencing existing campus nodes.",
                        "severity": "error",
                    }
                )
                continue

        seen_edge_ids.add(ext_id)
        geom = e.get("geometry")
        if not geom and from_id in node_coords and to_id in node_coords:
            lat1, lng1 = node_coords[from_id]
            lat2, lng2 = node_coords[to_id]
            geom = [[lat1, lng1], [lat2, lng2]]

        ds_val = str(e.get("data_status") or default_data_status).strip().lower()
        if ds_val not in VALID_DATA_STATUSES:
            ds_val = default_data_status

        edges.append(
            {
                "external_id": ext_id,
                "from_node_external_id": from_id,
                "to_node_external_id": to_id,
                "distance_meters": dist,
                "bidirectional": bool(e.get("bidirectional", True)),
                "wheelchair_accessible": parse_bool_optional(e.get("wheelchair_accessible")),
                "surface_type": (str(e.get("surface_type") or "").strip() or None),
                "instruction_hint": (str(e.get("instruction_hint") or "").strip() or None),
                "geometry_json": geom,
                "source": (str(e.get("source") or default_source or "").strip() or None),
                "license": (str(e.get("license") or default_license or "").strip() or None),
                "data_status": ds_val,
            }
        )

    return {
        "summary": {
            "total_records": len(raw_nodes) + len(raw_edges),
            "valid_locations": 0,
            "valid_nodes": len(nodes),
            "valid_edges": len(edges),
            "valid_layers": 0,
            "skipped_or_invalid": invalid_count,
            "duplicate_ids": duplicate_count,
            "detected_categories": [],
            "detected_headers": ["nodes[]", "edges[]"],
            "crs_note": "WGS 84 (EPSG:4326) route graph",
        },
        "errors": errors,
        "payload": {
            "locations": [],
            "nodes": nodes,
            "edges": edges,
            "layers": [],
        },
    }


def _parse_kml(
    *,
    text: str,
    default_source: Optional[str],
    default_license: Optional[str],
    default_data_status: str,
) -> dict[str, Any]:
    upper = text[:4096].upper()
    if "<!DOCTYPE" in upper or "<!ENTITY" in upper:
        raise ValueError("KML containing DOCTYPE or ENTITY declarations is rejected for security.")

    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError(f"Invalid KML XML syntax: {exc}") from exc

    def tag_name(elem: ET.Element) -> str:
        return elem.tag.split("}", 1)[-1]

    placemarks = [el for el in root.iter() if tag_name(el) == "Placemark"]
    locations: list[dict[str, Any]] = []
    overlay_features: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    categories: set[str] = set()
    invalid_count = 0
    duplicate_count = 0

    for idx, pm in enumerate(placemarks, start=1):
        label = f"Placemark #{idx}"
        name_el = next((c for c in pm if tag_name(c) == "name"), None)
        desc_el = next((c for c in pm if tag_name(c) == "description"), None)
        name = (name_el.text or "").strip() if name_el is not None else ""
        desc = (desc_el.text or "").strip() if desc_el is not None else None

        ext_data: dict[str, str] = {}
        for data_el in pm.iter():
            if tag_name(data_el) == "Data" and data_el.attrib.get("name"):
                val_el = next((c for c in data_el if tag_name(c) == "value"), None)
                if val_el is not None and val_el.text:
                    ext_data[data_el.attrib["name"].strip().lower()] = val_el.text.strip()

        point_el = next((el for el in pm.iter() if tag_name(el) == "Point"), None)
        line_el = next((el for el in pm.iter() if tag_name(el) == "LineString"), None)

        if point_el is not None:
            coord_el = next((c for c in point_el.iter() if tag_name(c) == "coordinates"), None)
            if coord_el is None or not (coord_el.text or "").strip():
                invalid_count += 1
                errors.append(
                    {
                        "row_or_feature": label,
                        "field": "Point.coordinates",
                        "message": "KML Point missing <coordinates>.",
                        "severity": "error",
                    }
                )
                continue
            parts = [p.strip() for p in coord_el.text.strip().split(",")]
            if len(parts) < 2:
                invalid_count += 1
                errors.append(
                    {
                        "row_or_feature": label,
                        "field": "Point.coordinates",
                        "message": "KML coordinates must be 'longitude,latitude[,altitude]'.",
                        "severity": "error",
                    }
                )
                continue
            lat, lng, err = validate_lat_lng(parts[1], parts[0])
            if err or lat is None or lng is None:
                invalid_count += 1
                errors.append(
                    {
                        "row_or_feature": label,
                        "field": "Point.coordinates",
                        "message": err or "Invalid KML coordinates.",
                        "severity": "error",
                    }
                )
                continue
            if not name:
                invalid_count += 1
                errors.append(
                    {
                        "row_or_feature": label,
                        "field": "name",
                        "message": "KML Point Placemark requires a <name>.",
                        "severity": "error",
                    }
                )
                continue
            ext_id = normalize_id(ext_data.get("id") or f"kml-{idx}-{name}")
            if ext_id in seen_ids:
                duplicate_count += 1
                invalid_count += 1
                errors.append(
                    {
                        "row_or_feature": label,
                        "field": "id",
                        "message": f"Duplicate KML id '{ext_id}'.",
                        "severity": "error",
                    }
                )
                continue
            seen_ids.add(ext_id)
            cat = normalize_category(ext_data.get("category"))
            categories.add(cat)
            locations.append(
                {
                    "external_id": ext_id,
                    "name": name,
                    "aliases": parse_aliases(ext_data.get("aliases")),
                    "category": cat,
                    "description": desc,
                    "latitude": lat,
                    "longitude": lng,
                    "building": ext_data.get("building"),
                    "floor": ext_data.get("floor"),
                    "room": ext_data.get("room"),
                    "opening_hours": ext_data.get("opening_hours"),
                    "wheelchair_accessible": parse_bool_optional(
                        ext_data.get("wheelchair_accessible")
                    ),
                    "accessibility_notes": ext_data.get("accessibility_notes"),
                    "status": "active",
                    "source": default_source,
                    "license": default_license,
                    "data_status": default_data_status,
                    "is_popular": False,
                }
            )
        elif line_el is not None:
            coord_el = next((c for c in line_el.iter() if tag_name(c) == "coordinates"), None)
            if coord_el is None or not (coord_el.text or "").strip():
                invalid_count += 1
                errors.append(
                    {
                        "row_or_feature": label,
                        "field": "LineString.coordinates",
                        "message": "KML LineString missing <coordinates>.",
                        "severity": "error",
                    }
                )
                continue
            line_coords: list[list[float]] = []
            bad = False
            for token in coord_el.text.strip().split():
                parts = token.split(",")
                if len(parts) < 2:
                    bad = True
                    break
                lat, lng, err = validate_lat_lng(parts[1], parts[0])
                if err or lat is None or lng is None:
                    bad = True
                    break
                line_coords.append([lng, lat])
            if bad or len(line_coords) < 2:
                invalid_count += 1
                errors.append(
                    {
                        "row_or_feature": label,
                        "field": "LineString.coordinates",
                        "message": "Invalid KML LineString coordinates.",
                        "severity": "error",
                    }
                )
                continue
            overlay_features.append(
                {
                    "type": "Feature",
                    "properties": {"name": name or f"KML Path #{idx}", "description": desc},
                    "geometry": {"type": "LineString", "coordinates": line_coords},
                }
            )
        else:
            invalid_count += 1
            errors.append(
                {
                    "row_or_feature": label,
                    "field": "geometry",
                    "message": "Placemark contains neither Point nor LineString geometry.",
                    "severity": "error",
                }
            )

    layers: list[dict[str, Any]] = []
    if overlay_features:
        layers.append(
            {
                "name": "Imported KML Paths",
                "layer_type": "geojson_overlay",
                "geojson_json": {"type": "FeatureCollection", "features": overlay_features},
                "source": default_source,
                "license": default_license,
                "data_status": default_data_status,
                "visible_by_default": True,
            }
        )

    return {
        "summary": {
            "total_records": len(placemarks),
            "valid_locations": len(locations),
            "valid_nodes": 0,
            "valid_edges": 0,
            "valid_layers": len(layers),
            "skipped_or_invalid": invalid_count,
            "duplicate_ids": duplicate_count,
            "detected_categories": sorted(categories),
            "detected_headers": ["KML Placemarks"],
            "crs_note": "WGS 84 (EPSG:4326) KML longitude,latitude",
        },
        "errors": errors,
        "payload": {
            "locations": locations,
            "nodes": [],
            "edges": [],
            "layers": layers,
        },
    }
