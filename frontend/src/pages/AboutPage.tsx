import { Link } from "react-router-dom";
import { Layout } from "../components/Layout";

export function AboutPage() {
  return (
    <Layout>
      <div className="stack">
        <section className="card stack">
          <h1>About CampusWay</h1>
          <p style={{ margin: 0 }}>
            CampusWay is an open, multi-institution campus navigation platform designed for colleges
            and universities in India and globally—including technical institutes, multi-campus
            universities, and independent colleges. CampusWay is not affiliated with any specific
            institution; each institution manages its own campus dataset, branding, and verification
            metadata.
          </p>
          <div className="banner banner-info">
            <div>
              <strong>Data Honesty & Privacy:</strong> CampusWay clearly distinguishes{" "}
              <em>Verified</em>, <em>Approximate</em>, <em>Unverified</em>, and <em>Demo/Mock</em>{" "}
              data. Browser geolocation is requested only when you click &ldquo;Use my location&rdquo;
              and is never stored in location history.
            </div>
          </div>
        </section>

        <section className="card stack">
          <h2>Supported Data Import Formats</h2>
          <p className="muted" style={{ margin: 0 }}>
            Administrators can onboard a campus without editing source code using the{" "}
            <Link to="/admin">Admin Import Wizard</Link>.
          </p>

          <div className="stack">
            <div>
              <h3>1. CSV Locations Contract</h3>
              <p className="muted" style={{ marginBottom: "0.4rem" }}>
                Required: <code>id, name, latitude, longitude</code>. Optional:{" "}
                <code>
                  category, description, aliases, building, floor, room, opening_hours,
                  wheelchair_accessible, status, source, license, data_status, is_popular
                </code>
                . Column names can also be remapped during upload.
              </p>
              <pre style={{ background: "#f1f5f9", padding: "0.75rem", borderRadius: "8px", overflowX: "auto", fontSize: "0.82rem" }}>
{`id,name,category,description,latitude,longitude,aliases,building,floor,room,wheelchair_accessible,status,source,data_status
lib-01,Central Library,library,Main reading complex,28.5450,77.1926,Reading Hall;Library,Library Block,Ground,G-01,true,active,Estates Survey,verified`}
              </pre>
            </div>

            <div>
              <h3>2. GeoJSON (Locations & Path Overlays)</h3>
              <p className="muted" style={{ marginBottom: "0.4rem" }}>
                Uses standard RFC 7946 <code>[longitude, latitude]</code> coordinate order.{" "}
                <code>Point</code> features import as searchable locations; <code>LineString</code>{" "}
                features with path metadata (<code>feature_kind: &quot;path&quot;</code>,{" "}
                <code>highway</code>, or <code>wheelchair_accessible</code>) generate walkable
                graph nodes and edges automatically, plus an overlay layer.
              </p>
              <pre style={{ background: "#f1f5f9", padding: "0.75rem", borderRadius: "8px", overflowX: "auto", fontSize: "0.82rem" }}>
{`{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "id": "main-gate",
      "properties": { "name": "Main Gate", "category": "entrance", "wheelchair_accessible": true },
      "geometry": { "type": "Point", "coordinates": [77.1910, 28.5440] }
    }
  ]
}`}
              </pre>
            </div>

            <div>
              <h3>3. Route Network JSON (Walkable Graph)</h3>
              <p className="muted" style={{ marginBottom: "0.4rem" }}>
                Explicit graph of <code>nodes[]</code> and <code>edges[]</code> for Dijkstra
                shortest-path routing with accessibility and surface attributes.
              </p>
              <pre style={{ background: "#f1f5f9", padding: "0.75rem", borderRadius: "8px", overflowX: "auto", fontSize: "0.82rem" }}>
{`{
  "nodes": [
    { "id": "n1", "latitude": 28.5440, "longitude": 77.1910, "label": "Main Gate", "wheelchair_accessible": true },
    { "id": "n2", "latitude": 28.5450, "longitude": 77.1926, "label": "Library Plaza", "wheelchair_accessible": true }
  ],
  "edges": [
    { "id": "e1", "from_node": "n1", "to_node": "n2", "bidirectional": true, "wheelchair_accessible": true, "surface_type": "paved" }
  ]
}`}
              </pre>
            </div>

            <div>
              <h3>4. KML (Placemarks) & Image/PDF Maps</h3>
              <p className="muted" style={{ margin: 0 }}>
                Standard KML <code>Point</code> and <code>LineString</code> Placemarks are supported
                (with XML entity declarations rejected for security).{" "}
                <strong>PDF, SVG, and raster image maps</strong> are not automatically
                georeferenced or routable—they must first be georeferenced and digitized into
                GeoJSON, CSV, KML, or Route Network JSON before accurate placement and routing.
              </p>
            </div>
          </div>
        </section>

        <section className="card stack">
          <h2>Map Attribution & Support</h2>
          <p className="muted" style={{ margin: 0 }}>
            Default base map tiles are served via OpenStreetMap-compatible tile endpoints with
            visible attribution (© OpenStreetMap contributors). For campus onboarding assistance,
            corrupted map data reports, or accessibility corrections, contact your campus GIS/estates
            administrator or the CampusWay maintainers via the repository issue tracker.
          </p>
        </section>
      </div>
    </Layout>
  );
}
