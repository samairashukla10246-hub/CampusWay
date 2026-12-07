import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Accessibility, AlertTriangle, List, Map as MapIcon, Navigation, Search, X } from "lucide-react";
import { api } from "../api";
import type { CampusDetail, CampusLocation } from "../types";
import { Layout } from "../components/Layout";
import { CampusMap } from "../components/CampusMap";
import { DataStatusBadge } from "../components/DataStatusBadge";
import { CategoryIcon } from "../components/CategoryIcon";
import { Breadcrumbs } from "../components/Breadcrumbs";

const SEARCH_DEBOUNCE_MS = 250;

export function ExplorePage() {
  const { campusId } = useParams<{ campusId: string }>();
  const [campus, setCampus] = useState<CampusDetail | null>(null);
  const [locations, setLocations] = useState<CampusLocation[]>([]);
  const [categories, setCategories] = useState<string[]>([]);
  const [query, setQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("all");
  const [accessibleOnly, setAccessibleOnly] = useState(false);
  const [selectedLoc, setSelectedLoc] = useState<CampusLocation | null>(null);
  const [mobileView, setMobileView] = useState<"list" | "map">("list");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!campusId) return;
    api
      .getCampusDetail(campusId)
      .then((c) => setCampus(c))
      .catch((err: Error) => setError(err.message));
  }, [campusId]);

  useEffect(() => {
    if (!campusId) return;
    let active = true;
    setLoading(true);
    setError(null);
    const searchTimer = window.setTimeout(() => {
      api
        .searchLocations(campusId, {
          q: query.trim(),
          category: selectedCategory,
          accessible: accessibleOnly,
        })
        .then((res) => {
          if (!active) return;
          setLocations(res.items);
          setCategories(res.categories);
          if (res.items.length > 0 && (!selectedLoc || !res.items.some((x) => x.id === selectedLoc.id))) {
            setSelectedLoc(res.items[0]);
          } else if (res.items.length === 0) {
            setSelectedLoc(null);
          }
        })
        .catch((err: Error) => {
          if (active) setError(err.message || "Search failed.");
        })
        .finally(() => {
          if (active) setLoading(false);
        });
    }, query.trim() ? SEARCH_DEBOUNCE_MS : 0);

    return () => {
      active = false;
      window.clearTimeout(searchTimer);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [campusId, query, selectedCategory, accessibleOnly]);

  const handleSelect = (loc: CampusLocation) => {
    setSelectedLoc(loc);
  };

  return (
    <Layout campus={campus}>
      <div className="stack">
        {campus && (
          <Breadcrumbs
            items={[
              { label: "Campuses", to: "/" },
              { label: campus.name, to: `/campus/${campus.id}` },
              { label: "Explore" },
            ]}
          />
        )}

        <div className="row" style={{ justifyContent: "space-between" }}>
          <div>
            <h1 style={{ marginBottom: "0.2rem" }}>Explore Campus Places</h1>
            <p className="muted" style={{ margin: 0 }}>
              Search by name, alias, category, building, or room number.
            </p>
          </div>

          <div className="mobile-view-toggle segmented" role="group" aria-label="Toggle results or map view">
            <button
              type="button"
              className={`segmented-btn ${mobileView === "list" ? "active" : ""}`}
              aria-pressed={mobileView === "list"}
              onClick={() => setMobileView("list")}
            >
              <List size={15} aria-hidden="true" />
              <span>List ({locations.length})</span>
            </button>
            <button
              type="button"
              className={`segmented-btn ${mobileView === "map" ? "active" : ""}`}
              aria-pressed={mobileView === "map"}
              onClick={() => setMobileView("map")}
            >
              <MapIcon size={15} aria-hidden="true" />
              <span>Map</span>
            </button>
          </div>
        </div>

        <section className="card stack">
          <div className="row" style={{ alignItems: "flex-end" }}>
            <div className="field" style={{ flex: 1, minWidth: "240px" }}>
              <label htmlFor="explore-search">Search locations</label>
              <div className="input-icon-wrap">
                <Search size={16} className="input-icon-left" aria-hidden="true" />
                <input
                  id="explore-search"
                  type="search"
                  className="input"
                  style={{ paddingLeft: "2.25rem", paddingRight: query ? "2.3rem" : undefined }}
                  placeholder="e.g., Library, LHC, B-204, Hostel..."
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                />
                {query && (
                  <button
                    type="button"
                    className="input-clear-btn"
                    aria-label="Clear location search"
                    onClick={() => setQuery("")}
                  >
                    <X size={14} aria-hidden="true" />
                  </button>
                )}
              </div>
            </div>

            <label className="checkbox-label" style={{ paddingBottom: "0.5rem" }}>
              <input
                type="checkbox"
                checked={accessibleOnly}
                onChange={(e) => setAccessibleOnly(e.target.checked)}
              />
              <Accessibility size={16} aria-hidden="true" />
              <span>Wheelchair accessible only</span>
            </label>
          </div>

          <div className="chip-row" role="group" aria-label="Filter by category">
            <button
              type="button"
              className={`chip ${selectedCategory === "all" ? "active" : ""}`}
              aria-pressed={selectedCategory === "all"}
              onClick={() => setSelectedCategory("all")}
            >
              All categories
            </button>
            {categories.map((cat) => (
              <button
                key={cat}
                type="button"
                className={`chip ${selectedCategory === cat ? "active" : ""}`}
                aria-pressed={selectedCategory === cat}
                onClick={() => setSelectedCategory(cat)}
              >
                {cat.replaceAll("_", " ")}
              </button>
            ))}
          </div>
        </section>

        {error && (
          <div className="banner banner-danger" role="alert">
            <div className="banner-body">
              <AlertTriangle size={18} aria-hidden="true" />
              <span>{error}</span>
            </div>
          </div>
        )}

        <div className="explore-layout">
          <section className={`stack ${mobileView === "map" ? "mobile-hidden" : ""}`}>
            <div className="row" style={{ justifyContent: "space-between" }}>
              <strong className="tabular-nums" aria-live="polite">
                {loading
                  ? "Searching..."
                  : `${locations.length} result${locations.length === 1 ? "" : "s"}`}
              </strong>
              {(query || selectedCategory !== "all" || accessibleOnly) && (
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => {
                    setQuery("");
                    setSelectedCategory("all");
                    setAccessibleOnly(false);
                  }}
                >
                  Reset filters
                </button>
              )}
            </div>

            {loading ? (
              <div className="stack">
                {[1, 2, 3].map((n) => (
                  <div key={n} className="skeleton" style={{ height: "78px", borderRadius: "12px" }} />
                ))}
              </div>
            ) : locations.length === 0 ? (
              <div className="card stack">
                <p style={{ margin: 0, fontWeight: 600 }}>No places match your current filters.</p>
                <p className="muted" style={{ margin: 0 }}>
                  Try searching with a shorter keyword, clearing category filters, or turning off
                  the accessibility filter (places with unverified accessibility are excluded when
                  that filter is active).
                </p>
              </div>
            ) : (
              <div className="results-list" role="list">
                {locations.map((loc) => {
                  const isSelected = selectedLoc?.id === loc.id;
                  return (
                    <div key={loc.id} role="listitem">
                      <button
                        type="button"
                        aria-pressed={isSelected}
                        className={`location-item ${isSelected ? "selected" : ""}`}
                        onClick={() => handleSelect(loc)}
                      >
                        <div className="row" style={{ justifyContent: "space-between", alignItems: "flex-start" }}>
                          <div className="row" style={{ flex: 1, minWidth: 0 }}>
                            <span className="cat-icon-box">
                              <CategoryIcon category={loc.category} />
                            </span>
                            <div style={{ minWidth: 0 }}>
                              <strong style={{ display: "block" }}>{loc.name}</strong>
                              <div className="muted" style={{ fontSize: "0.82rem" }}>
                                {loc.category.replaceAll("_", " ")}
                                {loc.building ? ` · ${loc.building}` : ""}
                                {loc.room ? ` · Room ${loc.room}` : ""}
                              </div>
                            </div>
                          </div>
                          <DataStatusBadge status={loc.data_status} />
                        </div>
                        {loc.aliases.length > 0 && (
                          <div className="muted" style={{ fontSize: "0.76rem", marginTop: "0.35rem" }}>
                            Aliases: {loc.aliases.join(", ")}
                          </div>
                        )}
                      </button>
                    </div>
                  );
                })}
              </div>
            )}
          </section>

          <section className={`stack sticky-map-column ${mobileView === "list" ? "mobile-hidden" : ""}`}>
            {campus ? (
              <CampusMap
                centerLat={campus.center_lat}
                centerLng={campus.center_lng}
                zoom={campus.default_zoom}
                tileUrl={campus.tile_url}
                tileAttribution={campus.tile_attribution}
                locations={locations}
                selectedLocationId={selectedLoc?.id}
                onSelectLocation={handleSelect}
                mapLayers={campus.map_layers}
                ariaLabel="Campus search results map"
              />
            ) : (
              <div className="card">Loading map...</div>
            )}

            {selectedLoc && campusId && (
              <article className="card stack" aria-live="polite">
                <div className="row" style={{ justifyContent: "space-between", alignItems: "flex-start" }}>
                  <div className="row">
                    <span className="cat-icon-box">
                      <CategoryIcon category={selectedLoc.category} />
                    </span>
                    <div>
                      <h2 style={{ fontSize: "1.15rem", marginBottom: "0.15rem" }}>
                        {selectedLoc.name}
                      </h2>
                      <div className="muted">
                        {[
                          selectedLoc.category.replaceAll("_", " "),
                          selectedLoc.building,
                          selectedLoc.floor,
                          selectedLoc.room,
                        ]
                          .filter(Boolean)
                          .join(" · ")}
                      </div>
                    </div>
                  </div>
                  <DataStatusBadge status={selectedLoc.data_status} />
                </div>

                {selectedLoc.description && (
                  <p style={{ margin: 0 }}>{selectedLoc.description}</p>
                )}

                <div className="row">
                  <Link
                    to={`/campus/${campusId}/places/${selectedLoc.id}`}
                    className="btn btn-primary btn-sm"
                  >
                    View full details
                  </Link>
                  <Link
                    to={`/campus/${campusId}/directions?to=${encodeURIComponent(selectedLoc.id)}`}
                    className="btn btn-secondary btn-sm"
                  >
                    <Navigation size={14} aria-hidden="true" />
                    <span>Directions here</span>
                  </Link>
                </div>
              </article>
            )}
          </section>
        </div>
      </div>
    </Layout>
  );
}
