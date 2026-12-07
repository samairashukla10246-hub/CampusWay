import { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  FileUp,
  LogOut,
  Plus,
  ShieldCheck,
  Trash2,
  X,
} from "lucide-react";
import { api } from "../api";
import type {
  AdminSession,
  AuditLog,
  CampusLocation,
  DataStatus,
  ImportJob,
  Institution,
} from "../types";
import { Layout } from "../components/Layout";
import { DataStatusBadge } from "../components/DataStatusBadge";

function slugify(value: string): string {
  return value
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 80);
}

export function AdminPage() {
  const [session, setSession] = useState<AdminSession | null>(null);
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [loginError, setLoginError] = useState<string | null>(null);
  const [loggingIn, setLoggingIn] = useState(false);

  const [institutions, setInstitutions] = useState<Institution[]>([]);
  const [selectedCampusId, setSelectedCampusId] = useState<string>("");
  const [activeTab, setActiveTab] = useState<"setup" | "locations" | "import" | "audit">("import");

  const [locations, setLocations] = useState<CampusLocation[]>([]);
  const [imports, setImports] = useState<ImportJob[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [feedback, setFeedback] = useState<{ type: "success" | "danger"; text: string } | null>(
    null
  );

  // Create Institution Form
  const [instName, setInstName] = useState("");
  const [instSlug, setInstSlug] = useState("");
  const [instSlugTouched, setInstSlugTouched] = useState(false);
  const [instShort, setInstShort] = useState("");
  const [instPrimary, setInstPrimary] = useState("#0F4C5C");
  const [instAccent, setInstAccent] = useState("#D97706");
  const [instDesc, setInstDesc] = useState("");
  const [instDemo, setInstDemo] = useState(false);

  // Create Campus Form
  const [campusInstId, setCampusInstId] = useState("");
  const [campusName, setCampusName] = useState("");
  const [campusSlug, setCampusSlug] = useState("");
  const [campusSlugTouched, setCampusSlugTouched] = useState(false);
  const [campusCity, setCampusCity] = useState("");
  const [campusState, setCampusState] = useState("");
  const [campusStatus, setCampusStatus] = useState<DataStatus>("unverified");
  const [campusSource, setCampusSource] = useState("");
  const [campusLicense, setCampusLicense] = useState("");

  // Create Location Form
  const [locName, setLocName] = useState("");
  const [locExtId, setLocExtId] = useState("");
  const [locCategory, setLocCategory] = useState("academic");
  const [locLat, setLocLat] = useState("");
  const [locLng, setLocLng] = useState("");
  const [locBuilding, setLocBuilding] = useState("");
  const [locFloor, setLocFloor] = useState("");
  const [locRoom, setLocRoom] = useState("");
  const [locAccessible, setLocAccessible] = useState<"unknown" | "true" | "false">("unknown");
  const [locDataStatus, setLocDataStatus] = useState<DataStatus>("unverified");
  const [locSource, setLocSource] = useState("");

  // Import Wizard Form
  const [importFile, setImportFile] = useState<File | null>(null);
  const [importFormat, setImportFormat] = useState<"csv" | "geojson" | "route_network" | "kml">(
    "csv"
  );
  const [importSource, setImportSource] = useState("");
  const [importLicense, setImportLicense] = useState("");
  const [importDataStatus, setImportDataStatus] = useState<DataStatus>("unverified");
  const [mapNameCol, setMapNameCol] = useState("");
  const [mapLatCol, setMapLatCol] = useState("");
  const [mapLngCol, setMapLngCol] = useState("");
  const [previewJob, setPreviewJob] = useState<ImportJob | null>(null);
  const [allowPartial, setAllowPartial] = useState(false);
  const [busyImport, setBusyImport] = useState(false);

  const loadAdminData = async () => {
    const insts = await api.adminListInstitutions();
    setInstitutions(insts);
    if (insts.length > 0 && !campusInstId) {
      setCampusInstId(insts[0].id);
    }
    const allCampuses = insts.flatMap((i) => i.campuses);
    if (allCampuses.length > 0 && !selectedCampusId) {
      setSelectedCampusId(allCampuses[0].id);
    }
  };

  useEffect(() => {
    api
      .adminMe()
      .then(async (me) => {
        setSession(me);
        await loadAdminData();
      })
      .catch(() => {
        setSession(null);
      })
      .finally(() => {
        setCheckingAuth(false);
      });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!session || !selectedCampusId) return;
    Promise.all([
      api.adminListLocations(selectedCampusId),
      api.adminListImports(selectedCampusId),
      api.adminListAuditLogs(selectedCampusId),
    ])
      .then(([locs, imps, logs]) => {
        setLocations(locs);
        setImports(imps);
        setAuditLogs(logs);
      })
      .catch(() => {});
  }, [session, selectedCampusId]);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoginError(null);
    setLoggingIn(true);
    try {
      const s = await api.adminLogin(username.trim(), password);
      setSession(s);
      setPassword("");
      await loadAdminData();
    } catch (err) {
      setLoginError(err instanceof Error ? err.message : "Login failed.");
    } finally {
      setLoggingIn(false);
    }
  };

  const handleLogout = async () => {
    await api.adminLogout();
    setSession(null);
    setPreviewJob(null);
  };

  const handleCreateInstitution = async (e: React.FormEvent) => {
    e.preventDefault();
    setFeedback(null);
    try {
      const created = await api.adminCreateInstitution({
        name: instName.trim(),
        slug: instSlug.trim(),
        short_name: instShort.trim() || undefined,
        primary_color: instPrimary,
        accent_color: instAccent,
        description: instDesc.trim() || undefined,
        is_demo: instDemo,
      });
      setFeedback({ type: "success", text: `Institution '${created.name}' created.` });
      setInstName("");
      setInstSlug("");
      setInstSlugTouched(false);
      setInstShort("");
      setInstDesc("");
      await loadAdminData();
      setCampusInstId(created.id);
    } catch (err) {
      setFeedback({
        type: "danger",
        text: err instanceof Error ? err.message : "Failed to create institution.",
      });
    }
  };

  const handleCreateCampus = async (e: React.FormEvent) => {
    e.preventDefault();
    setFeedback(null);
    try {
      const created = await api.adminCreateCampus({
        institution_id: campusInstId,
        name: campusName.trim(),
        slug: campusSlug.trim(),
        city: campusCity.trim() || undefined,
        state: campusState.trim() || undefined,
        country: "India",
        default_zoom: 16,
        tile_url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        tile_attribution: "© OpenStreetMap contributors",
        data_status: campusStatus,
        source: campusSource.trim() || undefined,
        license: campusLicense.trim() || undefined,
        is_demo: false,
      });
      setFeedback({ type: "success", text: `Campus '${created.name}' created.` });
      setCampusName("");
      setCampusSlug("");
      setCampusSlugTouched(false);
      setCampusCity("");
      setCampusState("");
      await loadAdminData();
      setSelectedCampusId(created.id);
    } catch (err) {
      setFeedback({
        type: "danger",
        text: err instanceof Error ? err.message : "Failed to create campus.",
      });
    }
  };

  const handleCreateLocation = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCampusId) return;
    setFeedback(null);
    try {
      const lat = Number(locLat);
      const lng = Number(locLng);
      if (Number.isNaN(lat) || Number.isNaN(lng)) {
        setFeedback({ type: "danger", text: "Latitude and longitude must be valid numbers." });
        return;
      }
      await api.adminCreateLocation(selectedCampusId, {
        external_id: locExtId.trim() || undefined,
        name: locName.trim(),
        aliases: [],
        category: locCategory.trim() || "general",
        latitude: lat,
        longitude: lng,
        building: locBuilding.trim() || undefined,
        floor: locFloor.trim() || undefined,
        room: locRoom.trim() || undefined,
        wheelchair_accessible:
          locAccessible === "true" ? true : locAccessible === "false" ? false : null,
        status: "active",
        source: locSource.trim() || undefined,
        data_status: locDataStatus,
        is_popular: false,
      });
      setFeedback({ type: "success", text: `Added location '${locName.trim()}'.` });
      setLocName("");
      setLocExtId("");
      setLocLat("");
      setLocLng("");
      setLocBuilding("");
      setLocFloor("");
      setLocRoom("");
      const locs = await api.adminListLocations(selectedCampusId);
      setLocations(locs);
    } catch (err) {
      setFeedback({
        type: "danger",
        text: err instanceof Error ? err.message : "Failed to add location.",
      });
    }
  };

  const handleDeleteLocation = async (loc: CampusLocation) => {
    if (!selectedCampusId) return;
    setFeedback(null);
    try {
      await api.adminDeleteLocation(selectedCampusId, loc.id);
      setLocations((prev) => prev.filter((x) => x.id !== loc.id));
      setFeedback({ type: "success", text: `Removed '${loc.name}'.` });
    } catch (err) {
      setFeedback({
        type: "danger",
        text: err instanceof Error ? err.message : "Failed to delete location.",
      });
    }
  };

  const handlePreviewImport = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCampusId || !importFile) {
      setFeedback({ type: "danger", text: "Select a campus and a file to preview." });
      return;
    }
    setFeedback(null);
    setBusyImport(true);
    try {
      const fd = new FormData();
      fd.append("file", importFile);
      fd.append("format", importFormat);
      if (importSource.trim()) fd.append("source", importSource.trim());
      if (importLicense.trim()) fd.append("license", importLicense.trim());
      fd.append("data_status", importDataStatus);

      const mapping: Record<string, string> = {};
      if (mapNameCol.trim()) mapping.name = mapNameCol.trim();
      if (mapLatCol.trim()) mapping.latitude = mapLatCol.trim();
      if (mapLngCol.trim()) mapping.longitude = mapLngCol.trim();
      if (Object.keys(mapping).length > 0) {
        fd.append("field_mapping_json", JSON.stringify(mapping));
      }

      const job = await api.adminPreviewImport(selectedCampusId, fd);
      setPreviewJob(job);
      setAllowPartial(false);
      const imps = await api.adminListImports(selectedCampusId);
      setImports(imps);
    } catch (err) {
      setFeedback({
        type: "danger",
        text: err instanceof Error ? err.message : "Failed to parse import file.",
      });
    } finally {
      setBusyImport(false);
    }
  };

  const handlePublishImport = async () => {
    if (!selectedCampusId || !previewJob) return;
    setFeedback(null);
    setBusyImport(true);
    try {
      const published = await api.adminPublishImport(selectedCampusId, previewJob.id, allowPartial);
      setPreviewJob(published);
      setFeedback({
        type: "success",
        text: `Published import '${published.filename}' to campus.`,
      });
      const [locs, imps, logs] = await Promise.all([
        api.adminListLocations(selectedCampusId),
        api.adminListImports(selectedCampusId),
        api.adminListAuditLogs(selectedCampusId),
      ]);
      setLocations(locs);
      setImports(imps);
      setAuditLogs(logs);
    } catch (err) {
      setFeedback({
        type: "danger",
        text: err instanceof Error ? err.message : "Failed to publish import.",
      });
    } finally {
      setBusyImport(false);
    }
  };

  if (checkingAuth) {
    return (
      <Layout>
        <div className="card" role="status">
          Checking administrator session...
        </div>
      </Layout>
    );
  }

  if (!session) {
    return (
      <Layout>
        <div className="card stack" style={{ maxWidth: "460px", margin: "2rem auto" }}>
          <div className="row">
            <span className="cat-icon-box">
              <ShieldCheck size={20} aria-hidden="true" />
            </span>
            <div>
              <h1 style={{ fontSize: "1.35rem", margin: 0 }}>Campus Administrator Sign In</h1>
              <span className="muted" style={{ fontSize: "0.82rem" }}>
                Protected workspace for onboarding & data imports
              </span>
            </div>
          </div>
          <p className="muted" style={{ margin: 0 }}>
            Sign in with your configured backend administrator credentials (see{" "}
            <code>ADMIN_BOOTSTRAP_USERNAME</code> and <code>ADMIN_BOOTSTRAP_PASSWORD</code> in
            backend configuration).
          </p>

          {loginError && (
            <div className="banner banner-danger" role="alert">
              <div className="banner-body">{loginError}</div>
            </div>
          )}

          <form onSubmit={handleLogin} className="stack">
            <div className="field">
              <label htmlFor="admin-username">Username</label>
              <input
                id="admin-username"
                className="input"
                autoComplete="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="admin-password">Password</label>
              <input
                id="admin-password"
                type="password"
                className="input"
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>
            <button type="submit" className="btn btn-primary" disabled={loggingIn}>
              {loggingIn ? "Signing in..." : "Sign in"}
            </button>
          </form>
        </div>
      </Layout>
    );
  }

  const allCampuses = institutions.flatMap((inst) =>
    inst.campuses.map((c) => ({ ...c, institutionName: inst.name }))
  );

  const previewErrors = (previewJob?.errors_json || []).filter((e) => e.severity === "error");
  const importStep = !previewJob ? 1 : previewJob.status === "published" ? 3 : 2;

  return (
    <Layout>
      <div className="stack">
        <div className="row" style={{ justifyContent: "space-between" }}>
          <div>
            <h1 style={{ marginBottom: "0.2rem" }}>Campus Administration</h1>
            <p className="muted" style={{ margin: 0 }}>
              Signed in as <strong>{session.username}</strong> ({session.role})
            </p>
          </div>
          <button type="button" className="btn btn-secondary btn-sm" onClick={handleLogout}>
            <LogOut size={15} aria-hidden="true" />
            <span>Sign out</span>
          </button>
        </div>

        <section className="card row" style={{ justifyContent: "space-between", alignItems: "flex-end" }}>
          <div className="field" style={{ minWidth: "280px", flex: 1 }}>
            <label htmlFor="admin-campus-select">Active campus workspace</label>
            <select
              id="admin-campus-select"
              className="select"
              value={selectedCampusId}
              onChange={(e) => {
                setSelectedCampusId(e.target.value);
                setPreviewJob(null);
              }}
            >
              {allCampuses.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.institutionName} — {c.name}
                </option>
              ))}
            </select>
          </div>

          <div className="segmented" role="tablist" aria-label="Admin sections">
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === "import"}
              className={`segmented-btn ${activeTab === "import" ? "active" : ""}`}
              onClick={() => setActiveTab("import")}
            >
              <FileUp size={15} aria-hidden="true" />
              <span>Import Map & Data</span>
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === "locations"}
              className={`segmented-btn ${activeTab === "locations" ? "active" : ""}`}
              onClick={() => setActiveTab("locations")}
            >
              <span>Locations ({locations.length})</span>
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === "setup"}
              className={`segmented-btn ${activeTab === "setup" ? "active" : ""}`}
              onClick={() => setActiveTab("setup")}
            >
              <Plus size={15} aria-hidden="true" />
              <span>Institutions & Campuses</span>
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === "audit"}
              className={`segmented-btn ${activeTab === "audit" ? "active" : ""}`}
              onClick={() => setActiveTab("audit")}
            >
              <span>Audit Log</span>
            </button>
          </div>
        </section>

        {feedback && (
          <div
            className={`banner ${feedback.type === "success" ? "banner-success" : "banner-danger"}`}
            role="status"
          >
            <div className="banner-body">
              {feedback.type === "success" ? (
                <CheckCircle2 size={18} aria-hidden="true" />
              ) : (
                <AlertTriangle size={18} aria-hidden="true" />
              )}
              <span>{feedback.text}</span>
            </div>
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              aria-label="Dismiss notification"
              onClick={() => setFeedback(null)}
            >
              <X size={15} aria-hidden="true" />
            </button>
          </div>
        )}

        {activeTab === "import" && (
          <div className="stack">
            <div className="stepper" aria-label="Import workflow progress">
              <div className={`stepper-step ${importStep > 1 ? "done" : "active"}`}>
                <span className="stepper-num">1</span>
                <span>Upload & Set Provenance</span>
              </div>
              <div className={`stepper-step ${importStep === 2 ? "active" : importStep > 2 ? "done" : ""}`}>
                <span className="stepper-num">2</span>
                <span>Inspect Validation Preview</span>
              </div>
              <div className={`stepper-step ${importStep === 3 ? "done" : ""}`}>
                <span className="stepper-num">3</span>
                <span>Published to Campus</span>
              </div>
            </div>

            <div className="grid-2">
              <section className="card stack">
                <h2 style={{ fontSize: "1.15rem", margin: 0 }}>
                  1. Upload & Validate Campus Data
                </h2>
                <p className="muted" style={{ margin: 0 }}>
                  Supported formats: <strong>CSV</strong> (locations), <strong>GeoJSON</strong>{" "}
                  (points, paths, overlays), <strong>Route Network JSON</strong> (nodes & edges),
                  and <strong>KML</strong>. PDF/SVG/raster images are rejected unless first
                  georeferenced and digitized.
                </p>

                <form onSubmit={handlePreviewImport} className="stack">
                  <div className="field">
                    <label htmlFor="import-format">Format</label>
                    <select
                      id="import-format"
                      className="select"
                      value={importFormat}
                      onChange={(e) =>
                        setImportFormat(
                          e.target.value as "csv" | "geojson" | "route_network" | "kml"
                        )
                      }
                    >
                      <option value="csv">CSV Locations</option>
                      <option value="geojson">GeoJSON (Points / Paths / Polygons)</option>
                      <option value="route_network">Route Network JSON (Nodes & Edges)</option>
                      <option value="kml">KML Placemarks</option>
                    </select>
                  </div>

                  <div className="field">
                    <label htmlFor="import-file">Select file</label>
                    <input
                      id="import-file"
                      type="file"
                      className="input"
                      accept=".csv,.geojson,.json,.kml"
                      onChange={(e) => setImportFile(e.target.files?.[0] || null)}
                      required
                    />
                  </div>

                  <div className="grid-2" style={{ gap: "0.75rem" }}>
                    <div className="field">
                      <label htmlFor="import-source">Data source</label>
                      <input
                        id="import-source"
                        className="input"
                        placeholder="e.g., Campus Estates Survey 2026"
                        value={importSource}
                        onChange={(e) => setImportSource(e.target.value)}
                      />
                    </div>
                    <div className="field">
                      <label htmlFor="import-license">License / attribution</label>
                      <input
                        id="import-license"
                        className="input"
                        placeholder="e.g., ODbL / CC-BY-4.0 / Internal"
                        value={importLicense}
                        onChange={(e) => setImportLicense(e.target.value)}
                      />
                    </div>
                  </div>

                  <div className="field">
                    <label htmlFor="import-data-status">Verification status</label>
                    <select
                      id="import-data-status"
                      className="select"
                      value={importDataStatus}
                      onChange={(e) => setImportDataStatus(e.target.value as DataStatus)}
                    >
                      <option value="unverified">Unverified (awaiting review)</option>
                      <option value="approximate">Approximate</option>
                      <option value="verified">Verified (surveyed / official)</option>
                      <option value="mock">Mock / Demo sample</option>
                    </select>
                  </div>

                  {importFormat === "csv" && (
                    <details>
                      <summary style={{ cursor: "pointer", fontWeight: 600, fontSize: "0.88rem" }}>
                        Optional CSV column mapping (if headers differ)
                      </summary>
                      <div className="grid-3" style={{ marginTop: "0.65rem" }}>
                        <div className="field">
                          <label htmlFor="map-name">Name column</label>
                          <input
                            id="map-name"
                            className="input"
                            placeholder="name"
                            value={mapNameCol}
                            onChange={(e) => setMapNameCol(e.target.value)}
                          />
                        </div>
                        <div className="field">
                          <label htmlFor="map-lat">Latitude column</label>
                          <input
                            id="map-lat"
                            className="input"
                            placeholder="latitude"
                            value={mapLatCol}
                            onChange={(e) => setMapLatCol(e.target.value)}
                          />
                        </div>
                        <div className="field">
                          <label htmlFor="map-lng">Longitude column</label>
                          <input
                            id="map-lng"
                            className="input"
                            placeholder="longitude"
                            value={mapLngCol}
                            onChange={(e) => setMapLngCol(e.target.value)}
                          />
                        </div>
                      </div>
                    </details>
                  )}

                  <button type="submit" className="btn btn-primary" disabled={busyImport}>
                    {busyImport ? "Validating..." : "Preview & Validate"}
                  </button>
                </form>
              </section>

              <section className="card stack">
                <h2 style={{ fontSize: "1.15rem", margin: 0 }}>2. Preview & Publish</h2>
                {!previewJob ? (
                  <p className="muted" style={{ margin: 0 }}>
                    Upload a file on the left to inspect detected features, categories, duplicate
                    IDs, and coordinate validation errors before publishing to the live campus.
                  </p>
                ) : (
                  <div className="stack">
                    <div className="row" style={{ justifyContent: "space-between" }}>
                      <strong>{previewJob.filename}</strong>
                      <DataStatusBadge status={previewJob.data_status} />
                    </div>
                    <div className="muted" style={{ fontSize: "0.85rem" }}>
                      Status: <strong>{previewJob.status}</strong> · CRS:{" "}
                      {previewJob.summary_json.crs_note}
                    </div>

                    <div className="grid-3" style={{ gap: "0.55rem" }}>
                      <div className="stat-tile">
                        <span className="stat-label">Valid Locations</span>
                        <span className="stat-value">
                          {previewJob.summary_json.valid_locations ?? 0}
                        </span>
                      </div>
                      <div className="stat-tile">
                        <span className="stat-label">Nodes / Edges</span>
                        <span className="stat-value">
                          {previewJob.summary_json.valid_nodes ?? 0} /{" "}
                          {previewJob.summary_json.valid_edges ?? 0}
                        </span>
                      </div>
                      <div className="stat-tile">
                        <span className="stat-label">Invalid / Dup</span>
                        <span className="stat-value">
                          {previewJob.summary_json.skipped_or_invalid ?? 0} (
                          {previewJob.summary_json.duplicate_ids ?? 0})
                        </span>
                      </div>
                    </div>

                    {previewJob.errors_json.length > 0 && (
                      <div className="table-wrap" style={{ maxHeight: "200px", overflowY: "auto" }}>
                        <table className="data-table">
                          <thead>
                            <tr>
                              <th>Item</th>
                              <th>Field</th>
                              <th>Issue</th>
                            </tr>
                          </thead>
                          <tbody>
                            {previewJob.errors_json.map((err, idx) => (
                              <tr key={idx}>
                                <td>{err.row_or_feature}</td>
                                <td>{err.field || "—"}</td>
                                <td>
                                  <span
                                    className={`badge ${
                                      err.severity === "error"
                                        ? "badge-danger"
                                        : "badge-approximate"
                                    }`}
                                  >
                                    {err.severity}
                                  </span>{" "}
                                  {err.message}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}

                    {previewJob.status === "preview" && (
                      <div className="stack">
                        {previewErrors.length > 0 && (
                          <label className="checkbox-label">
                            <input
                              type="checkbox"
                              checked={allowPartial}
                              onChange={(e) => setAllowPartial(e.target.checked)}
                            />
                            <span>
                              Publish valid records only and skip {previewErrors.length} invalid
                              item(s)
                            </span>
                          </label>
                        )}
                        <button
                          type="button"
                          className="btn btn-accent"
                          disabled={busyImport || (previewErrors.length > 0 && !allowPartial)}
                          onClick={handlePublishImport}
                        >
                          Confirm & Publish to Campus
                        </button>
                      </div>
                    )}
                  </div>
                )}
              </section>
            </div>

            <section className="card stack">
              <h2 style={{ fontSize: "1.1rem", margin: 0 }}>Import History</h2>
              {imports.length === 0 ? (
                <p className="muted" style={{ margin: 0 }}>
                  No imports recorded for this campus yet.
                </p>
              ) : (
                <div className="table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>File</th>
                        <th>Format</th>
                        <th>Status</th>
                        <th>Valid</th>
                        <th>Invalid</th>
                        <th>Source</th>
                      </tr>
                    </thead>
                    <tbody>
                      {imports.map((j) => (
                        <tr key={j.id}>
                          <td>{j.filename}</td>
                          <td>{j.format}</td>
                          <td>{j.status}</td>
                          <td className="tabular-nums">
                            {(j.summary_json.valid_locations ?? 0) +
                              (j.summary_json.valid_edges ?? 0)}
                          </td>
                          <td className="tabular-nums">
                            {j.summary_json.skipped_or_invalid ?? 0}
                          </td>
                          <td>{j.source || "—"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </div>
        )}

        {activeTab === "locations" && (
          <div className="grid-2">
            <section className="card stack">
              <h2 style={{ fontSize: "1.1rem", margin: 0 }}>Add Location Manually</h2>
              <form onSubmit={handleCreateLocation} className="stack">
                <div className="grid-2" style={{ gap: "0.75rem" }}>
                  <div className="field">
                    <label htmlFor="loc-name">Name *</label>
                    <input
                      id="loc-name"
                      className="input"
                      value={locName}
                      onChange={(e) => setLocName(e.target.value)}
                      required
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="loc-ext-id">External ID</label>
                    <input
                      id="loc-ext-id"
                      className="input"
                      placeholder="e.g., main-auditorium"
                      value={locExtId}
                      onChange={(e) => setLocExtId(e.target.value)}
                    />
                  </div>
                </div>

                <div className="grid-3" style={{ gap: "0.75rem" }}>
                  <div className="field">
                    <label htmlFor="loc-cat">Category</label>
                    <input
                      id="loc-cat"
                      className="input"
                      value={locCategory}
                      onChange={(e) => setLocCategory(e.target.value)}
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="loc-lat">Latitude *</label>
                    <input
                      id="loc-lat"
                      className="input"
                      value={locLat}
                      onChange={(e) => setLocLat(e.target.value)}
                      required
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="loc-lng">Longitude *</label>
                    <input
                      id="loc-lng"
                      className="input"
                      value={locLng}
                      onChange={(e) => setLocLng(e.target.value)}
                      required
                    />
                  </div>
                </div>

                <div className="grid-3" style={{ gap: "0.75rem" }}>
                  <div className="field">
                    <label htmlFor="loc-bldg">Building</label>
                    <input
                      id="loc-bldg"
                      className="input"
                      value={locBuilding}
                      onChange={(e) => setLocBuilding(e.target.value)}
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="loc-floor">Floor</label>
                    <input
                      id="loc-floor"
                      className="input"
                      value={locFloor}
                      onChange={(e) => setLocFloor(e.target.value)}
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="loc-room">Room</label>
                    <input
                      id="loc-room"
                      className="input"
                      value={locRoom}
                      onChange={(e) => setLocRoom(e.target.value)}
                    />
                  </div>
                </div>

                <div className="grid-3" style={{ gap: "0.75rem" }}>
                  <div className="field">
                    <label htmlFor="loc-acc">Wheelchair access</label>
                    <select
                      id="loc-acc"
                      className="select"
                      value={locAccessible}
                      onChange={(e) =>
                        setLocAccessible(e.target.value as "unknown" | "true" | "false")
                      }
                    >
                      <option value="unknown">Unknown</option>
                      <option value="true">Accessible</option>
                      <option value="false">Not step-free</option>
                    </select>
                  </div>
                  <div className="field">
                    <label htmlFor="loc-ds">Data status</label>
                    <select
                      id="loc-ds"
                      className="select"
                      value={locDataStatus}
                      onChange={(e) => setLocDataStatus(e.target.value as DataStatus)}
                    >
                      <option value="unverified">Unverified</option>
                      <option value="approximate">Approximate</option>
                      <option value="verified">Verified</option>
                      <option value="mock">Mock</option>
                    </select>
                  </div>
                  <div className="field">
                    <label htmlFor="loc-src">Source</label>
                    <input
                      id="loc-src"
                      className="input"
                      value={locSource}
                      onChange={(e) => setLocSource(e.target.value)}
                    />
                  </div>
                </div>

                <button type="submit" className="btn btn-primary">
                  Save Location
                </button>
              </form>
            </section>

            <section className="card stack">
              <h2 style={{ fontSize: "1.1rem", margin: 0 }}>
                Campus Locations ({locations.length})
              </h2>
              <div className="table-wrap" style={{ maxHeight: "460px", overflowY: "auto" }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Name</th>
                      <th>Category</th>
                      <th>Status</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {locations.map((loc) => (
                      <tr key={loc.id}>
                        <td>
                          <strong>{loc.name}</strong>
                          <div className="muted tabular-nums" style={{ fontSize: "0.78rem" }}>
                            {loc.latitude.toFixed(5)}, {loc.longitude.toFixed(5)}
                          </div>
                        </td>
                        <td>{loc.category}</td>
                        <td>
                          <DataStatusBadge status={loc.data_status} />
                        </td>
                        <td>
                          <button
                            type="button"
                            className="btn btn-danger btn-sm"
                            onClick={() => handleDeleteLocation(loc)}
                            aria-label={`Delete ${loc.name}`}
                          >
                            <Trash2 size={14} aria-hidden="true" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          </div>
        )}

        {activeTab === "setup" && (
          <div className="grid-2">
            <section className="card stack">
              <h2 style={{ fontSize: "1.1rem", margin: 0 }}>Create Institution</h2>
              <form onSubmit={handleCreateInstitution} className="stack">
                <div className="field">
                  <label htmlFor="inst-name">Institution Name *</label>
                  <input
                    id="inst-name"
                    className="input"
                    placeholder="e.g., Example Institute of Technology"
                    value={instName}
                    onChange={(e) => {
                      const val = e.target.value;
                      setInstName(val);
                      if (!instSlugTouched) setInstSlug(slugify(val));
                    }}
                    required
                  />
                </div>
                <div className="grid-2" style={{ gap: "0.75rem" }}>
                  <div className="field">
                    <label htmlFor="inst-slug">URL Slug *</label>
                    <input
                      id="inst-slug"
                      className="input"
                      placeholder="e.g., example-inst"
                      pattern="^[a-z0-9-]+$"
                      value={instSlug}
                      onChange={(e) => {
                        setInstSlugTouched(true);
                        setInstSlug(e.target.value);
                      }}
                      required
                    />
                    <span className="field-hint">Lowercase letters, numbers, and hyphens.</span>
                  </div>
                  <div className="field">
                    <label htmlFor="inst-short">Short Name</label>
                    <input
                      id="inst-short"
                      className="input"
                      placeholder="e.g., EIT"
                      value={instShort}
                      onChange={(e) => setInstShort(e.target.value)}
                    />
                  </div>
                </div>
                <div className="grid-2" style={{ gap: "0.75rem" }}>
                  <div className="field">
                    <label htmlFor="inst-primary">Primary Color</label>
                    <input
                      id="inst-primary"
                      type="color"
                      className="input"
                      value={instPrimary}
                      onChange={(e) => setInstPrimary(e.target.value)}
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="inst-accent">Accent Color</label>
                    <input
                      id="inst-accent"
                      type="color"
                      className="input"
                      value={instAccent}
                      onChange={(e) => setInstAccent(e.target.value)}
                    />
                  </div>
                </div>
                <div className="field">
                  <label htmlFor="inst-desc">Description</label>
                  <textarea
                    id="inst-desc"
                    className="textarea"
                    rows={2}
                    value={instDesc}
                    onChange={(e) => setInstDesc(e.target.value)}
                  />
                </div>
                <label className="checkbox-label">
                  <input
                    type="checkbox"
                    checked={instDemo}
                    onChange={(e) => setInstDemo(e.target.checked)}
                  />
                  <span>Mark as demonstration/sample institution</span>
                </label>
                <button type="submit" className="btn btn-primary">
                  Create Institution
                </button>
              </form>
            </section>

            <section className="card stack">
              <h2 style={{ fontSize: "1.1rem", margin: 0 }}>Add Campus to Institution</h2>
              <form onSubmit={handleCreateCampus} className="stack">
                <div className="field">
                  <label htmlFor="camp-inst">Institution *</label>
                  <select
                    id="camp-inst"
                    className="select"
                    value={campusInstId}
                    onChange={(e) => setCampusInstId(e.target.value)}
                    required
                  >
                    {institutions.map((i) => (
                      <option key={i.id} value={i.id}>
                        {i.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="grid-2" style={{ gap: "0.75rem" }}>
                  <div className="field">
                    <label htmlFor="camp-name">Campus Name *</label>
                    <input
                      id="camp-name"
                      className="input"
                      placeholder="e.g., Main Campus"
                      value={campusName}
                      onChange={(e) => {
                        const val = e.target.value;
                        setCampusName(val);
                        if (!campusSlugTouched) setCampusSlug(slugify(val));
                      }}
                      required
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="camp-slug">Campus Slug *</label>
                    <input
                      id="camp-slug"
                      className="input"
                      placeholder="e.g., main-campus"
                      pattern="^[a-z0-9-]+$"
                      value={campusSlug}
                      onChange={(e) => {
                        setCampusSlugTouched(true);
                        setCampusSlug(e.target.value);
                      }}
                      required
                    />
                  </div>
                </div>
                <div className="grid-2" style={{ gap: "0.75rem" }}>
                  <div className="field">
                    <label htmlFor="camp-city">City</label>
                    <input
                      id="camp-city"
                      className="input"
                      value={campusCity}
                      onChange={(e) => setCampusCity(e.target.value)}
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="camp-state">State</label>
                    <input
                      id="camp-state"
                      className="input"
                      value={campusState}
                      onChange={(e) => setCampusState(e.target.value)}
                    />
                  </div>
                </div>
                <div className="grid-3" style={{ gap: "0.75rem" }}>
                  <div className="field">
                    <label htmlFor="camp-ds">Data status</label>
                    <select
                      id="camp-ds"
                      className="select"
                      value={campusStatus}
                      onChange={(e) => setCampusStatus(e.target.value as DataStatus)}
                    >
                      <option value="unverified">Unverified</option>
                      <option value="approximate">Approximate</option>
                      <option value="verified">Verified</option>
                    </select>
                  </div>
                  <div className="field">
                    <label htmlFor="camp-src">Source</label>
                    <input
                      id="camp-src"
                      className="input"
                      value={campusSource}
                      onChange={(e) => setCampusSource(e.target.value)}
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="camp-lic">License</label>
                    <input
                      id="camp-lic"
                      className="input"
                      value={campusLicense}
                      onChange={(e) => setCampusLicense(e.target.value)}
                    />
                  </div>
                </div>
                <button type="submit" className="btn btn-primary">
                  Create Campus
                </button>
              </form>
            </section>
          </div>
        )}

        {activeTab === "audit" && (
          <section className="card stack">
            <h2 style={{ fontSize: "1.1rem", margin: 0 }}>Recent Admin Audit Trail</h2>
            {auditLogs.length === 0 ? (
              <p className="muted" style={{ margin: 0 }}>
                No audit log entries for this campus yet.
              </p>
            ) : (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Time</th>
                      <th>Actor</th>
                      <th>Action</th>
                      <th>Target</th>
                    </tr>
                  </thead>
                  <tbody>
                    {auditLogs.map((log) => (
                      <tr key={log.id}>
                        <td>{new Date(log.created_at).toLocaleString()}</td>
                        <td>{log.actor}</td>
                        <td>{log.action}</td>
                        <td>
                          {log.target_type} ({log.target_id.slice(0, 8)})
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        )}
      </div>
    </Layout>
  );
}
