import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  ArrowRight,
  Building2,
  MapPin,
  Search,
  ShieldCheck,
  X,
} from "lucide-react";
import { api } from "../api";
import type { Institution } from "../types";
import { Layout } from "../components/Layout";
import { DataStatusBadge } from "../components/DataStatusBadge";

const SEARCH_DEBOUNCE_MS = 250;

export function InstitutionSelectorPage() {
  const [institutions, setInstitutions] = useState<Institution[]>([]);
  const [query, setQuery] = useState("");
  const [filterMode, setFilterMode] = useState<"all" | "verified" | "demo">("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    const searchTimer = window.setTimeout(() => {
      api
        .listInstitutions(query.trim())
        .then((data) => {
          if (active) setInstitutions(data);
        })
        .catch((err: Error) => {
          if (active) setError(err.message || "Unable to load institutions.");
        })
        .finally(() => {
          if (active) setLoading(false);
        });
    }, query.trim() ? SEARCH_DEBOUNCE_MS : 0);

    return () => {
      active = false;
      window.clearTimeout(searchTimer);
    };
  }, [query]);

  const filteredInstitutions = institutions.filter((inst) => {
    if (filterMode === "demo") return inst.is_demo;
    if (filterMode === "verified") return !inst.is_demo;
    return true;
  });

  return (
    <Layout>
      <div className="stack" style={{ gap: "1.25rem" }}>
        <section className="hero-card">
          <div className="stack" style={{ gap: "0.9rem" }}>
            <div className="row" style={{ justifyContent: "space-between" }}>
              <span
                className="badge"
                style={{
                  background: "rgba(255,255,255,0.14)",
                  color: "#fff",
                  borderColor: "rgba(255,255,255,0.28)",
                }}
              >
                Multi-Institution Wayfinding Platform
              </span>
              <Link to="/admin" className="btn btn-secondary btn-sm">
                <ShieldCheck size={15} aria-hidden="true" />
                <span>Admin Onboarding</span>
              </Link>
            </div>
            <h1 style={{ margin: 0 }}>Find your way across any campus</h1>
            <p style={{ maxWidth: "700px", margin: 0, opacity: 0.92, fontSize: "1rem" }}>
              Select an institution and campus to search buildings, lecture halls, and facilities,
              inspect accessibility details, and navigate verified walkable paths.
            </p>
          </div>
        </section>

        <section className="card">
          <div className="row" style={{ justifyContent: "space-between", alignItems: "flex-end" }}>
            <div className="field" style={{ flex: 1, minWidth: "260px" }}>
              <label htmlFor="institution-search">Search institutions or campuses</label>
              <div className="input-icon-wrap">
                <Search size={17} className="input-icon-left" aria-hidden="true" />
                <input
                  id="institution-search"
                  type="search"
                  className="input"
                  style={{ paddingLeft: "2.35rem", paddingRight: query ? "2.3rem" : undefined }}
                  placeholder="Search by institution name, short name, city, or campus..."
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                />
                {query && (
                  <button
                    type="button"
                    className="input-clear-btn"
                    aria-label="Clear institution search"
                    onClick={() => setQuery("")}
                  >
                    <X size={14} aria-hidden="true" />
                  </button>
                )}
              </div>
            </div>

            <div className="segmented" role="group" aria-label="Filter institutions by dataset type">
              <button
                type="button"
                className={`segmented-btn ${filterMode === "all" ? "active" : ""}`}
                aria-pressed={filterMode === "all"}
                onClick={() => setFilterMode("all")}
              >
                All ({institutions.length})
              </button>
              <button
                type="button"
                className={`segmented-btn ${filterMode === "verified" ? "active" : ""}`}
                aria-pressed={filterMode === "verified"}
                onClick={() => setFilterMode("verified")}
              >
                Institution Data
              </button>
              <button
                type="button"
                className={`segmented-btn ${filterMode === "demo" ? "active" : ""}`}
                aria-pressed={filterMode === "demo"}
                onClick={() => setFilterMode("demo")}
              >
                Demo
              </button>
            </div>
          </div>
        </section>

        {loading && (
          <div className="stack" role="status" aria-live="polite">
            <span className="muted" style={{ fontSize: "0.85rem" }}>
              Loading institutions and campuses...
            </span>
            <div className="grid-2">
              {[1, 2].map((n) => (
                <div key={n} className="card stack">
                  <div className="row">
                    <div className="skeleton" style={{ width: "36px", height: "36px" }} />
                    <div className="stack" style={{ flex: 1, gap: "0.4rem" }}>
                      <div className="skeleton" style={{ height: "18px", width: "65%" }} />
                      <div className="skeleton" style={{ height: "12px", width: "35%" }} />
                    </div>
                  </div>
                  <div className="skeleton" style={{ height: "42px", width: "100%" }} />
                  <div className="skeleton" style={{ height: "54px", width: "100%" }} />
                </div>
              ))}
            </div>
          </div>
        )}

        {error && (
          <div className="banner banner-danger" role="alert">
            <div className="banner-body">
              <AlertCircle size={18} aria-hidden="true" />
              <div>
                <strong>Could not load institutions:</strong> {error}
              </div>
            </div>
          </div>
        )}

        {!loading && !error && filteredInstitutions.length === 0 && (
          <div className="card stack">
            <h2>No matching institutions found</h2>
            <p className="muted" style={{ margin: 0 }}>
              {query || filterMode !== "all"
                ? `No institution or campus matched your current search or filter. Reset filters or add a new institution in the Admin area.`
                : "No institutions have been configured yet. Sign in to the Admin area to create an institution, add a campus, and import map data."}
            </p>
            <div className="row">
              {(query || filterMode !== "all") && (
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => {
                    setQuery("");
                    setFilterMode("all");
                  }}
                >
                  Reset filters
                </button>
              )}
              <Link to="/admin" className="btn btn-primary">
                Open Admin Area
              </Link>
            </div>
          </div>
        )}

        {!loading && !error && filteredInstitutions.length > 0 && (
          <div className="grid-2">
            {filteredInstitutions.map((inst) => (
              <article
                key={inst.id}
                className="card card-interactive stack"
                style={{
                  borderTop: `4px solid ${inst.primary_color || "#0f4c5c"}`,
                }}
              >
                <div className="row" style={{ justifyContent: "space-between", alignItems: "flex-start" }}>
                  <div className="row">
                    <div
                      className="brand-mark"
                      style={{ background: inst.primary_color || "#0f4c5c" }}
                      aria-hidden="true"
                    >
                      {(inst.short_name || inst.name).slice(0, 2).toUpperCase()}
                    </div>
                    <div>
                      <h2 style={{ fontSize: "1.15rem", marginBottom: "0.2rem" }}>{inst.name}</h2>
                      <div className="row" style={{ gap: "0.45rem" }}>
                        {inst.short_name && (
                          <span className="muted" style={{ fontWeight: 600 }}>
                            {inst.short_name}
                          </span>
                        )}
                        {inst.is_demo && <DataStatusBadge status="mock" />}
                      </div>
                    </div>
                  </div>
                </div>

                {inst.description && (
                  <p className="muted" style={{ margin: 0 }}>
                    {inst.description}
                  </p>
                )}

                <div className="stack" style={{ gap: "0.5rem" }}>
                  <div style={{ fontSize: "0.8rem", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--text-muted)" }}>
                    {inst.campuses.length === 0
                      ? "No campuses configured yet"
                      : inst.campuses.length === 1
                      ? "Campus"
                      : `Select a campus (${inst.campuses.length})`}
                  </div>

                  {inst.campuses.map((campus) => (
                    <Link
                      key={campus.id}
                      to={`/campus/${campus.id}`}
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
                      <div>
                        <div className="row" style={{ gap: "0.45rem" }}>
                          <Building2 size={16} aria-hidden="true" />
                          <strong>{campus.name}</strong>
                          <DataStatusBadge status={campus.data_status} />
                        </div>
                        {(campus.city || campus.state) && (
                          <div className="muted" style={{ fontSize: "0.82rem", marginTop: "0.2rem" }}>
                            <MapPin size={12} aria-hidden="true" />{" "}
                            {[campus.city, campus.state, campus.country].filter(Boolean).join(", ")}
                          </div>
                        )}
                      </div>
                      <ArrowRight size={17} aria-hidden="true" />
                    </Link>
                  ))}
                </div>
              </article>
            ))}
          </div>
        )}
      </div>
    </Layout>
  );
}
