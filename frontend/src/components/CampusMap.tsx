import { useCallback, useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { Crosshair } from "lucide-react";
import type { CampusLocation, MapLayer } from "../types";

interface CampusMapProps {
  centerLat: number | null;
  centerLng: number | null;
  zoom?: number;
  tileUrl: string;
  tileAttribution: string;
  locations: CampusLocation[];
  selectedLocationId?: string | null;
  onSelectLocation?: (loc: CampusLocation) => void;
  routeGeometry?: [number, number][];
  userCoords?: { latitude: number; longitude: number } | null;
  mapLayers?: MapLayer[];
  heightClass?: string;
  ariaLabel?: string;
}

export function CampusMap({
  centerLat,
  centerLng,
  zoom = 16,
  tileUrl,
  tileAttribution,
  locations,
  selectedLocationId,
  onSelectLocation,
  routeGeometry,
  userCoords,
  mapLayers = [],
  heightClass = "",
  ariaLabel = "Interactive campus map",
}: CampusMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const tileLayerRef = useRef<L.TileLayer | null>(null);
  const markersLayerRef = useRef<L.LayerGroup | null>(null);
  const routeLayerRef = useRef<L.LayerGroup | null>(null);
  const overlayLayerRef = useRef<L.LayerGroup | null>(null);
  const markerByIdRef = useRef<Map<string, L.CircleMarker>>(new Map());

  const hasCenter = centerLat !== null && centerLng !== null;
  const fallbackLat = locations[0]?.latitude ?? 20.5937;
  const fallbackLng = locations[0]?.longitude ?? 78.9629;
  const initialLat = centerLat ?? fallbackLat;
  const initialLng = centerLng ?? fallbackLng;
  const initialZoom = hasCenter ? zoom : locations.length > 0 ? 15 : 5;

  // Initialize map once + ResizeObserver for responsive mobile view switching
  useEffect(() => {
    const el = containerRef.current;
    if (!el || mapRef.current) return;

    const map = L.map(el, {
      center: [initialLat, initialLng],
      zoom: initialZoom,
      zoomControl: true,
    });

    const tiles = L.tileLayer(tileUrl, {
      attribution: tileAttribution,
      maxZoom: 20,
    }).addTo(map);

    const overlayGroup = L.layerGroup().addTo(map);
    const routeGroup = L.layerGroup().addTo(map);
    const markersGroup = L.layerGroup().addTo(map);

    mapRef.current = map;
    tileLayerRef.current = tiles;
    overlayLayerRef.current = overlayGroup;
    routeLayerRef.current = routeGroup;
    markersLayerRef.current = markersGroup;

    let observer: ResizeObserver | null = null;
    if (typeof ResizeObserver !== "undefined") {
      observer = new ResizeObserver(() => {
        map.invalidateSize();
      });
      observer.observe(el);
    }

    return () => {
      observer?.disconnect();
      map.remove();
      mapRef.current = null;
      tileLayerRef.current = null;
      markersLayerRef.current = null;
      routeLayerRef.current = null;
      overlayLayerRef.current = null;
      markerByIdRef.current.clear();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Update tile layer or center when campus changes
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    if (tileLayerRef.current) {
      tileLayerRef.current.remove();
    }
    tileLayerRef.current = L.tileLayer(tileUrl, {
      attribution: tileAttribution,
      maxZoom: 20,
    }).addTo(map);

    if (hasCenter) {
      map.setView([centerLat as number, centerLng as number], zoom);
    }
  }, [centerLat, centerLng, zoom, tileUrl, tileAttribution, hasCenter]);

  // Render GeoJSON overlays
  useEffect(() => {
    const group = overlayLayerRef.current;
    if (!group) return;
    group.clearLayers();
    for (const layer of mapLayers) {
      if (!layer.visible_by_default || !layer.geojson_json) continue;
      try {
        L.geoJSON(layer.geojson_json as unknown as GeoJSON.GeoJsonObject, {
          style: {
            color: "#0f4c5c",
            weight: 2,
            opacity: 0.75,
            fillOpacity: 0.08,
          },
        }).addTo(group);
      } catch {
        // Ignore malformed overlay geometry safely
      }
    }
  }, [mapLayers]);

  // Render location markers
  useEffect(() => {
    const group = markersLayerRef.current;
    const map = mapRef.current;
    if (!group || !map) return;

    group.clearLayers();
    markerByIdRef.current.clear();

    for (const loc of locations) {
      const isSelected = loc.id === selectedLocationId;
      const marker = L.circleMarker([loc.latitude, loc.longitude], {
        radius: isSelected ? 10 : 7,
        color: isSelected ? "#ffffff" : "#0f172a",
        weight: isSelected ? 3 : 2,
        fillColor: isSelected ? "#d97706" : "#0f4c5c",
        fillOpacity: 0.95,
      });

      const subline = [loc.building, loc.floor, loc.room].filter(Boolean).join(" · ");
      marker.bindPopup(
        `<div><strong>${escapeHtml(loc.name)}</strong><br/><span>${escapeHtml(
          loc.category.replaceAll("_", " ")
        )}</span>${subline ? `<br/><small>${escapeHtml(subline)}</small>` : ""}</div>`
      );

      marker.on("click", () => {
        onSelectLocation?.(loc);
      });

      marker.addTo(group);
      markerByIdRef.current.set(loc.id, marker);
    }

    if (userCoords) {
      L.circleMarker([userCoords.latitude, userCoords.longitude], {
        radius: 8,
        color: "#ffffff",
        weight: 3,
        fillColor: "#2563eb",
        fillOpacity: 1,
      })
        .bindPopup("<strong>Your current browser location</strong>")
        .addTo(group);
    }
  }, [locations, selectedLocationId, onSelectLocation, userCoords]);

  // Focus selected marker
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !selectedLocationId) return;
    const marker = markerByIdRef.current.get(selectedLocationId);
    if (marker) {
      const latLng = marker.getLatLng();
      map.panTo(latLng, { animate: true });
      marker.openPopup();
    }
  }, [selectedLocationId]);

  // Render route polyline
  useEffect(() => {
    const group = routeLayerRef.current;
    const map = mapRef.current;
    if (!group || !map) return;
    group.clearLayers();

    if (routeGeometry && routeGeometry.length >= 2) {
      const line = L.polyline(routeGeometry, {
        color: "#d97706",
        weight: 5,
        opacity: 0.94,
      }).addTo(group);

      const startPt = routeGeometry[0];
      const endPt = routeGeometry[routeGeometry.length - 1];
      L.circleMarker(startPt, {
        radius: 8,
        color: "#ffffff",
        weight: 2,
        fillColor: "#16a34a",
        fillOpacity: 1,
      })
        .bindPopup("Start")
        .addTo(group);

      L.circleMarker(endPt, {
        radius: 8,
        color: "#ffffff",
        weight: 2,
        fillColor: "#dc2626",
        fillOpacity: 1,
      })
        .bindPopup("Destination")
        .addTo(group);

      map.fitBounds(line.getBounds(), { padding: [36, 36] });
    }
  }, [routeGeometry]);

  const handleRecenter = useCallback(() => {
    const map = mapRef.current;
    if (!map) return;
    if (routeGeometry && routeGeometry.length >= 2) {
      const bounds = L.latLngBounds(routeGeometry);
      map.fitBounds(bounds, { padding: [36, 36] });
      return;
    }
    if (hasCenter) {
      map.setView([centerLat as number, centerLng as number], zoom, { animate: true });
      return;
    }
    if (locations.length > 0) {
      const bounds = L.latLngBounds(locations.map((l) => [l.latitude, l.longitude]));
      map.fitBounds(bounds, { padding: [32, 32] });
    }
  }, [routeGeometry, hasCenter, centerLat, centerLng, zoom, locations]);

  const hasRoute = Boolean(routeGeometry && routeGeometry.length >= 2);

  return (
    <div className="map-wrapper">
      <div
        ref={containerRef}
        className={`map-container ${heightClass}`}
        role="region"
        aria-label={ariaLabel}
      />
      <div className="map-controls-overlay">
        <button
          type="button"
          className="map-recenter-btn"
          onClick={handleRecenter}
          aria-label="Recenter campus map"
          title="Recenter map"
        >
          <Crosshair size={14} aria-hidden="true" />
          <span>Recenter</span>
        </button>
      </div>
      {(locations.length > 0 || hasRoute || userCoords) && (
        <div className="map-legend" aria-label="Map legend">
          {locations.length > 0 && (
            <span className="legend-item">
              <span className="legend-dot" style={{ background: "#0f4c5c" }} />
              Place
            </span>
          )}
          {selectedLocationId && (
            <span className="legend-item">
              <span className="legend-dot" style={{ background: "#d97706" }} />
              Selected
            </span>
          )}
          {hasRoute && (
            <>
              <span className="legend-item">
                <span className="legend-dot" style={{ background: "#16a34a" }} />
                Start
              </span>
              <span className="legend-item">
                <span className="legend-dot" style={{ background: "#dc2626" }} />
                End
              </span>
            </>
          )}
          {userCoords && (
            <span className="legend-item">
              <span className="legend-dot" style={{ background: "#2563eb" }} />
              You
            </span>
          )}
        </div>
      )}
    </div>
  );
}

function escapeHtml(text: string): string {
  return text
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}
