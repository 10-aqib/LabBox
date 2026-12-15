import React, { useState } from "react";
import { LogOut, Menu, X } from "lucide-react";
import BrandLogo from "./BrandLogo";

export default function SidebarLayout({
  navItems,
  activeKey,
  onSelect,
  user,
  onLogout,
  headerTitle,
  headerSubtitle,
  headerRight,
  children,
}) {
  const [mobileOpen, setMobileOpen] = useState(false);

  const initials = (user?.full_name || "U")
    .split(" ")
    .map((p) => p[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();

  return (
    <div className="lb-shell">
      {mobileOpen && (
        <div
          className="lb-sidebar-backdrop d-lg-none"
          onClick={() => setMobileOpen(false)}
        />
      )}

      <aside className={`lb-sidebar ${mobileOpen ? "open" : ""}`}>
        <div>
          <div className="d-flex align-items-center justify-content-between px-2 mb-4">
            <BrandLogo />
            <button
              type="button"
              className="btn btn-sm btn-light d-lg-none border-0"
              onClick={() => setMobileOpen(false)}
              aria-label="Close navigation"
            >
              <X size={18} />
            </button>
          </div>

          <nav className="d-flex flex-column gap-1" aria-label="Sidebar navigation">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = activeKey === item.key;
              return (
                <button
                  key={item.key}
                  type="button"
                  className={`lb-nav-item ${isActive ? "active" : ""}`}
                  onClick={() => {
                    onSelect(item.key);
                    setMobileOpen(false);
                  }}
                >
                  <Icon size={18} />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>
        </div>

        <div className="pt-3 border-top" style={{ borderColor: "#E5EAF1" }}>
          <div className="d-flex align-items-center gap-2 px-2 mb-3">
            <div
              className="d-flex align-items-center justify-content-center rounded-circle fw-semibold flex-shrink-0"
              style={{
                width: 36,
                height: 36,
                backgroundColor: "#EEF4FF",
                color: "#246BFD",
                fontSize: "0.85rem",
              }}
            >
              {initials}
            </div>
            <div className="min-w-0">
              <div
                className="fw-semibold text-truncate"
                style={{ fontSize: "0.88rem", color: "#172B4D" }}
              >
                {user?.full_name}
              </div>
              <div
                className="text-capitalize"
                style={{ fontSize: "0.76rem", color: "#64748B" }}
              >
                {user?.role}
              </div>
            </div>
          </div>

          <button
            type="button"
            className="lb-nav-item text-danger"
            onClick={onLogout}
          >
            <LogOut size={17} />
            <span>Sign Out</span>
          </button>
        </div>
      </aside>

      <div className="lb-main">
        <header className="lb-topbar d-flex align-items-center justify-content-between gap-3 flex-wrap">
          <div className="d-flex align-items-center gap-3">
            <button
              type="button"
              className="btn btn-sm btn-lb-outline d-lg-none"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={18} />
            </button>
            <div>
              <h1 className="h5 fw-bold mb-0" style={{ color: "#172B4D" }}>
                {headerTitle}
              </h1>
              {headerSubtitle && (
                <p className="mb-0 small" style={{ color: "#64748B" }}>
                  {headerSubtitle}
                </p>
              )}
            </div>
          </div>

          <div className="d-flex align-items-center gap-2">{headerRight}</div>
        </header>

        <main className="lb-content">{children}</main>
      </div>
    </div>
  );
}

