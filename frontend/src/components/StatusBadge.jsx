import React from "react";

const STATUS_MAP = {
  running: { cls: "lb-badge-success", label: "Running" },
  online: { cls: "lb-badge-success", label: "Online" },
  healthy: { cls: "lb-badge-success", label: "Healthy" },
  available: { cls: "lb-badge-success", label: "Available" },
  completed: { cls: "lb-badge-success", label: "Completed" },
  restored: { cls: "lb-badge-blue", label: "Restored" },
  creating: { cls: "lb-badge-blue", label: "Provisioning" },
  restarting: { cls: "lb-badge-warning", label: "Restarting" },
  pending: { cls: "lb-badge-warning", label: "Pending" },
  stopped: { cls: "lb-badge-neutral", label: "Stopped" },
  disabled: { cls: "lb-badge-neutral", label: "Disabled" },
  unavailable: { cls: "lb-badge-warning", label: "Unavailable" },
  not_configured: { cls: "lb-badge-neutral", label: "Not Configured" },
  error: { cls: "lb-badge-error", label: "Error" },
  failed: { cls: "lb-badge-error", label: "Failed" },
};

export default function StatusBadge({ status, label }) {
  const key = (status || "stopped").toLowerCase();
  const cfg = STATUS_MAP[key] || { cls: "lb-badge-neutral", label: status || "Unknown" };
  return (
    <span className={`lb-badge ${cfg.cls}`}>
      <span className="lb-dot" />
      {label || cfg.label}
    </span>
  );
}

