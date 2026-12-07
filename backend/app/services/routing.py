from __future__ import annotations

import heapq
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import Location, RouteEdge, RouteNode
from ..schemas import RouteEndpointOut, RouteRequest, RouteResponse, RouteStepOut
from ..seed import haversine_meters


def _nearest_node(
    lat: float,
    lng: float,
    nodes: list[RouteNode],
    accessible_only: bool,
) -> tuple[Optional[RouteNode], float]:
    best_node: Optional[RouteNode] = None
    best_dist = float("inf")
    for node in nodes:
        if accessible_only and node.wheelchair_accessible is False:
            continue
        d = haversine_meters(lat, lng, node.latitude, node.longitude)
        if d < best_dist:
            best_dist = d
            best_node = node
    return best_node, best_dist


def _combine_data_status(statuses: list[str]) -> str:
    if not statuses:
        return "unverified"
    rank = {"mock": 0, "unverified": 1, "approximate": 2, "verified": 3}
    lowest = min(statuses, key=lambda s: rank.get(s, 1))
    return lowest


def compute_campus_route(
    db: Session,
    campus_id: str,
    req: RouteRequest,
) -> RouteResponse:
    settings = get_settings()
    walking_speed = settings.walking_speed_mps
    snap_limit = settings.gps_snap_max_meters

    # Load campus-scoped graph strictly for campus_id
    nodes = list(db.scalars(select(RouteNode).where(RouteNode.campus_id == campus_id)))
    edges = list(db.scalars(select(RouteEdge).where(RouteEdge.campus_id == campus_id)))

    if not nodes or not edges:
        return RouteResponse(
            campus_id=campus_id,
            status="no_route_network",
            message=(
                "No walkable route network has been published for this campus yet. "
                "You can still view the destination on the campus map, or ask a campus "
                "administrator to import a GeoJSON path layer or Route Network JSON."
            ),
            accessible_only=req.accessible_only,
            walking_speed_mps=walking_speed,
        )

    # Resolve start & end coordinates strictly within this campus
    start_lat: Optional[float] = None
    start_lng: Optional[float] = None
    start_label = "Selected Start Point"
    start_loc_id: Optional[str] = None

    if req.start_location_id:
        loc = db.scalar(
            select(Location).where(
                Location.id == req.start_location_id,
                Location.campus_id == campus_id,
            )
        )
        if loc is None:
            return RouteResponse(
                campus_id=campus_id,
                status="invalid_request",
                message="Start location was not found on the selected campus.",
                accessible_only=req.accessible_only,
                walking_speed_mps=walking_speed,
            )
        start_lat, start_lng = loc.latitude, loc.longitude
        start_label = loc.name
        start_loc_id = loc.id
    elif req.start_coords is not None:
        start_lat = req.start_coords.latitude
        start_lng = req.start_coords.longitude
        start_label = "Your Current Coordinates"
    else:
        return RouteResponse(
            campus_id=campus_id,
            status="invalid_request",
            message="Please choose a start location or provide coordinates.",
            accessible_only=req.accessible_only,
            walking_speed_mps=walking_speed,
        )

    end_lat: Optional[float] = None
    end_lng: Optional[float] = None
    end_label = "Selected Destination"
    end_loc_id: Optional[str] = None

    if req.end_location_id:
        loc = db.scalar(
            select(Location).where(
                Location.id == req.end_location_id,
                Location.campus_id == campus_id,
            )
        )
        if loc is None:
            return RouteResponse(
                campus_id=campus_id,
                status="invalid_request",
                message="Destination location was not found on the selected campus.",
                accessible_only=req.accessible_only,
                walking_speed_mps=walking_speed,
            )
        end_lat, end_lng = loc.latitude, loc.longitude
        end_label = loc.name
        end_loc_id = loc.id
    elif req.end_coords is not None:
        end_lat = req.end_coords.latitude
        end_lng = req.end_coords.longitude
        end_label = "Destination Coordinates"
    else:
        return RouteResponse(
            campus_id=campus_id,
            status="invalid_request",
            message="Please choose a destination location or provide coordinates.",
            accessible_only=req.accessible_only,
            walking_speed_mps=walking_speed,
        )

    start_node, start_snap_dist = _nearest_node(start_lat, start_lng, nodes, req.accessible_only)
    end_node, end_snap_dist = _nearest_node(end_lat, end_lng, nodes, req.accessible_only)

    if start_node is None or start_snap_dist > snap_limit:
        dist_msg = (
            f"{round(start_snap_dist)} m" if start_node is not None else "no routable nodes"
        )
        return RouteResponse(
            campus_id=campus_id,
            status="snap_out_of_range",
            message=(
                f"Start point '{start_label}' is outside the maximum snap distance "
                f"({int(snap_limit)} m; nearest path node is {dist_msg} away). "
                "Please select a known campus start location instead."
            ),
            accessible_only=req.accessible_only,
            walking_speed_mps=walking_speed,
        )

    if end_node is None or end_snap_dist > snap_limit:
        dist_msg = f"{round(end_snap_dist)} m" if end_node is not None else "no routable nodes"
        return RouteResponse(
            campus_id=campus_id,
            status="snap_out_of_range",
            message=(
                f"Destination '{end_label}' is outside the maximum snap distance "
                f"({int(snap_limit)} m; nearest path node is {dist_msg} away)."
            ),
            accessible_only=req.accessible_only,
            walking_speed_mps=walking_speed,
        )

    node_by_id = {n.id: n for n in nodes}

    # Build adjacency list
    adj: dict[str, list[tuple[str, RouteEdge, bool]]] = {n.id: [] for n in nodes}
    for edge in edges:
        if req.accessible_only and edge.wheelchair_accessible is False:
            continue
        if edge.from_node_id in adj and edge.to_node_id in adj:
            adj[edge.from_node_id].append((edge.to_node_id, edge, False))
            if edge.bidirectional:
                adj[edge.to_node_id].append((edge.from_node_id, edge, True))

    # Dijkstra shortest path
    dist_map: dict[str, float] = {start_node.id: 0.0}
    prev_map: dict[str, tuple[str, RouteEdge, bool]] = {}
    pq: list[tuple[float, str]] = [(0.0, start_node.id)]

    while pq:
        cur_dist, cur_id = heapq.heappop(pq)
        if cur_id == end_node.id:
            break
        if cur_dist > dist_map.get(cur_id, float("inf")):
            continue
        for nxt_id, edge, reversed_dir in adj.get(cur_id, []):
            cand = cur_dist + edge.distance_meters
            if cand < dist_map.get(nxt_id, float("inf")):
                dist_map[nxt_id] = cand
                prev_map[nxt_id] = (cur_id, edge, reversed_dir)
                heapq.heappush(pq, (cand, nxt_id))

    if end_node.id not in dist_map:
        msg = (
            "No step-free accessible walking route connects these two points in the published campus graph."
            if req.accessible_only
            else "No connected walking path exists between the selected start and destination in the published campus graph."
        )
        return RouteResponse(
            campus_id=campus_id,
            status="unreachable",
            message=msg,
            accessible_only=req.accessible_only,
            walking_speed_mps=walking_speed,
        )

    # Reconstruct edge sequence
    traversed: list[tuple[str, str, RouteEdge, bool]] = []
    cur = end_node.id
    while cur != start_node.id:
        prev_node_id, edge, reversed_dir = prev_map[cur]
        traversed.append((prev_node_id, cur, edge, reversed_dir))
        cur = prev_node_id
    traversed.reverse()

    geometry: list[list[float]] = []
    steps: list[RouteStepOut] = []
    edge_statuses: list[str] = []
    sources: set[str] = set()
    unknown_accessibility_edges = 0
    has_explicit_steps = False

    if not traversed:
        geometry = [[start_node.latitude, start_node.longitude]]
    else:
        for idx, (u_id, v_id, edge, reversed_dir) in enumerate(traversed, start=1):
            u_node = node_by_id[u_id]
            v_node = node_by_id[v_id]
            edge_statuses.append(edge.data_status)
            if edge.source:
                sources.add(edge.source)
            if edge.wheelchair_accessible is None:
                unknown_accessibility_edges += 1

            pts = edge.geometry_json
            if isinstance(pts, list) and len(pts) >= 2:
                seg_pts = list(reversed(pts)) if reversed_dir else list(pts)
            else:
                seg_pts = [[u_node.latitude, u_node.longitude], [v_node.latitude, v_node.longitude]]

            for pt in seg_pts:
                if not geometry or geometry[-1] != pt:
                    geometry.append(pt)

            to_lbl = v_node.label or "next path junction"
            from_lbl = u_node.label or "junction"
            if edge.instruction_hint and not reversed_dir:
                instr = edge.instruction_hint
                has_explicit_steps = True
            elif edge.instruction_hint and reversed_dir:
                instr = f"Follow path toward {to_lbl}"
                has_explicit_steps = True
            else:
                instr = f"Walk from {from_lbl} to {to_lbl}"
                if v_node.label or u_node.label:
                    has_explicit_steps = True

            steps.append(
                RouteStepOut(
                    index=idx,
                    instruction=instr,
                    distance_meters=round(edge.distance_meters, 1),
                    estimated_seconds=max(1, round(edge.distance_meters / walking_speed)),
                    from_label=u_node.label,
                    to_label=v_node.label,
                    surface_type=edge.surface_type,
                    wheelchair_accessible=edge.wheelchair_accessible,
                )
            )

    total_distance = round(dist_map[end_node.id], 1)
    est_seconds = max(1, round(total_distance / walking_speed)) if total_distance > 0 else 0
    combined_status = _combine_data_status(edge_statuses or [start_node.data_status])

    accessibility_warning: Optional[str] = None
    accessibility_complete = unknown_accessibility_edges == 0
    if req.accessible_only and unknown_accessibility_edges > 0:
        accessibility_warning = (
            f"{unknown_accessibility_edges} path segment(s) on this route have unverified "
            "wheelchair-accessibility metadata."
        )

    return RouteResponse(
        campus_id=campus_id,
        status="ok",
        message=None,
        accessible_only=req.accessible_only,
        accessibility_complete=accessibility_complete,
        accessibility_warning=accessibility_warning,
        data_status=combined_status,
        source_summary=", ".join(sorted(sources)) if sources else None,
        walking_speed_mps=walking_speed,
        total_distance_meters=total_distance,
        estimated_duration_seconds=est_seconds,
        start=RouteEndpointOut(
            label=start_label,
            latitude=start_lat,
            longitude=start_lng,
            snapped_node_id=start_node.external_id,
            snap_distance_meters=round(start_snap_dist, 1),
            location_id=start_loc_id,
        ),
        end=RouteEndpointOut(
            label=end_label,
            latitude=end_lat,
            longitude=end_lng,
            snapped_node_id=end_node.external_id,
            snap_distance_meters=round(end_snap_dist, 1),
            location_id=end_loc_id,
        ),
        geometry=geometry,
        steps=steps if has_explicit_steps else [],
        steps_supported=has_explicit_steps,
    )
