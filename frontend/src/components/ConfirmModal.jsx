import React from "react";
import { AlertTriangle, X } from "lucide-react";

export default function ConfirmModal({
  open,
  title,
  message,
  confirmLabel = "Confirm",
  confirmVariant = "danger",
  loading = false,
  onConfirm,
  onCancel,
  children,
}) {
  if (!open) return null;

  return (
    <div
      className="modal d-block"
      tabIndex="-1"
      role="dialog"
      aria-modal="true"
      style={{ backgroundColor: "rgba(23, 43, 77, 0.45)" }}
    >
      <div className="modal-dialog modal-dialog-centered">
        <div className="modal-content lb-card border-0 p-2">
          <div className="modal-header border-0 pb-1">
            <div className="d-flex align-items-center gap-2">
              <span
                className="d-inline-flex align-items-center justify-content-center rounded-circle"
                style={{
                  width: 34,
                  height: 34,
                  backgroundColor:
                    confirmVariant === "danger" ? "#FEF2F2" : "#EEF4FF",
                  color: confirmVariant === "danger" ? "#DC5555" : "#246BFD",
                }}
              >
                <AlertTriangle size={18} />
              </span>
              <h5 className="modal-title fw-bold mb-0 fs-6">{title}</h5>
            </div>
            <button
              type="button"
              className="btn btn-sm btn-light border-0"
              aria-label="Close"
              onClick={onCancel}
              disabled={loading}
            >
              <X size={16} />
            </button>
          </div>
          <div className="modal-body pt-2">
            <p className="text-secondary mb-2" style={{ fontSize: "0.92rem" }}>
              {message}
            </p>
            {children}
          </div>
          <div className="modal-footer border-0 pt-1">
            <button
              type="button"
              className="btn btn-lb-outline btn-sm"
              onClick={onCancel}
              disabled={loading}
            >
              Cancel
            </button>
            <button
              type="button"
              className={`btn btn-sm ${
                confirmVariant === "danger" ? "btn-lb-danger" : "btn-lb-primary"
              }`}
              onClick={onConfirm}
              disabled={loading}
            >
              {loading ? "Processing..." : confirmLabel}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

