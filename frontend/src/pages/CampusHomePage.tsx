import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  Accessibility,
  AlertTriangle,
  ArrowRight,
  Clock,
  Layers,
  MapPin,
  Navigation,
  Route as RouteIcon,
  Search,
} from "lucide-react";
import { api } from "../api";
import type { CampusDetail, CampusLocation } from "../types";
import { Layout } from "../components/Layout";
import { CampusMap } from "../components/CampusMap";
import { DataStatusBadge } from "../components/DataStatusBadge";
import { CategoryIcon } from "../components/CategoryIcon";
import { Breadcrumbs } from "../components/Breadcrumbs";

interface RecentItem {
  id: string;
  name: string;
  category: string;
}

export function CampusHomePage() {
  const { campusId } = useParams<{ campusId: string }>();
  const [campus, setCampus] = useState<CampusDetail | null>(null);
  const [locations, setLocations] = useState<CampusLocation[]>([]);
  const [recent, setRecent] = useState<RecentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!campusId) return;
    let active = true;
    setLoading(true);
    setError(null);

    try {
      const raw = localStorage.getItem(`campusway_recent_${campusId}`);
      if (raw) setRecent(JSON.parse(raw));
      else setRecent([]);
    } catch {
      setRecent([]);
    }

    Promise.all([api.getCampusDetail(campusId), api.listLocations(campusId)])
      .then(([campusData, locsData]) => {
        if (!active) return;
        setCampus(campusData);
        setLocations(locsData.items);
      })
      .catch((err: Error) => {
        if (active) setError(err.message || "Failed to load campus overview.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [campusId]);

  if (loading) {
    return (
      <Layout>
        <div className="stack" role="status">
          <span className="muted">Loading campus guide...</span>
          <div className="skeleton" style={{ height: "160px", borderRadius: "20px" }} />
          <div className="grid-2">
            <div className="skeleton" style={{ height: "340px", borderRadius: "16px" }} />
            <div className="skeleton" style={{ height: "340px", borderRadius: "16px" }} />
          </div>
        </div>
      </Layout>
    );
  }

  if (error || !campus) {
    return (
      <Layout>
        <div className="card stack">
          <div className="banner banner-danger" role="alert">
            <div className="banner-body">
              <AlertTriangle size={18} aria-hidden="true" />
              <div>{error || "Campus could not be loaded."}</div>
            </div>
          </div>
          <div>
            <Link to="/" className="btn btn-primary">
              Choose another campus
            </Link>
          </div>
        </div>
      </Layout>
    );
  }

  const popularLocations = locations.filter((l) => l.is_popular).slice(0, 6);
  const featuredLocations = popularLocations.length > 0 ? popularLocations : locations.slice(0, 6);

  return (
    <Layout campus={campus}>
      <div className="stack" style={{ gap: "1.2rem" }}>
        <Breadcrumbs
          items={[
            { label: "Campuses", to: "/" },
            { label: campus.name },
          ]}
        />

        {campus.is_demo && (
          <div className="banner banner-info" role="note">
            <div className="banner-body">
              <div>
                <strong>Demonstration Campus Data:</strong> This campus uses simulated sample data
                for evaluating CampusWay. Coordinates and paths are not a real university survey.
              </div>
            </div>
          </div>
        )}

        <section className="hero-card">
          <div className="stack" style={{ gap: "1rem" }}>
            <div className="row" style={{ justifyContent: "space-between", alignItems: "flex-start" }}>
              <div>
                <div style={{ fontSize: "0.88rem", opacity: 0.9, fontWeight: 600 }}>
                  {campus.institution_name}
                </div>
                <h1 style={{ marginBottom: "0.3rem" }}>{campus.name}</h1>
                {campus.address && (
                  <p style={{ margin: 0, fontSize: "0.92rem", opacity: 0.9 }}>{campus.address}</p>
                )}
              </div>
              <DataStatusBadge status={campus.data_status} />
            </div>

            <div className="row">
              <Link to={`/campus/${campus.id}/explore`} className="btn btn-accent">
                <Search size={17} aria-hidden="true" />
                <span>Find a place</span>
              </Link>
              <Link to={`/campus/${campus.id}/directions`} className="btn btn-secondary">
                <Navigation size={17} aria-hidden="true" />
                <span>Get directions</span>
              </Link>
              <Link to="/" className="btn btn-secondary">
                Switch campus
              </Link>
            </div>
          </div>
        </section>

        <section className="grid-4" aria-label="Campus dataset overview">
          <div className="stat-tile">
            <span className="stat-label">
              <MapPin size={13} aria-hidden="true" /> Mapped Places
            </span>
            <span className="stat-value">{campus.location_count}</span>
          </div>
          <div className="stat-tile">
            <span className="stat-label">
              <Layers size={13} aria-hidden="true" /> Categories
            </span>
            <span className="stat-value">{campus.categories.length}</span>
          </div>
          <div className="stat-tile">
            <span className="stat-label">
              <RouteIcon size={13} aria-hidden="true" /> Walking Graph
            </span>
            <span className="stat-value" style={{ fontSize: "1.02rem" }}>
              {campus.has_routing ? `${campus.route_edge_count} path edges` : "Not published"}
            </span>
          </div>
          <div className="stat-tile">
            <span className="stat-label">Data Provenance</span>
            <span style={{ marginTop: "0.15rem" }}>
              <DataStatusBadge status={campus.data_status} />
            </span>
          </div>
        </section>

        {!campus.has_routing && (
          <div className="banner banner-warning" role="note">
            <div className="banner-body">
              <AlertTriangle size={18} aria-hidden="true" />
              <div>
                <strong>Walking route network unavailable:</strong> This campus has{" "}
                {campus.location_count} mapped location(s) but no walkable path graph yet. You can
                browse locations on the map, or an admin can import a GeoJSON path layer or Route
                Network JSON.
              </div>
            </div>
          </div>
        )}

        <div className="grid-2">
          <section className="card stack">
            <div className="row" style={{ justifyContent: "space-between" }}>
              <h2 style={{ margin: 0 }}>Campus Map Preview</h2>
              <Link to={`/campus/${campus.id}/explore`} className="btn btn-ghost btn-sm">
                Full explorer <ArrowRight size={14} aria-hidden="true" />
              </Link>
            </div>

            {locations.length === 0 && campus.center_lat === null ? (
              <div className="banner banner-warning">
                <div className="banner-body">
                  <div>
                    No map coordinates or locations have been published for this campus yet.{" "}
                    <Link to="/admin">Administrators can import GeoJSON, CSV, or KML data</Link>.
                  </div>
                </div>
              </div>
            ) : (
              <CampusMap
                centerLat={campus.center_lat}
                centerLng={campus.center_lng}
                zoom={campus.default_zoom}
                tileUrl={campus.tile_url}
                tileAttribution={campus.tile_attribution}
                locations={locations}
                mapLayers={campus.map_layers}
                heightClass="map-container-sm"
                ariaLabel={`${campus.name} preview map`}
              />
            )}

            <div className="muted" style={{ fontSize: "0.8rem" }}>
              Source: {campus.source || "Not specified"} · License: {campus.license || "Not specified"}
            </div>
          </section>

          <section className="stack">
            <div className="card stack">
              <div className="row" style={{ justifyContent: "space-between" }}>
                <h2 style={{ margin: 0 }}>
                  {popularLocations.length > 0 ? "Popular Destinations" : "Campus Locations"}
                </h2>
                <Link to={`/campus/${campus.id}/explore`} style={{ fontSize: "0.86rem", fontWeight: 600 }}>
                  View all <ArrowRight size={14} aria-hidden="true" />
                </Link>
              </div>

              {featuredLocations.length === 0 ? (
                <p className="muted" style={{ margin: 0 }}>
                  No locations published for this campus yet.
                </p>
              ) : (
                <div className="stack" style={{ gap: "0.55rem" }}>
                  {featuredLocations.map((loc) => (
                    <Link
                      key={loc.id}
                      to={`/campus/${campus.id}/places/${loc.id}`}
                      className="location-item"
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        gap: "0.75rem",
                        textDecoration: "none",
                        color: "inherit",
                      }}
                    >
                      <div className="row" style={{ flex: 1, minWidth: 0 }}>
                        <span className="cat-icon-box">
                          <CategoryIcon category={loc.category} />
                        </span>
                        <div style={{ minWidth: 0 }}>
                          <strong style={{ display: "block" }}>{loc.name}</strong>
                          <div className="muted" style={{ fontSize: "0.82rem" }}>
                            {loc.category.replaceAll("_", " ")}
                            {loc.building ? ` · ${loc.building}` : ""}
                            {loc.wheelchair_accessible === true && (
                              <>
                                {" · "}
                                <Accessibility size={13} aria-hidden="true" /> Step-free
                              </>
                            )}
                          </div>
                        </div>
                      </div>
                      <ArrowRight size={16} aria-hidden="true" />
                    </Link>
                  ))}
                </div>
              )}
            </div>

            {recent.length > 0 && (
              <div className="card stack">
                <div className="row" style={{ justifyContent: "space-between" }}>
                  <h2 style={{ fontSize: "1.02rem", margin: 0 }}>
                    <Clock size={15} aria-hidden="true" /> Recently Viewed
                  </h2>
                  <span className="muted" style={{ fontSize: "0.75rem" }}>
                    Stored locally in this browser
                  </span>
                </div>
                <div className="row">
                  {recent.map((r) => (
                    <Link
                      key={r.id}
                      to={`/campus/${campus.id}/places/${r.id}`}
                      className="btn btn-secondary btn-sm"
                    >
                      {r.name}
                    </Link>
                  ))}
                </div>
              </div>
            )}
          </section>
        </div>
      </div>
    </Layout>
  );
}
