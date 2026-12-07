import type {
  AdminSession,
  AuditLog,
  CampusDetail,
  CampusLocation,
  CampusSummary,
  DataStatus,
  ImportJob,
  Institution,
  LocationListResponse,
  RouteResponse,
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    credentials: "include",
    ...init,
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (typeof data?.detail === "string") {
        detail = data.detail;
      } else if (Array.isArray(data?.detail)) {
        detail = data.detail.map((e: { msg?: string }) => e.msg || "Validation error").join("; ");
      }
    } catch {
      // keep fallback detail
    }
    throw new ApiError(detail, res.status);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export const api = {
  listInstitutions(q = "") {
    const qs = q ? `?q=${encodeURIComponent(q)}` : "";
    return request<Institution[]>(`/api/institutions${qs}`);
  },

  getCampusDetail(campusId: string) {
    return request<CampusDetail>(`/api/campuses/${encodeURIComponent(campusId)}`);
  },

  searchLocations(
    campusId: string,
    params: { q?: string; category?: string; accessible?: boolean } = {}
  ) {
    const sp = new URLSearchParams();
    if (params.q) sp.set("q", params.q);
    if (params.category && params.category !== "all") sp.set("category", params.category);
    if (params.accessible) sp.set("accessible", "true");
    const qs = sp.toString();
    return request<LocationListResponse>(
      `/api/campuses/${encodeURIComponent(campusId)}/search${qs ? `?${qs}` : ""}`
    );
  },

  listLocations(campusId: string, params: { popular?: boolean } = {}) {
    const sp = new URLSearchParams();
    if (params.popular) sp.set("popular", "true");
    const qs = sp.toString();
    return request<LocationListResponse>(
      `/api/campuses/${encodeURIComponent(campusId)}/locations${qs ? `?${qs}` : ""}`
    );
  },

  getLocation(campusId: string, locationId: string) {
    return request<CampusLocation>(
      `/api/campuses/${encodeURIComponent(campusId)}/locations/${encodeURIComponent(locationId)}`
    );
  },

  calculateRoute(
    campusId: string,
    body: {
      start_location_id?: string;
      start_coords?: { latitude: number; longitude: number };
      end_location_id?: string;
      end_coords?: { latitude: number; longitude: number };
      accessible_only: boolean;
    }
  ) {
    return request<RouteResponse>(`/api/campuses/${encodeURIComponent(campusId)}/routes`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  },

  // Admin endpoints
  adminLogin(username: string, password: string) {
    return request<AdminSession>("/api/admin/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
  },

  adminLogout() {
    return request<{ status: string }>("/api/admin/logout", { method: "POST" });
  },

  adminMe() {
    return request<AdminSession>("/api/admin/me");
  },

  adminListInstitutions() {
    return request<Institution[]>("/api/admin/institutions");
  },

  adminCreateInstitution(body: {
    name: string;
    slug: string;
    short_name?: string;
    primary_color: string;
    accent_color: string;
    description?: string;
    website_url?: string;
    is_demo: boolean;
  }) {
    return request<Institution>("/api/admin/institutions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  },

  adminCreateCampus(body: {
    institution_id: string;
    name: string;
    slug: string;
    city?: string;
    state?: string;
    country: string;
    address?: string;
    center_lat?: number;
    center_lng?: number;
    default_zoom: number;
    tile_url: string;
    tile_attribution: string;
    data_status: DataStatus;
    source?: string;
    license?: string;
    is_demo: boolean;
  }) {
    return request<CampusSummary>("/api/admin/campuses", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  },

  adminUpdateCampus(campusId: string, body: Partial<CampusSummary>) {
    return request<CampusSummary>(`/api/admin/campuses/${encodeURIComponent(campusId)}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  },

  adminListLocations(campusId: string) {
    return request<CampusLocation[]>(`/api/admin/campuses/${encodeURIComponent(campusId)}/locations`);
  },

  adminCreateLocation(
    campusId: string,
    body: {
      external_id?: string;
      name: string;
      aliases: string[];
      category: string;
      description?: string;
      latitude: number;
      longitude: number;
      building?: string;
      floor?: string;
      room?: string;
      opening_hours?: string;
      wheelchair_accessible: boolean | null;
      accessibility_notes?: string;
      status: string;
      source?: string;
      license?: string;
      data_status: DataStatus;
      is_popular: boolean;
    }
  ) {
    return request<CampusLocation>(
      `/api/admin/campuses/${encodeURIComponent(campusId)}/locations`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      }
    );
  },

  adminUpdateLocation(campusId: string, locationId: string, body: Record<string, unknown>) {
    return request<CampusLocation>(
      `/api/admin/campuses/${encodeURIComponent(campusId)}/locations/${encodeURIComponent(locationId)}`,
      {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      }
    );
  },

  adminDeleteLocation(campusId: string, locationId: string) {
    return request<void>(
      `/api/admin/campuses/${encodeURIComponent(campusId)}/locations/${encodeURIComponent(locationId)}`,
      { method: "DELETE" }
    );
  },

  adminPreviewImport(campusId: string, formData: FormData) {
    return request<ImportJob>(
      `/api/admin/campuses/${encodeURIComponent(campusId)}/imports/preview`,
      {
        method: "POST",
        body: formData,
      }
    );
  },

  adminPublishImport(campusId: string, jobId: string, allowPartial: boolean) {
    return request<ImportJob>(
      `/api/admin/campuses/${encodeURIComponent(campusId)}/imports/${encodeURIComponent(
        jobId
      )}/publish?allow_partial=${allowPartial ? "true" : "false"}`,
      { method: "POST" }
    );
  },

  adminListImports(campusId: string) {
    return request<ImportJob[]>(`/api/admin/campuses/${encodeURIComponent(campusId)}/imports`);
  },

  adminListAuditLogs(campusId?: string) {
    const qs = campusId ? `?campus_id=${encodeURIComponent(campusId)}` : "";
    return request<AuditLog[]>(`/api/admin/audit-logs${qs}`);
  },
};
