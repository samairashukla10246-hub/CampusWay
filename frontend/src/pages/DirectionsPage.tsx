import { useEffect, useMemo, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import {
  Accessibility,
  AlertTriangle,
  ArrowUpDown,
  Clock,
  LocateFixed,
  Navigation,
  Route as RouteIcon,
} from "lucide-react";
import { api } from "../api";
import type { CampusDetail, CampusLocation, RouteResponse } from "../types";
import { Layout } from "../components/Layout";
import { CampusMap } from "../components/CampusMap";
import { DataStatusBadge } from "../components/DataStatusBadge";
import { Breadcrumbs } from "../components/Breadcrumbs";

function formatDuration(seconds: number | null): string {
  if (seconds === null) return "—";
  if (seconds < 60) return `${seconds} sec`;
  const mins = Math.round(seconds / 60);
  return `${mins} min`;
}

export function DirectionsPage() {
  const { campusId } = useParams<{ campusId: string }>();
  const [searchParams] = useSearchParams();

  const [campus, setCampus] = useState<CampusDetail | null>(null);
  const [locations, setLocations] = useState<CampusLocation[]>([]);
  const [startMode, setStartMode] = useState<"location" | "gps">("location");
  const [startLocationId, setStartLocationId] = useState<string>(searchParams.get("from") || "");
  const [endLocationId, setEndLocationId] = useState<string>(searchParams.get("to") || "");
  const [accessibleOnly, setAccessibleOnly] = useState(false);

  const [gpsCoords, setGpsCoords] = useState<{ latitude: number; longitude: number } | null>(null);
  const [gpsStatus, setGpsStatus] = useState<string | null>(null);
  const [gpsError, setGpsError] = useState<string | null>(null);
  const [gpsLoading, setGpsLoading] = useState(false);

  const [routeResult, setRouteResult] = useState<RouteResponse | null>(null);
  const [loadingPage, setLoadingPage] = useState(true);
  const [routing, setRouting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!campusId) return;
    let active = true;
    setLoadingPage(true);
    setError(null);

    Promise.all([api.getCampusDetail(campusId), api.listLocations(campusId)])
      .then(([c, locs]) => {
        if (!active) return;
        setCampus(c);
        setLocations(locs.items);
        if (!searchParams.get("from") && locs.items.length > 0) {
          setStartLocationId((prev) => prev || locs.items[0].id);
        }
        if (!searchParams.get("to") && locs.items.length > 1) {
          setEndLocationId((prev) => prev || locs.items[1].id);
        }
      })
      .catch((err: Error) => {
        if (active) setError(err.message || "Failed to load campus routing data.");
      })
      .finally(() => {
        if (active) setLoadingPage(false);
      });

    return () => {
      active = false;
    };
  }, [campusId, searchParams]);

  const selectedDestination = useMemo(
    () => locations.find((l) => l.id === endLocationId) || null,
    [locations, endLocationId]
  );

  // Explicit user-triggered geolocation request (never requested automatically on load; never persisted)
  const handleRequestLocation = () => {
    setGpsError(null);
    setGpsStatus(null);
    if (!navigator.geolocation) {
      setGpsError(
        "Geolocation is not supported by this browser. Please select a manual start point."
      );
      setStartMode("location");
      return;
    }
    setGpsLoading(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setGpsLoading(false);
        setGpsCoords({
          latitude: pos.coords.latitude,
          longitude: pos.coords.longitude,
        });
        setStartMode("gps");
        setGpsStatus(
          `Location acquired (${pos.coords.latitude.toFixed(5)}, ${pos.coords.longitude.toFixed(
            5
          )}). Used only for this route lookup and not stored.`
        );
      },
      (geoErr) => {
        setGpsLoading(false);
        setStartMode("location");
        if (geoErr.code === geoErr.PERMISSION_DENIED) {
          setGpsError(
            "Location permission was denied. Please choose a campus start location manually below."
          );
        } else {
          setGpsError(
            "Unable to determine your current location. Please choose a campus start location manually."
          );
        }
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 }
    );
  };

  const handleSwapEndpoints = () => {
    if (startMode !== "location") return;
    setStartLocationId(endLocationId);
    setEndLocationId(startLocationId);
    setRouteResult(null);
  };

  const handleCalculateRoute = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!campusId) return;
    setError(null);
    setRouteResult(null);

    if (startMode === "location" && !startLocationId) {
      setError("Please select a starting location.");
      return;
    }
    if (startMode === "gps" && !gpsCoords) {
      setError("Please click 'Use my location' or switch to a manual start location.");
      return;
    }
    if (!endLocationId) {
      setError("Please select a destination.");
      return;
    }

    setRouting(true);
    try {
      const res = await api.calculateRoute(campusId, {
        start_location_id: startMode === "location" ? startLocationId : undefined,
        start_coords: startMode === "gps" && gpsCoords ? gpsCoords : undefined,
        end_location_id: endLocationId,
        accessible_only: accessibleOnly,
      });
      setRouteResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to calculate walking route.");
    } finally {
      setRouting(false);
    }
  };

  if (loadingPage) {
    return (
      <Layout>
        <div className="stack" role="status">
          <span className="muted">Loading campus directions...</span>
          <div className="explore-layout">
            <div className="skeleton" style={{ height: "380px", borderRadius: "16px" }} />
            <div className="skeleton" style={{ height: "520px", borderRadius: "16px" }} />
          </div>
        </div>
      </Layout>
    );
  }

  return (
    <Layout campus={campus}>
      <div className="stack">
        {campus && (
          <Breadcrumbs
            items={[
              { label: "Campuses", to: "/" },
              { label: campus.name, to: `/campus/${campus.id}` },
              { label: "Directions" },
            ]}
          />
        )}

        <div>
          <h1 style={{ marginBottom: "0.2rem" }}>Walking Directions</h1>
          <p className="muted" style={{ margin: 0 }}>
            Routes are computed strictly along published walkable paths—never drawn as straight
            lines.
          </p>
        </div>

        {campus && !campus.has_routing && (
          <div className="banner banner-warning" role="note">
            <div className="banner-body">
              <AlertTriangle size={18} aria-hidden="true" />
              <div>
                <strong>No published route network for {campus.name}:</strong> Walking path data has
                not been imported for this campus yet. Select a destination below to view its pin on
                the map, or import a route network in the <Link to="/admin">Admin area</Link>.
              </div>
            </div>
          </div>
        )}

        <div className="explore-layout">
          <section className="card stack">
            <form onSubmit={handleCalculateRoute} className="stack">
              <div className="stack" style={{ gap: "0.55rem" }}>
                <div className="row" style={{ justifyContent: "space-between" }}>
                  <span style={{ fontWeight: 700, fontSize: "0.85rem" }}>Start point</span>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={handleRequestLocation}
                    disabled={gpsLoading}
                  >
                    <LocateFixed size={14} aria-hidden="true" />
                    <span>{gpsLoading ? "Locating..." : "Use my location"}</span>
                  </button>
                </div>

                {gpsStatus && (
                  <div className="banner banner-info" style={{ fontSize: "0.82rem" }}>
                    <div className="banner-body">
                      <div>
                        {gpsStatus}{" "}
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          style={{ marginLeft: "0.4rem" }}
                          onClick={() => setStartMode("location")}
                        >
                          Switch to manual start
                        </button>
                      </div>
                    </div>
                  </div>
                )}

                {gpsError && (
                  <div className="banner banner-warning" role="alert" style={{ fontSize: "0.82rem" }}>
                    <div className="banner-body">{gpsError}</div>
                  </div>
                )}

                {startMode === "location" && (
                  <div className="field">
                    <label htmlFor="start-location">Choose start location</label>
                    <select
                      id="start-location"
                      className="select"
                      value={startLocationId}
                      onChange={(e) => setStartLocationId(e.target.value)}
                    >
                      <option value="">-- Select start --</option>
                      {locations.map((loc) => (
                        <option key={loc.id} value={loc.id}>
                          {loc.name}
                          {loc.building ? ` (${loc.building})` : ""}
                        </option>
                      ))}
                    </select>
                  </div>
                )}
              </div>

              {startMode === "location" && (
                <div className="row" style={{ justifyContent: "flex-end", margin: "-0.35rem 0" }}>
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    onClick={handleSwapEndpoints}
                    disabled={!startLocationId && !endLocationId}
                    aria-label="Swap start and destination"
                  >
                    <ArrowUpDown size={14} aria-hidden="true" />
                    <span>Swap start & destination</span>
                  </button>
                </div>
              )}

              <div className="field">
                <label htmlFor="end-location">Destination</label>
                <select
                  id="end-location"
                  className="select"
                  value={endLocationId}
                  onChange={(e) => setEndLocationId(e.target.value)}
                >
                  <option value="">-- Select destination --</option>
                  {locations.map((loc) => (
                    <option key={loc.id} value={loc.id}>
                      {loc.name}
                      {loc.building ? ` (${loc.building})` : ""}
                    </option>
                  ))}
                </select>
              </div>

              <label className="checkbox-label">
                <input
                  type="checkbox"
                  checked={accessibleOnly}
                  onChange={(e) => setAccessibleOnly(e.target.checked)}
                />
                <Accessibility size={16} aria-hidden="true" />
                <span>Accessible step-free route only</span>
              </label>

              <button
                type="submit"
                className="btn btn-primary"
                disabled={routing || locations.length === 0}
              >
                <Navigation size={16} aria-hidden="true" />
                <span>{routing ? "Calculating route..." : "Get walking route"}</span>
              </button>
            </form>

            {error && (
              <div className="banner banner-danger" role="alert">
                <div className="banner-body">{error}</div>
              </div>
            )}

            {routeResult && routeResult.status !== "ok" && (
              <div className="banner banner-warning" role="status">
                <div className="banner-body">
                  <AlertTriangle size={18} aria-hidden="true" />
                  <div>
                    <strong>Route unavailable ({routeResult.status.replaceAll("_", " ")}):</strong>{" "}
                    {routeResult.message}
                    {selectedDestination && (
                      <div style={{ marginTop: "0.4rem" }}>
                        The destination pin is still highlighted on the map.
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}

            {routeResult && routeResult.status === "ok" && (
              <div className="stack" aria-live="polite" style={{ borderTop: "1px solid var(--border-subtle)", paddingTop: "1rem" }}>
                <div className="row" style={{ justifyContent: "space-between" }}>
                  <strong>Route Summary</strong>
                  <DataStatusBadge status={routeResult.data_status} />
                </div>

                <div className="grid-2" style={{ gap: "0.65rem" }}>
                  <div className="stat-tile">
                    <span className="stat-label">
                      <RouteIcon size={12} aria-hidden="true" /> Walking Distance
                    </span>
                    <span className="stat-value">
                      {Math.round(routeResult.total_distance_meters || 0)} m
                    </span>
                  </div>
                  <div className="stat-tile">
                    <span className="stat-label">
                      <Clock size={12} aria-hidden="true" /> Estimated Time
                    </span>
                    <span className="stat-value">
                      {formatDuration(routeResult.estimated_duration_seconds)}
                    </span>
                  </div>
                </div>

                <div className="muted" style={{ fontSize: "0.8rem" }}>
                  Estimated at {(routeResult.walking_speed_mps * 3.6).toFixed(1)} km/h (
                  {routeResult.walking_speed_mps} m/s) walking pace.
                  {routeResult.source_summary ? ` Source: ${routeResult.source_summary}.` : ""}
                </div>

                {routeResult.accessibility_warning && (
                  <div className="banner banner-warning" style={{ fontSize: "0.82rem" }}>
                    <div className="banner-body">{routeResult.accessibility_warning}</div>
                  </div>
                )}

                {routeResult.steps_supported && routeResult.steps.length > 0 ? (
                  <div className="stack" style={{ gap: "0.6rem" }}>
                    <strong>Step-by-step path</strong>
                    <ol className="step-timeline">
                      {routeResult.steps.map((step) => (
                        <li key={step.index} className="step-timeline-item">
                          <span className="step-dot" aria-hidden="true">
                            {step.index}
                          </span>
                          <div style={{ fontSize: "0.88rem", fontWeight: 500 }}>
                            {step.instruction}
                          </div>
                          <div className="muted tabular-nums" style={{ fontSize: "0.78rem" }}>
                            {Math.round(step.distance_meters)} m · ~{step.estimated_seconds}s
                            {step.surface_type ? ` · ${step.surface_type}` : ""}
                          </div>
                        </li>
                      ))}
                    </ol>
                  </div>
                ) : (
                  <div className="muted" style={{ fontSize: "0.85rem" }}>
                    Turn-by-turn street instructions are not included in this campus&apos;s path
                    metadata; follow the highlighted path on the map.
                  </div>
                )}
              </div>
            )}
          </section>

          <section className="stack sticky-map-column">
            {campus && (
              <CampusMap
                centerLat={campus.center_lat}
                centerLng={campus.center_lng}
                zoom={campus.default_zoom}
                tileUrl={campus.tile_url}
                tileAttribution={campus.tile_attribution}
                locations={locations}
                selectedLocationId={endLocationId || null}
                routeGeometry={routeResult?.status === "ok" ? routeResult.geometry : undefined}
                userCoords={startMode === "gps" ? gpsCoords : null}
                mapLayers={campus.map_layers}
                ariaLabel="Campus walking route map"
              />
            )}
          </section>
        </div>
      </div>
    </Layout>
  );
}
