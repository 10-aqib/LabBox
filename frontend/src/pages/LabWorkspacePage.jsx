import React, { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  AlertCircle,
  ArrowLeft,
  Check,
  Copy,
  ExternalLink,
  Maximize2,
  Minimize2,
  Play,
  RefreshCw,
  RotateCcw,
  Square,
  Terminal,
} from "lucide-react";
import apiClient, { extractApiError } from "../api/client";
import BrandLogo from "../components/BrandLogo";
import ConfirmModal from "../components/ConfirmModal";
import StatusBadge from "../components/StatusBadge";

export default function LabWorkspacePage() {
  const { sessionId } = useParams();
  const navigate = useNavigate();

  const [session, setSession] = useState(null);
  const [workspace, setWorkspace] = useState(null);
  const [activities, setActivities] = useState([]);
  const [liveStats, setLiveStats] = useState(null);
  const [idePassword, setIdePassword] = useState("");
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);
  const [fullscreen, setFullscreen] = useState(false);
  const [confirmStop, setConfirmStop] = useState(false);

  const loadLab = useCallback(async () => {
    try {
      const res = await apiClient.get(`/student/labs/${sessionId}`);
      setSession(res.data.session);
      setWorkspace(res.data.workspace);
      setActivities(res.data.activities || []);
      setLiveStats(res.data.live_stats);
      setIdePassword(res.data.ide_password || "");
      setError("");
    } catch (err) {
      setError(extractApiError(err, "Unable to load lab workspace."));
    } finally {
      setLoading(false);
    }
  }, [sessionId]);

  useEffect(() => {
    loadLab();
  }, [loadLab]);

  // Send heartbeat only on explicit user interaction in workspace
  useEffect(() => {
    if (!session || session.status !== "running") return undefined;
    let lastSent = 0;
    const handleActivity = () => {
      const now = Date.now();
      if (now - lastSent > 60000) {
        lastSent = now;
        apiClient
          .post(`/student/labs/${sessionId}/heartbeat`, { active_interaction: true })
          .catch(() => {});
      }
    };
    window.addEventListener("keydown", handleActivity);
    window.addEventListener("pointerdown", handleActivity);
    return () => {
      window.removeEventListener("keydown", handleActivity);
      window.removeEventListener("pointerdown", handleActivity);
    };
  }, [session, sessionId]);

  const handleLifecycleAction = async (action) => {
    setActionLoading(true);
    setError("");
    try {
      const res = await apiClient.post(`/student/labs/${sessionId}/${action}`);
      setSession(res.data.session);
      setConfirmStop(false);
      await loadLab();
    } catch (err) {
      setError(extractApiError(err, `Failed to ${action} lab.`));
    } finally {
      setActionLoading(false);
    }
  };

  const copyPassword = async () => {
    if (!idePassword) return;
    try {
      await navigator.clipboard.writeText(idePassword);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Clipboard API unavailable
    }
  };

  if (loading) {
    return (
      <div className="min-vh-100 d-flex align-items-center justify-content-center bg-white">
        <div className="text-center">
          <div className="spinner-border text-primary mb-2" role="status" />
          <div className="text-secondary small">Connecting to lab workspace...</div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-vh-100 d-flex flex-column" style={{ backgroundColor: "#F7F9FC" }}>
      {/* Top IDE Control Bar */}
      <header
        className="bg-white border-bottom px-3 px-md-4 py-2 d-flex align-items-center justify-content-between gap-2 flex-wrap"
        style={{ borderColor: "#E5EAF1" }}
      >
        <div className="d-flex align-items-center gap-3">
          <Link
            to="/student"
            className="btn btn-sm btn-lb-outline d-inline-flex align-items-center gap-1"
          >
            <ArrowLeft size={15} />
            <span className="d-none d-sm-inline">Dashboard</span>
          </Link>
          <BrandLogo size={24} compact />
          <div>
            <div className="d-flex align-items-center gap-2">
              <span className="fw-bold" style={{ color: "#172B4D" }}>
                {session?.template_name || "Lab Workspace"}
              </span>
              {session && <StatusBadge status={session.status} />}
            </div>
            <div className="font-mono text-secondary" style={{ fontSize: "0.75rem" }}>
              {session?.ide_url || session?.session_slug}
            </div>
          </div>
        </div>

        <div className="d-flex align-items-center gap-2 flex-wrap">
          {liveStats && (
            <span className="lb-badge lb-badge-blue font-mono">
              CPU {liveStats.cpu_percent}% · RAM {liveStats.memory_usage_mb} MB
            </span>
          )}

          {idePassword && (
            <button
              type="button"
              className="btn btn-sm btn-lb-outline d-inline-flex align-items-center gap-1"
              onClick={copyPassword}
              title="Copy code-server access password"
            >
              {copied ? <Check size={14} className="text-success" /> : <Copy size={14} />}
              <span className="small">{copied ? "Copied" : "IDE Password"}</span>
            </button>
          )}

          <button
            type="button"
            className="btn btn-sm btn-lb-outline d-inline-flex align-items-center gap-1"
            onClick={loadLab}
            disabled={actionLoading}
            title="Refresh session status"
          >
            <RefreshCw size={14} />
          </button>

          {session?.status === "running" ? (
            <>
              <button
                type="button"
                className="btn btn-sm btn-lb-outline d-inline-flex align-items-center gap-1"
                onClick={() => handleLifecycleAction("restart")}
                disabled={actionLoading}
              >
                <RotateCcw size={14} />
                <span>Restart</span>
              </button>
              <button
                type="button"
                className="btn btn-sm btn-lb-danger d-inline-flex align-items-center gap-1"
                onClick={() => setConfirmStop(true)}
                disabled={actionLoading}
              >
                <Square size={13} />
                <span>Stop Lab</span>
              </button>
              {session?.ide_url && (
                <a
                  href={session.ide_url}
                  target="_blank"
                  rel="noreferrer"
                  className="btn btn-sm btn-lb-primary d-inline-flex align-items-center gap-1"
                >
                  <span>Open Tab</span>
                  <ExternalLink size={14} />
                </a>
              )}
            </>
          ) : (
            <button
              type="button"
              className="btn btn-sm btn-lb-primary d-inline-flex align-items-center gap-1"
              onClick={() => handleLifecycleAction("start")}
              disabled={actionLoading || !session}
            >
              <Play size={14} />
              <span>{actionLoading ? "Starting..." : "Start Lab"}</span>
            </button>
          )}

          <button
            type="button"
            className="btn btn-sm btn-lb-outline"
            onClick={() => setFullscreen(!fullscreen)}
            aria-label="Toggle fullscreen workspace"
          >
            {fullscreen ? <Minimize2 size={14} /> : <Maximize2 size={14} />}
          </button>
        </div>
      </header>

      {error && (
        <div className="container-fluid px-4 pt-3">
          <div className="alert alert-danger d-flex align-items-center gap-2 mb-0 small">
            <AlertCircle size={16} />
            <span>{error}</span>
          </div>
        </div>
      )}

      {/* Main Workspace Area */}
      <div className="flex-grow-1 d-flex flex-column p-3">
        {session?.status === "running" && session?.ide_url ? (
          <div
            className="lb-card flex-grow-1 overflow-hidden d-flex flex-column"
            style={{ minHeight: fullscreen ? "85vh" : "74vh" }}
          >
            <iframe
              title={`${session.template_name} code-server IDE`}
              src={session.ide_url}
              className="w-100 flex-grow-1 border-0"
              style={{ minHeight: "72vh", backgroundColor: "#FFFFFF" }}
              allow="clipboard-read; clipboard-write"
            />
          </div>
        ) : (
          <div className="row g-4 my-1">
            <div className="col-lg-8">
              <div className="lb-card p-4">
                <div className="d-flex align-items-center gap-3 mb-3">
                  <div
                    className="rounded-3 d-flex align-items-center justify-content-center"
                    style={{
                      width: 48,
                      height: 48,
                      backgroundColor: "#EEF4FF",
                      color: "#246BFD",
                    }}
                  >
                    <Terminal size={24} />
                  </div>
                  <div>
                    <h2 className="h5 fw-bold mb-1">
                      Container is currently {session?.status || "unavailable"}
                    </h2>
                    <p className="text-secondary small mb-0">
                      {session?.error_message
                        ? session.error_message
                        : "Start the lab container to provision code-server and attach your persistent workspace."}
                    </p>
                  </div>
                </div>

                <div
                  className="p-3 rounded-3 border mb-3"
                  style={{ backgroundColor: "#F7F9FC", borderColor: "#E5EAF1" }}
                >
                  <div className="row g-3 small">
                    <div className="col-sm-6">
                      <div className="text-secondary">Persistent Volume</div>
                      <div className="fw-semibold font-mono">
                        {workspace?.volume_name || "Pending"}
                      </div>
                    </div>
                    <div className="col-sm-6">
                      <div className="text-secondary">Mount Path</div>
                      <div className="fw-semibold font-mono">
                        {workspace?.mount_path || "/home/coder/workspace"}
                      </div>
                    </div>
                    <div className="col-sm-6">
                      <div className="text-secondary">Resource Quota</div>
                      <div className="fw-semibold">
                        {session?.cpu_limit} vCPU · {session?.memory_limit_mb} MB RAM
                      </div>
                    </div>
                    <div className="col-sm-6">
                      <div className="text-secondary">Session Route</div>
                      <div className="fw-semibold font-mono">
                        {session?.session_slug}
                      </div>
                    </div>
                  </div>
                </div>

                <div className="d-flex gap-2">
                  <button
                    type="button"
                    className="btn btn-lb-primary btn-sm"
                    onClick={() => handleLifecycleAction("start")}
                    disabled={actionLoading}
                  >
                    {actionLoading ? "Starting Container..." : "Start Container"}
                  </button>
                  <button
                    type="button"
                    className="btn btn-lb-outline btn-sm"
                    onClick={() => navigate("/student")}
                  >
                    Back to Dashboard
                  </button>
                </div>
              </div>
            </div>

            <div className="col-lg-4">
              <div className="lb-card p-4 h-100">
                <h3 className="h6 fw-bold mb-3">Session Activity Log</h3>
                {activities.length === 0 ? (
                  <p className="text-secondary small mb-0">No events recorded yet.</p>
                ) : (
                  <div className="d-flex flex-column gap-3">
                    {activities.slice(0, 6).map((act) => (
                      <div key={act.id} className="small">
                        <div className="fw-semibold text-capitalize">
                          {act.event_type.replaceAll("_", " ")}
                        </div>
                        <div className="text-secondary">{act.details}</div>
                        <div className="text-muted" style={{ fontSize: "0.74rem" }}>
                          {new Date(act.created_at).toLocaleString()}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      <ConfirmModal
        open={confirmStop}
        title="Stop Lab Container"
        message="Stopping this lab will shut down the running container to free resources. Your files in the persistent volume will remain preserved."
        confirmLabel="Stop Lab"
        confirmVariant="danger"
        loading={actionLoading}
        onConfirm={() => handleLifecycleAction("stop")}
        onCancel={() => setConfirmStop(false)}
      />
    </div>
  );
}

