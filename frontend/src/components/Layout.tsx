import React, { useEffect, useState } from "react";
import { NavLink, Link, useLocation } from "react-router-dom";
import {
  Building2,
  Compass,
  HelpCircle,
  MapPin,
  Menu,
  Navigation,
  Search,
  ShieldCheck,
  X,
} from "lucide-react";
import type { CampusDetail } from "../types";

interface LayoutProps {
  campus?: CampusDetail | null;
  children: React.ReactNode;
}

export function Layout({ campus, children }: LayoutProps) {
  const loc = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    setMenuOpen(false);
  }, [loc.pathname]);

  useEffect(() => {
    const root = document.documentElement;
    root.style.setProperty("--brand-primary", campus?.primary_color || "#0f4c5c");
    root.style.setProperty("--brand-accent", campus?.accent_color || "#d97706");
  }, [campus?.primary_color, campus?.accent_color]);

  const campusId = campus?.id;

  return (
    <div className="app-shell">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      <header className="site-header">
        <div className="header-inner">
          <div className="brand-group">
            <Link to="/" className="brand-logo" aria-label="CampusWay home and institution selector">
              <span className="brand-mark" aria-hidden="true">
                {campus?.institution_short_name?.slice(0, 2).toUpperCase() || "CW"}
              </span>
              <span>
                {campus?.institution_short_name
                  ? `${campus.institution_short_name} · CampusWay`
                  : "CampusWay"}
              </span>
            </Link>

            {campus && (
              <Link
                to="/"
                className="campus-pill"
                title="Switch institution or campus"
                aria-label={`Current campus: ${campus.name}. Click to switch campus.`}
              >
                <Building2 size={14} aria-hidden="true" />
                <span style={{ overflow: "hidden", textOverflow: "ellipsis" }}>{campus.name}</span>
                <span aria-hidden="true" style={{ opacity: 0.75 }}>
                  · Switch
                </span>
              </Link>
            )}
          </div>

          <button
            type="button"
            className="mobile-menu-btn"
            aria-expanded={menuOpen}
            aria-controls="primary-nav"
            aria-label={menuOpen ? "Close navigation menu" : "Open navigation menu"}
            onClick={() => setMenuOpen((prev) => !prev)}
          >
            {menuOpen ? <X size={19} aria-hidden="true" /> : <Menu size={19} aria-hidden="true" />}
          </button>

          <nav
            id="primary-nav"
            className={`nav-links ${menuOpen ? "open" : ""}`}
            aria-label="Main navigation"
          >
            <NavLink
              to="/"
              end
              className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
            >
              <Compass size={16} aria-hidden="true" />
              <span>Campuses</span>
            </NavLink>

            {campusId && (
              <>
                <NavLink
                  to={`/campus/${campusId}`}
                  end
                  className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
                >
                  <MapPin size={16} aria-hidden="true" />
                  <span>Overview</span>
                </NavLink>
                <NavLink
                  to={`/campus/${campusId}/explore`}
                  className={({ isActive }) =>
                    `nav-link ${isActive || loc.pathname.includes("/places/") ? "active" : ""}`
                  }
                >
                  <Search size={16} aria-hidden="true" />
                  <span>Explore</span>
                </NavLink>
                <NavLink
                  to={`/campus/${campusId}/directions`}
                  className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
                >
                  <Navigation size={16} aria-hidden="true" />
                  <span>Directions</span>
                </NavLink>
              </>
            )}

            <NavLink
              to="/about"
              className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
            >
              <HelpCircle size={16} aria-hidden="true" />
              <span>About & Formats</span>
            </NavLink>
            <NavLink
              to="/admin"
              className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
            >
              <ShieldCheck size={16} aria-hidden="true" />
              <span>Admin</span>
            </NavLink>
          </nav>
        </div>
      </header>

      <main id="main-content" className="main-content">
        {children}
      </main>

      <footer className="site-footer">
        <div className="footer-inner">
          <div style={{ maxWidth: "620px" }}>
            <strong>CampusWay</strong> — Independent multi-institution campus guide. Not affiliated
            with any specific university or IIT unless operated by that institution.
          </div>
          <div className="row" style={{ gap: "0.5rem 1rem" }}>
            <span>Map: {campus?.tile_attribution || "© OpenStreetMap contributors"}</span>
            {campus?.source && <span>· Data: {campus.source}</span>}
          </div>
        </div>
      </footer>
    </div>
  );
}
