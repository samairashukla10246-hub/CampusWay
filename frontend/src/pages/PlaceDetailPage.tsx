import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  Accessibility,
  AlertTriangle,
  ArrowLeft,
  Check,
  Clock,
  Copy,
  Navigation,
} from "lucide-react";
import { api } from "../api";
import type { CampusDetail, CampusLocation } from "../types";
import { Layout } from "../components/Layout";
import { CampusMap } from "../components/CampusMap";
import { DataStatusBadge } from "../components/DataStatusBadge";
import { CategoryIcon } from "../components/CategoryIcon";
import { Breadcrumbs } from "../components/Breadcrumbs";

export function PlaceDetailPage() {
  const { campusId, locationId } = useParams<{ campusId: string; locationId: string }>();
  const [campus, setCampus] = useState<CampusDetail | null>(null);
  const [location, setLocation] = useState<CampusLocation | null>(null);
  const [copiedCoords, setCopiedCoords] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!campusId || !locationId) return;
    let active = true;
    setLoading(true);
    setError(null);

    Promise.all([api.getCampusDetail(campusId), api.getLocation(campusId, locationId)])
      .then(([c, loc]) => {
        if (!active) return;
        setCampus(c);
        setLocation(loc);
        try {
          const key = `campusway_recent_${campusId}`;
          const prev = JSON.parse(localStorage.getItem(key) || "[]") as Array<{
            id: string;
            name: string;
            category: string;
          }>;
          const next = [
            { id: loc.id, name: loc.name, category: loc.category },
            ...prev.filter((p) => p.id !== loc.id),
          ].slice(0, 5);
          localStorage.setItem(key, JSON.stringify(next));
        } catch {
          // ignore storage errors
        }
      })
      .catch((err: Error) => {
        if (active) setError(err.message || "Location could not be found.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [campusId, locationId]);

  const handleCopyCoords = async () => {
    if (!location || !navigator.clipboard) return;
    try {
      await navigator.clipboard.writeText(
        `${location.latitude.toFixed(6)}, ${location.longitude.toFixed(6)}`
      );
      setCopiedCoords(true);
      setTimeout(() => setCopiedCoords(false), 2000);
    } catch {
      // ignore clipboard errors
    }
  };

  if (loading) {
    return (
      <Layout>
        <div className="stack" role="status">
          <span className="muted">Loading place details...</span>
          <div className="grid-2">
            <div className="skeleton" style={{ height: "340px", borderRadius: "16px" }} />
            <div className="skeleton" style={{ height: "340px", borderRadius: "16px" }} />
          </div>
        </div>
      </Layout>
    );
  }

  if (error || !campus || !location) {
    return (
      <Layout campus={campus}>
        <div className="card stack">
          <div className="banner banner-danger" role="alert">
            <div className="banner-body">
              <AlertTriangle size={18} aria-hidden="true" />
              <div>{error || "Place not found on this campus."}</div>
            </div>
          </div>
          <div>
            <Link to={campusId ? `/campus/${campusId}/explore` : "/"} className="btn btn-primary">
              Back to Explore
            </Link>
          </div>
        </div>
      </Layout>
    );
  }

  return (
    <Layout campus={campus}>
      <div className="stack">
        <Breadcrumbs
          items={[
            { label: "Campuses", to: "/" },
            { label: campus.name, to: `/campus/${campus.id}` },
            { label: "Explore", to: `/campus/${campus.id}/explore` },
            { label: location.name },
          ]}
        />

        <div>
          <Link to={`/campus/${campus.id}/explore`} className="btn btn-secondary btn-sm">
            <ArrowLeft size={15} aria-hidden="true" />
            <span>Back to Explore</span>
          </Link>
        </div>

        <div className="grid-2">
          <article className="card stack">
            <div className="row" style={{ justifyContent: "space-between", alignItems: "flex-start" }}>
              <div className="row" style={{ alignItems: "flex-start" }}>
                <span className="cat-icon-box" style={{ width: "42px", height: "42px" }}>
                  <CategoryIcon category={location.category} size={20} />
                </span>
                <div>
                  <span className="muted" style={{ textTransform: "capitalize", fontWeight: 600 }}>
                    {location.category.replaceAll("_", " ")}
                  </span>
                  <h1 style={{ marginBottom: "0.2rem" }}>{location.name}</h1>
                  {location.aliases.length > 0 && (
                    <div className="muted">Also known as: {location.aliases.join(", ")}</div>
                  )}
                </div>
              </div>
              <DataStatusBadge status={location.data_status} />
            </div>

            {location.status !== "active" && (
              <div className="banner banner-warning">
                <div className="banner-body">
                  <strong>Operational Status:</strong> {location.status.replaceAll("_", " ")}
                </div>
              </div>
            )}

            {location.description && <p style={{ margin: 0 }}>{location.description}</p>}

            <dl
              style={{
                display: "grid",
                gridTemplateColumns: "145px 1fr",
                gap: "0.65rem 1rem",
                margin: 0,
                padding: "0.85rem 1rem",
                background: "var(--bg-subtle)",
                borderRadius: "var(--radius-md)",
                border: "1px solid var(--border-subtle)",
              }}
            >
              <dt className="muted">Building</dt>
              <dd style={{ margin: 0, fontWeight: 500 }}>{location.building || "Not specified"}</dd>

              <dt className="muted">Floor / Room</dt>
              <dd style={{ margin: 0, fontWeight: 500 }}>
                {[location.floor, location.room].filter(Boolean).join(" · ") || "Not specified"}
              </dd>

              <dt className="muted">
                <Clock size={14} aria-hidden="true" /> Hours
              </dt>
              <dd style={{ margin: 0 }}>{location.opening_hours || "Not supplied"}</dd>

              <dt className="muted">
                <Accessibility size={14} aria-hidden="true" /> Accessibility
              </dt>
              <dd style={{ margin: 0 }}>
                {location.wheelchair_accessible === true
                  ? "Wheelchair accessible"
                  : location.wheelchair_accessible === false
                  ? "Not step-free / stairs required"
                  : "Accessibility not verified"}
                {location.accessibility_notes ? ` — ${location.accessibility_notes}` : ""}
              </dd>

              <dt className="muted">Coordinates</dt>
              <dd style={{ margin: 0 }} className="row">
                <span className="tabular-nums">
                  {location.latitude.toFixed(6)}, {location.longitude.toFixed(6)}
                </span>
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  onClick={handleCopyCoords}
                  aria-label="Copy coordinates to clipboard"
                >
                  {copiedCoords ? (
                    <>
                      <Check size={13} aria-hidden="true" /> Copied
                    </>
                  ) : (
                    <>
                      <Copy size={13} aria-hidden="true" /> Copy
                    </>
                  )}
                </button>
              </dd>

              <dt className="muted">Data Source</dt>
              <dd style={{ margin: 0 }}>
                {location.source || "Not specified"}
                {location.license ? ` (${location.license})` : ""}
              </dd>
            </dl>

            <div className="row">
              <Link
                to={`/campus/${campus.id}/directions?to=${encodeURIComponent(location.id)}`}
                className="btn btn-primary"
              >
                <Navigation size={16} aria-hidden="true" />
                <span>Directions to here</span>
              </Link>
              <Link
                to={`/campus/${campus.id}/directions?from=${encodeURIComponent(location.id)}`}
                className="btn btn-secondary"
              >
                Start route from here
              </Link>
            </div>
          </article>

          <section className="card stack">
            <h2 style={{ fontSize: "1.08rem", margin: 0 }}>Map Position</h2>
            <CampusMap
              centerLat={location.latitude}
              centerLng={location.longitude}
              zoom={18}
              tileUrl={campus.tile_url}
              tileAttribution={campus.tile_attribution}
              locations={[location]}
              selectedLocationId={location.id}
              mapLayers={campus.map_layers}
              heightClass="map-container-sm"
              ariaLabel={`Map showing ${location.name}`}
            />
          </section>
        </div>
      </div>
    </Layout>
  );
}
