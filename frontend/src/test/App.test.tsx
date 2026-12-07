import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { AppRoutes } from "../App";
import { api } from "../api";

// Lightweight Leaflet mock for jsdom
vi.mock("leaflet", () => {
  const layerMock = () => ({
    addTo: vi.fn().mockReturnThis(),
    clearLayers: vi.fn().mockReturnThis(),
    remove: vi.fn(),
    bindPopup: vi.fn().mockReturnThis(),
    openPopup: vi.fn(),
    on: vi.fn(),
    getLatLng: vi.fn(() => ({ lat: 21.1458, lng: 79.0882 })),
    getBounds: vi.fn(() => ({})),
  });
  return {
    default: {
      map: vi.fn(() => ({
        setView: vi.fn(),
        panTo: vi.fn(),
        fitBounds: vi.fn(),
        remove: vi.fn(),
      })),
      tileLayer: vi.fn(layerMock),
      layerGroup: vi.fn(layerMock),
      circleMarker: vi.fn(layerMock),
      polyline: vi.fn(layerMock),
      geoJSON: vi.fn(layerMock),
      latLngBounds: vi.fn(() => ({})),
    },
  };
});

const mockCampusSummary = {
  id: "camp-1",
  institution_id: "inst-1",
  name: "Main Academic Campus (Demo)",
  slug: "main-campus",
  city: "Sample Nagar",
  state: "Demo State",
  country: "India",
  address: "Plot 1",
  center_lat: 21.1458,
  center_lng: 79.0882,
  default_zoom: 17,
  tile_url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
  tile_attribution: "© OpenStreetMap contributors",
  data_status: "mock" as const,
  source: "CampusWay Sample Dataset",
  license: "CC0-1.0",
  is_demo: true,
  status: "active",
};

const mockCampusDetail = {
  ...mockCampusSummary,
  bounds_json: null,
  institution_name: "Horizon Sample Institute (Demo)",
  institution_slug: "horizon-sample-tech",
  institution_short_name: "HSIT Demo",
  primary_color: "#0F4C5C",
  accent_color: "#D97706",
  logo_url: null,
  location_count: 2,
  route_node_count: 5,
  route_edge_count: 4,
  has_routing: true,
  categories: ["academic", "library"],
  map_layers: [],
  created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-01-01T00:00:00Z",
};

const mockLocations = [
  {
    id: "loc-1",
    campus_id: "camp-1",
    external_id: "demo-lib",
    name: "Central Knowledge Library",
    aliases: ["Central Library"],
    category: "library",
    description: "Main study complex.",
    latitude: 21.146,
    longitude: 79.088,
    geometry_json: null,
    building: "Library Building",
    floor: "Ground",
    room: "Reading Room A",
    status: "active" as const,
    wheelchair_accessible: true,
    accessibility_notes: "Step-free ramp",
    opening_hours: "08:00-23:00",
    source: "Sample",
    license: "CC0",
    data_status: "mock" as const,
    is_popular: true,
    created_at: "2026-01-01T00:00:00Z",
    updated_at: "2026-01-01T00:00:00Z",
  },
  {
    id: "loc-2",
    campus_id: "camp-1",
    external_id: "demo-lhc",
    name: "Lecture Hall Complex",
    aliases: ["LHC"],
    category: "academic",
    description: "Tiered lecture halls.",
    latitude: 21.147,
    longitude: 79.089,
    geometry_json: null,
    building: "LHC",
    floor: "1st",
    room: "LH-101",
    status: "active" as const,
    wheelchair_accessible: true,
    accessibility_notes: "Elevator access",
    opening_hours: "07:30-20:00",
    source: "Sample",
    license: "CC0",
    data_status: "mock" as const,
    is_popular: true,
    created_at: "2026-01-01T00:00:00Z",
    updated_at: "2026-01-01T00:00:00Z",
  },
];

describe("CampusWay UI flows", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("shows loading state then institution list, and handles empty state", async () => {
    const spy = vi.spyOn(api, "listInstitutions");
    spy.mockResolvedValueOnce([
      {
        id: "inst-1",
        name: "Horizon Sample Institute (Demo)",
        slug: "horizon-sample-tech",
        short_name: "HSIT Demo",
        logo_url: null,
        primary_color: "#0F4C5C",
        accent_color: "#D97706",
        description: "Sample institution",
        website_url: null,
        status: "active",
        is_demo: true,
        created_at: "2026-01-01T00:00:00Z",
        updated_at: "2026-01-01T00:00:00Z",
        campuses: [mockCampusSummary],
      },
    ]);

    render(
      <MemoryRouter initialEntries={["/"]}>
        <AppRoutes />
      </MemoryRouter>
    );

    expect(screen.getByRole("status")).toHaveTextContent(/loading institutions/i);
    expect(await screen.findByText("Horizon Sample Institute (Demo)")).toBeInTheDocument();
    expect(screen.getByText("Main Academic Campus (Demo)")).toBeInTheDocument();

    // Test empty search result and clear button
    spy.mockResolvedValue([]);
    const user = userEvent.setup();
    await user.type(screen.getByLabelText(/search institutions/i), "nonexistent");
    expect(await screen.findByText(/no matching institutions found/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /clear institution search/i })).toBeInTheDocument();
    expect(spy).toHaveBeenCalledTimes(2);
  });

  it("shows error state when institution fetch fails", async () => {
    vi.spyOn(api, "listInstitutions").mockRejectedValueOnce(new Error("Network offline"));

    render(
      <MemoryRouter initialEntries={["/"]}>
        <AppRoutes />
      </MemoryRouter>
    );

    expect(await screen.findByRole("alert")).toHaveTextContent(/network offline/i);
  });

  it("renders explore search and updates selection", async () => {
    vi.spyOn(api, "getCampusDetail").mockResolvedValue(mockCampusDetail);
    const searchSpy = vi.spyOn(api, "searchLocations").mockResolvedValue({
      campus_id: "camp-1",
      total: 2,
      categories: ["academic", "library"],
      items: mockLocations,
    });

    render(
      <MemoryRouter initialEntries={["/campus/camp-1/explore"]}>
        <AppRoutes />
      </MemoryRouter>
    );

    expect(await screen.findByText("2 results")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Central Knowledge Library" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "All categories" })).toHaveAttribute(
      "aria-pressed",
      "true"
    );

    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: "academic" }));
    expect(screen.getByRole("button", { name: "academic" })).toHaveAttribute("aria-pressed", "true");
    await user.click(screen.getByRole("button", { name: /lecture hall complex/i }));
    expect(screen.getByRole("heading", { name: "Lecture Hall Complex" })).toBeInTheDocument();

    searchSpy.mockResolvedValue({
      campus_id: "camp-1",
      total: 0,
      categories: ["academic", "library"],
      items: [],
    });
    await user.type(screen.getByLabelText(/search locations/i), "zzzz");
    expect(await screen.findByText(/no places match your current filters/i)).toBeInTheDocument();
    expect(searchSpy).toHaveBeenCalledTimes(3);
    expect(searchSpy).toHaveBeenLastCalledWith("camp-1", {
      q: "zzzz",
      category: "academic",
      accessible: false,
    });
  });

  it("displays valid route summary and honest missing-route message on directions page", async () => {
    vi.spyOn(api, "getCampusDetail").mockResolvedValue({
      ...mockCampusDetail,
      has_routing: false,
      route_node_count: 0,
      route_edge_count: 0,
    });
    vi.spyOn(api, "listLocations").mockResolvedValue({
      campus_id: "camp-1",
      total: 2,
      categories: ["academic", "library"],
      items: mockLocations,
    });
    const routeSpy = vi.spyOn(api, "calculateRoute").mockResolvedValueOnce({
      campus_id: "camp-1",
      status: "no_route_network",
      message: "No walkable route network has been published for this campus yet.",
      accessible_only: false,
      accessibility_complete: false,
      accessibility_warning: null,
      data_status: "unverified",
      source_summary: null,
      walking_speed_mps: 1.25,
      total_distance_meters: null,
      estimated_duration_seconds: null,
      start: null,
      end: null,
      geometry: [],
      steps: [],
      steps_supported: false,
    });

    render(
      <MemoryRouter initialEntries={["/campus/camp-1/directions"]}>
        <AppRoutes />
      </MemoryRouter>
    );

    expect(await screen.findByText(/no published route network/i)).toBeInTheDocument();
    const user = userEvent.setup();
    // Test swap start & destination control
    const startSelect = screen.getByLabelText(/choose start location/i) as HTMLSelectElement;
    const endSelect = screen.getByLabelText(/^destination$/i) as HTMLSelectElement;
    expect(startSelect.value).toBe("loc-1");
    expect(endSelect.value).toBe("loc-2");
    await user.click(screen.getByRole("button", { name: /swap start and destination/i }));
    expect(startSelect.value).toBe("loc-2");
    expect(endSelect.value).toBe("loc-1");
    await user.click(screen.getByRole("button", { name: /swap start and destination/i }));

    await user.click(screen.getByRole("button", { name: /get walking route/i }));
    expect(await screen.findByText(/route unavailable/i)).toBeInTheDocument();

    // Now simulate valid route response
    routeSpy.mockResolvedValueOnce({
      campus_id: "camp-1",
      status: "ok",
      message: null,
      accessible_only: false,
      accessibility_complete: true,
      accessibility_warning: null,
      data_status: "mock",
      source_summary: "Sample",
      walking_speed_mps: 1.25,
      total_distance_meters: 185,
      estimated_duration_seconds: 148,
      start: {
        label: "Central Knowledge Library",
        latitude: 21.146,
        longitude: 79.088,
        snapped_node_id: "n-lib",
        snap_distance_meters: 0,
        location_id: "loc-1",
      },
      end: {
        label: "Lecture Hall Complex",
        latitude: 21.147,
        longitude: 79.089,
        snapped_node_id: "n-lhc",
        snap_distance_meters: 0,
        location_id: "loc-2",
      },
      geometry: [
        [21.146, 79.088],
        [21.147, 79.089],
      ],
      steps: [
        {
          index: 1,
          instruction: "Walk northeast along quad",
          distance_meters: 185,
          estimated_seconds: 148,
          from_label: "Library",
          to_label: "LHC",
          surface_type: "paved",
          wheelchair_accessible: true,
        },
      ],
      steps_supported: true,
    });

    await user.click(screen.getByRole("button", { name: /get walking route/i }));
    await waitFor(() => {
      expect(screen.getByText("185 m")).toBeInTheDocument();
      expect(screen.getByText("2 min")).toBeInTheDocument();
      expect(screen.getByText("Walk northeast along quad")).toBeInTheDocument();
    });
  });

  it("renders admin login and import preview validation workflow", async () => {
    vi.spyOn(api, "adminMe").mockRejectedValueOnce(new Error("Unauthorized"));
    vi.spyOn(api, "adminLogin").mockResolvedValueOnce({
      username: "admin",
      role: "admin",
    });
    vi.spyOn(api, "adminListInstitutions").mockResolvedValueOnce([
      {
        id: "inst-1",
        name: "Horizon Sample Institute (Demo)",
        slug: "horizon-sample-tech",
        short_name: "HSIT Demo",
        logo_url: null,
        primary_color: "#0F4C5C",
        accent_color: "#D97706",
        description: null,
        website_url: null,
        status: "active",
        is_demo: true,
        created_at: "2026-01-01T00:00:00Z",
        updated_at: "2026-01-01T00:00:00Z",
        campuses: [mockCampusSummary],
      },
    ]);
    vi.spyOn(api, "adminListLocations").mockResolvedValue([]);
    vi.spyOn(api, "adminListImports").mockResolvedValue([]);
    vi.spyOn(api, "adminListAuditLogs").mockResolvedValue([]);

    render(
      <MemoryRouter initialEntries={["/admin"]}>
        <AppRoutes />
      </MemoryRouter>
    );

    expect(await screen.findByRole("heading", { name: /campus administrator sign in/i })).toBeInTheDocument();
    const user = userEvent.setup();
    await user.type(screen.getByLabelText(/username/i), "admin");
    await user.type(screen.getByLabelText(/password/i), "secret");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    expect(await screen.findByRole("heading", { name: /campus administration/i })).toBeInTheDocument();
    expect(screen.getByText(/1\. upload & validate campus data/i)).toBeInTheDocument();
  });
});
