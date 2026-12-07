export type DataStatus = "verified" | "approximate" | "unverified" | "mock";
export type LocationStatus = "active" | "temporarily_closed" | "permanently_closed";

export interface CampusSummary {
  id: string;
  institution_id: string;
  name: string;
  slug: string;
  city: string | null;
  state: string | null;
  country: string;
  address: string | null;
  center_lat: number | null;
  center_lng: number | null;
  default_zoom: number;
  tile_url: string;
  tile_attribution: string;
  data_status: DataStatus;
  source: string | null;
  license: string | null;
  is_demo: boolean;
  status: string;
}

export interface Institution {
  id: string;
  name: string;
  slug: string;
  short_name: string | null;
  logo_url: string | null;
  primary_color: string;
  accent_color: string;
  description: string | null;
  website_url: string | null;
  status: string;
  is_demo: boolean;
  created_at: string;
  updated_at: string;
  campuses: CampusSummary[];
}

export interface MapLayer {
  id: string;
  campus_id: string;
  name: string;
  layer_type: string;
  geojson_json: Record<string, unknown> | null;
  source: string | null;
  license: string | null;
  data_status: DataStatus;
  visible_by_default: boolean;
  created_at: string;
}

export interface CampusDetail extends CampusSummary {
  bounds_json: Record<string, unknown> | null;
  institution_name: string | null;
  institution_slug: string | null;
  institution_short_name: string | null;
  primary_color: string | null;
  accent_color: string | null;
  logo_url: string | null;
  location_count: number;
  route_node_count: number;
  route_edge_count: number;
  has_routing: boolean;
  categories: string[];
  map_layers: MapLayer[];
  created_at: string;
  updated_at: string;
}

export interface CampusLocation {
  id: string;
  campus_id: string;
  external_id: string | null;
  name: string;
  aliases: string[];
  category: string;
  description: string | null;
  latitude: number;
  longitude: number;
  geometry_json: Record<string, unknown> | null;
  building: string | null;
  floor: string | null;
  room: string | null;
  status: LocationStatus;
  wheelchair_accessible: boolean | null;
  accessibility_notes: string | null;
  opening_hours: string | null;
  source: string | null;
  license: string | null;
  data_status: DataStatus;
  is_popular: boolean;
  created_at: string;
  updated_at: string;
}

export interface LocationListResponse {
  campus_id: string;
  total: number;
  categories: string[];
  items: CampusLocation[];
}

export interface RouteStep {
  index: number;
  instruction: string;
  distance_meters: number;
  estimated_seconds: number;
  from_label: string | null;
  to_label: string | null;
  surface_type: string | null;
  wheelchair_accessible: boolean | null;
}

export interface RouteEndpoint {
  label: string;
  latitude: number;
  longitude: number;
  snapped_node_id: string;
  snap_distance_meters: number;
  location_id: string | null;
}

export interface RouteResponse {
  campus_id: string;
  status: "ok" | "no_route_network" | "unreachable" | "snap_out_of_range" | "invalid_request";
  message: string | null;
  accessible_only: boolean;
  accessibility_complete: boolean;
  accessibility_warning: string | null;
  data_status: DataStatus;
  source_summary: string | null;
  walking_speed_mps: number;
  total_distance_meters: number | null;
  estimated_duration_seconds: number | null;
  start: RouteEndpoint | null;
  end: RouteEndpoint | null;
  geometry: [number, number][];
  steps: RouteStep[];
  steps_supported: boolean;
}

export interface AdminSession {
  username: string;
  role: string;
  access_token?: string;
}

export interface ImportErrorItem {
  row_or_feature: string;
  field: string | null;
  message: string;
  severity: "error" | "warning";
}

export interface ImportJob {
  id: string;
  campus_id: string;
  filename: string;
  format: string;
  source: string | null;
  license: string | null;
  data_status: DataStatus;
  status: string;
  field_mapping_json: Record<string, string> | null;
  summary_json: {
    total_records?: number;
    valid_locations?: number;
    valid_nodes?: number;
    valid_edges?: number;
    valid_layers?: number;
    skipped_or_invalid?: number;
    duplicate_ids?: number;
    detected_categories?: string[];
    detected_headers?: string[];
    crs_note?: string;
  };
  errors_json: ImportErrorItem[];
  preview_items: {
    locations?: Array<Record<string, unknown>>;
    nodes_count?: number;
    edges_count?: number;
    layers_count?: number;
  };
  created_by: string;
  created_at: string;
  published_at: string | null;
}

export interface AuditLog {
  id: string;
  actor: string;
  action: string;
  target_type: string;
  target_id: string;
  campus_id: string | null;
  details_json: Record<string, unknown> | null;
  created_at: string;
}
