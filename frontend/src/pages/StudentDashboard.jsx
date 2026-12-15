import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  ArrowRight,
  Clock,
  HelpCircle,
  History,
  Layers,
  LayoutDashboard,
  Play,
  RefreshCw,
  RotateCcw,
  Settings,
  Square,
  Trash2,
} from "lucide-react";
import apiClient, { extractApiError } from "../api/client";
import ConfirmModal from "../components/ConfirmModal";
import LabIcon from "../components/LabIcon";
import SidebarLayout from "../components/SidebarLayout";
import StatusBadge from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";

const NAV_ITEMS = [
  { key: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { key: "my-labs", label: "My Labs", icon: Layers },
  { key: "history", label: "Session History", icon: History },
  { key: "settings", label: "Settings", icon: Settings },
  { key: "help", label: "Help & Support", icon: HelpCircle },
];

export default function StudentDashboard() {
  const { user, logout, updateProfile } = useAuth();
  const navigate = useNavigate();

  const [activeTab, setActiveTab] = useState("dashboard");
  const [templates, setTemplates] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [activities, setActivities] = useState([]);
  const [historyData, setHistoryData] = useState({ sessions: [], activities: [] });
  const [dockerStatus, setDockerStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busyKey, setBusyKey] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  // Settings form
  const [profileName, setProfileName] = useState(user?.full_name || "");
  const [profileSaving, setProfileSaving] = useState(false);

  // Confirmation modal
  const [confirmState, setConfirmState] = useState({
    open: false,
    type: "",
    session: null,
  });

  const loadDashboard = useCallback(async () => {
    try {
      const res = await apiClient.get("/student/dashboard");
      setTemplates(res.data.templates || []);
      setSessions(res.data.sessions || []);
      setActivities(res.data.recent_activity || []);
      setDockerStatus(res.data.infrastructure?.docker || null);
      setError("");
    } catch (err) {
      setError(extractApiError(err, "Failed to load student dashboard."));
    } finally {
      setLoading(false);
    }
  }, []);

  const loadHistory = useCallback(async () => {
    try {
      const res = await apiClient.get("/student/history");
      setHistoryData({
        sessions: res.data.sessions || [],
        activities: res.data.activities || [],
      });
    } catch (err) {
      setError(extractApiError(err, "Failed to load session history."));
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  useEffect(() => {
    if (activeTab === "history") {
      loadHistory();
    }
  }, [activeTab, loadHistory]);

  useEffect(() => {
    setProfileName(user?.full_name || "");
  }, [user]);

  const handleStartTemplate = async (tpl) => {
    const existing = sessions.find((s) => s.template_id === tpl.id);
    if (existing) {
      if (existing.status === "running") {
        navigate(`/labs/${existing.id}`);
        return;
      }
      await handleSessionAction(existing.id, "start");
      return;
    }

    setBusyKey(`tpl-${tpl.slug}`);
    setError("");
    setNotice("");
    try {
      const res = await apiClient.post("/student/labs", {
        template_slug: tpl.slug,
        auto_start: true,
      });
      await loadDashboard();
      if (res.data.session?.id) {
        navigate(`/labs/${res.data.session.id}`);
      }
    } catch (err) {
      setError(extractApiError(err, `Could not launch ${tpl.name}.`));
      await loadDashboard();
    } finally {
      setBusyKey("");
    }
  };

  const handleSessionAction = async (sessionId, action) => {
    setBusyKey(`${action}-${sessionId}`);
    setError("");
    setNotice("");
    try {
      if (action === "delete") {
        const res = await apiClient.delete(`/student/labs/${sessionId}`);
        setNotice(
          res.data.workspace_preserved
            ? "Session deleted. Your persistent workspace volume was preserved."
            : "Session deleted."
        );
      } else {
        await apiClient.post(`/student/labs/${sessionId}/${action}`);
        setNotice(`Lab session ${action} completed.`);
      }
      setConfirmState({ open: false, type: "", session: null });
      await loadDashboard();
    } catch (err) {
      setError(extractApiError(err, `Failed to ${action} session.`));
      await loadDashboard();
    } finally {
      setBusyKey("");
    }
  };

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    if (profileName.trim().length < 2) {
      setError("Full name must be at least 2 characters.");
      return;
    }
    setProfileSaving(true);
    setError("");
    setNotice("");
    try {
      await updateProfile(profileName.trim());
      setNotice("Profile updated successfully.");
    } catch (err) {
      setError(extractApiError(err, "Failed to update profile."));
    } finally {
      setProfileSaving(false);
    }
  };

  const headerRight = (
    <div className="d-flex align-items-center gap-2">
      <StatusBadge
        status={dockerStatus?.available ? "online" : "unavailable"}
        label={dockerStatus?.available ? "Runtime Online" : "Docker Offline"}
      />
      <button
        type="button"
        className="btn btn-sm btn-lb-outline d-inline-flex align-items-center gap-1"
        onClick={loadDashboard}
        title="Refresh dashboard"
      >
        <RefreshCw size={14} />
        <span className="d-none d-sm-inline">Refresh</span>
      </button>
    </div>
  );

  return (
    <SidebarLayout
      navItems={NAV_ITEMS}
      activeKey={activeTab}
      onSelect={setActiveTab}
      user={user}
      onLogout={logout}
      headerTitle={`Welcome back, ${user?.full_name || "Student"}!`}
      headerSubtitle="Start a new lab or continue your existing session."
      headerRight={headerRight}
    >
      {error && (
        <div className="alert alert-danger py-2 px-3 small mb-3" role="alert">
          {error}
        </div>
      )}
      {notice && (
        <div className="alert alert-success py-2 px-3 small mb-3" role="alert">
          {notice}
        </div>
      )}

      {loading ? (
        <div className="lb-card p-5 text-center">
          <div className="spinner-border text-primary mb-2" role="status" />
          <div className="text-secondary small">Loading your lab environments...</div>
        </div>
      ) : activeTab === "dashboard" ? (
        <>
          {/* Three Lab Environment Cards */}
          <div className="row g-3 mb-4">
            {templates.map((tpl) => {
              const existing = sessions.find((s) => s.template_id === tpl.id);
              const isBusy = busyKey === `tpl-${tpl.slug}`;
              return (
                <div className="col-md-4" key={tpl.id}>
                  <div className="lb-card lb-card-hover p-4 h-100 d-flex flex-column justify-content-between">
                    <div>
                      <div className="d-flex align-items-start justify-content-between mb-3">
                        <LabIcon slug={tpl.slug} size={46} />
                        <StatusBadge
                          status={tpl.is_enabled ? "available" : "disabled"}
                        />
                      </div>
                      <h2 className="h5 fw-bold mb-1" style={{ color: "#172B4D" }}>
                        {tpl.name}
                      </h2>
                      <p className="text-secondary small mb-3">{tpl.description}</p>
                    </div>

                    <div className="d-flex align-items-center justify-content-between pt-2 border-top">
                      <span className="text-secondary" style={{ fontSize: "0.78rem" }}>
                        {tpl.cpu_limit} vCPU · {tpl.memory_limit_mb} MB
                      </span>
                      <button
                        type="button"
                        className="btn btn-sm btn-lb-primary d-inline-flex align-items-center gap-1"
                        disabled={!tpl.is_enabled || isBusy}
                        onClick={() => handleStartTemplate(tpl)}
                      >
                        <span>
                          {isBusy
                            ? "Launching..."
                            : existing?.status === "running"
                            ? "Open Lab"
                            : "Start Lab"}
                        </span>
                        <ArrowRight size={14} />
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Active Sessions & Recent Activity */}
          <div className="row g-3">
            <div className="col-lg-8">
              <div className="lb-card p-4 h-100">
                <div className="d-flex align-items-center justify-content-between mb-3">
                  <h3 className="h6 fw-bold mb-0">My Active Sessions</h3>
                  <button
                    type="button"
                    className="btn btn-link btn-sm p-0 text-decoration-none"
                    onClick={() => setActiveTab("my-labs")}
                  >
                    Manage all
                  </button>
                </div>

                {sessions.length === 0 ? (
                  <div
                    className="text-center py-4 rounded-3 border"
                    style={{ backgroundColor: "#F7F9FC", borderColor: "#E5EAF1" }}
                  >
                    <p className="text-secondary small mb-0">
                      No lab sessions yet. Select Python 3.12, C++, or MySQL 8 above to launch one.
                    </p>
                  </div>
                ) : (
                  <div className="d-flex flex-column gap-3">
                    {sessions.map((sess) => (
                      <div
                        key={sess.id}
                        className="p-3 rounded-3 border d-flex flex-column flex-md-row align-items-md-center justify-content-between gap-3"
                        style={{ borderColor: "#E5EAF1", backgroundColor: "#FFFFFF" }}
                      >
                        <div className="d-flex align-items-center gap-3">
                          <LabIcon slug={sess.template_slug} size={40} />
                          <div>
                            <div className="fw-semibold" style={{ color: "#172B4D" }}>
                              {sess.template_name} Lab
                            </div>
                            <div className="small text-secondary">
                              Created: {new Date(sess.created_at).toLocaleString()} · Last
                              activity:{" "}
                              {sess.last_activity_at
                                ? new Date(sess.last_activity_at).toLocaleTimeString()
                                : "—"}
                            </div>
                          </div>
                        </div>

                        <div className="d-flex align-items-center gap-2 flex-wrap">
                          <StatusBadge status={sess.status} />
                          <button
                            type="button"
                            className="btn btn-sm btn-lb-primary"
                            onClick={() => navigate(`/labs/${sess.id}`)}
                          >
                            Open Lab
                          </button>
                          {sess.status === "running" ? (
                            <button
                              type="button"
                              className="btn btn-sm btn-lb-outline"
                              disabled={busyKey === `stop-${sess.id}`}
                              onClick={() =>
                                setConfirmState({ open: true, type: "stop", session: sess })
                              }
                            >
                              Stop Lab
                            </button>
                          ) : (
                            <button
                              type="button"
                              className="btn btn-sm btn-lb-outline"
                              disabled={busyKey === `start-${sess.id}`}
                              onClick={() => handleSessionAction(sess.id, "start")}
                            >
                              Start
                            </button>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <div className="col-lg-4">
              <div className="lb-card p-4 h-100">
                <h3 className="h6 fw-bold mb-3">Recent Activity</h3>
                {activities.length === 0 ? (
                  <p className="text-secondary small mb-0">
                    No recent activity recorded yet.
                  </p>
                ) : (
                  <div className="d-flex flex-column gap-3">
                    {activities.slice(0, 6).map((act) => (
                      <div key={act.id} className="d-flex align-items-start gap-2">
                        <Clock size={16} className="text-secondary mt-1 flex-shrink-0" />
                        <div className="small">
                          <div className="fw-semibold" style={{ color: "#172B4D" }}>
                            {act.lab_name || "Lab"} —{" "}
                            <span className="text-capitalize">
                              {act.event_type.replaceAll("_", " ")}
                            </span>
                          </div>
                          <div className="text-secondary" style={{ fontSize: "0.78rem" }}>
                            {new Date(act.created_at).toLocaleString()}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        </>
      ) : activeTab === "my-labs" ? (
        <div className="lb-card p-4">
          <div className="d-flex align-items-center justify-content-between mb-3">
            <h2 className="h5 fw-bold mb-0">My Lab Sessions</h2>
            <button
              type="button"
              className="btn btn-sm btn-lb-outline"
              onClick={() => setActiveTab("dashboard")}
            >
              Launch New Lab
            </button>
          </div>
          {sessions.length === 0 ? (
            <p className="text-secondary small mb-0">No active or stopped lab sessions.</p>
          ) : (
            <div className="table-responsive">
              <table className="table lb-table mb-0">
                <thead>
                  <tr>
                    <th>Environment</th>
                    <th>Status</th>
                    <th>Volume</th>
                    <th>Resources</th>
                    <th>Last Activity</th>
                    <th className="text-end">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {sessions.map((sess) => (
                    <tr key={sess.id}>
                      <td>
                        <div className="d-flex align-items-center gap-2">
                          <LabIcon slug={sess.template_slug} size={32} />
                          <div>
                            <div className="fw-semibold">{sess.template_name}</div>
                            <div className="font-mono text-secondary small">
                              {sess.session_slug}
                            </div>
                          </div>
                        </div>
                      </td>
                      <td>
                        <StatusBadge status={sess.status} />
                      </td>
                      <td className="font-mono small">{sess.volume_name}</td>
                      <td className="small">
                        {sess.cpu_limit} vCPU / {sess.memory_limit_mb} MB
                      </td>
                      <td className="small text-secondary">
                        {sess.last_activity_at
                          ? new Date(sess.last_activity_at).toLocaleString()
                          : "—"}
                      </td>
                      <td className="text-end">
                        <div className="d-inline-flex gap-1">
                          <button
                            type="button"
                            className="btn btn-sm btn-lb-primary"
                            onClick={() => navigate(`/labs/${sess.id}`)}
                          >
                            Open
                          </button>
                          {sess.status === "running" ? (
                            <>
                              <button
                                type="button"
                                className="btn btn-sm btn-lb-outline"
                                title="Restart"
                                onClick={() => handleSessionAction(sess.id, "restart")}
                              >
                                <RotateCcw size={14} />
                              </button>
                              <button
                                type="button"
                                className="btn btn-sm btn-lb-outline"
                                title="Stop"
                                onClick={() =>
                                  setConfirmState({ open: true, type: "stop", session: sess })
                                }
                              >
                                <Square size={14} />
                              </button>
                            </>
                          ) : (
                            <button
                              type="button"
                              className="btn btn-sm btn-lb-outline"
                              title="Start"
                              onClick={() => handleSessionAction(sess.id, "start")}
                            >
                              <Play size={14} />
                            </button>
                          )}
                          <button
                            type="button"
                            className="btn btn-sm btn-lb-outline text-danger"
                            title="Delete"
                            onClick={() =>
                              setConfirmState({ open: true, type: "delete", session: sess })
                            }
                          >
                            <Trash2 size={14} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      ) : activeTab === "history" ? (
        <div className="lb-card p-4">
          <h2 className="h5 fw-bold mb-3">Session History</h2>
          {historyData.sessions.length === 0 ? (
            <p className="text-secondary small mb-0">No historical sessions found.</p>
          ) : (
            <div className="table-responsive">
              <table className="table lb-table mb-0">
                <thead>
                  <tr>
                    <th>Lab</th>
                    <th>Slug</th>
                    <th>Status</th>
                    <th>Created</th>
                    <th>Stopped</th>
                  </tr>
                </thead>
                <tbody>
                  {historyData.sessions.map((s) => (
                    <tr key={s.id}>
                      <td className="fw-semibold">{s.template_name}</td>
                      <td className="font-mono small">{s.session_slug}</td>
                      <td>
                        <StatusBadge status={s.status} />
                      </td>
                      <td className="small text-secondary">
                        {new Date(s.created_at).toLocaleString()}
                      </td>
                      <td className="small text-secondary">
                        {s.stopped_at ? new Date(s.stopped_at).toLocaleString() : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      ) : activeTab === "settings" ? (
        <div className="lb-card p-4" style={{ maxWidth: 560 }}>
          <h2 className="h5 fw-bold mb-3">Account Settings</h2>
          <form onSubmit={handleSaveProfile}>
            <div className="mb-3">
              <label htmlFor="settingsEmail" className="form-label small fw-semibold">
                Email Address
              </label>
              <input
                id="settingsEmail"
                type="email"
                className="form-control lb-input bg-light"
                value={user?.email || ""}
                disabled
              />
            </div>
            <div className="mb-3">
              <label htmlFor="settingsName" className="form-label small fw-semibold">
                Full Name
              </label>
              <input
                id="settingsName"
                type="text"
                className="form-control lb-input"
                value={profileName}
                onChange={(e) => setProfileName(e.target.value)}
                required
              />
            </div>
            <div className="mb-4 small text-secondary">
              Concurrent Session Quota: <strong>{user?.max_concurrent_sessions}</strong>
            </div>
            <button
              type="submit"
              className="btn btn-lb-primary btn-sm"
              disabled={profileSaving}
            >
              {profileSaving ? "Saving..." : "Save Profile"}
            </button>
          </form>
        </div>
      ) : (
        <div className="lb-card p-4">
          <h2 className="h5 fw-bold mb-3">Help & Support</h2>
          <div className="row g-3 small text-secondary">
            <div className="col-md-4">
              <div className="p-3 rounded-3 border h-100" style={{ borderColor: "#E5EAF1" }}>
                <div className="fw-bold text-dark mb-1">Python 3.12 & C++ Labs</div>
                <p className="mb-0">
                  Files saved in <code>/home/coder/workspace</code> reside on a persistent
                  Docker volume and survive container stops and restarts.
                </p>
              </div>
            </div>
            <div className="col-md-4">
              <div className="p-3 rounded-3 border h-100" style={{ borderColor: "#E5EAF1" }}>
                <div className="fw-bold text-dark mb-1">MySQL 8 Lab</div>
                <p className="mb-0">
                  Connect inside the IDE terminal using <code>mysql -u labstudent -p labdb</code>{" "}
                  with your session credentials.
                </p>
              </div>
            </div>
            <div className="col-md-4">
              <div className="p-3 rounded-3 border h-100" style={{ borderColor: "#E5EAF1" }}>
                <div className="fw-bold text-dark mb-1">Idle Timeout Policy</div>
                <p className="mb-0">
                  Inactive containers automatically stop after 30 minutes to free VM
                  resources while preserving your workspace data.
                </p>
              </div>
            </div>
          </div>
        </div>
      )}

      <ConfirmModal
        open={confirmState.open}
        title={
          confirmState.type === "delete"
            ? "Delete Lab Session"
            : "Stop Lab Session"
        }
        message={
          confirmState.type === "delete"
            ? `Delete ${confirmState.session?.template_name} session (${confirmState.session?.session_slug})? The container will be removed while your persistent workspace volume is preserved.`
            : `Stop ${confirmState.session?.template_name} session (${confirmState.session?.session_slug})? Your files remain saved in your persistent volume.`
        }
        confirmLabel={confirmState.type === "delete" ? "Delete Session" : "Stop Lab"}
        confirmVariant="danger"
        loading={Boolean(busyKey)}
        onConfirm={() =>
          handleSessionAction(confirmState.session.id, confirmState.type)
        }
        onCancel={() => setConfirmState({ open: false, type: "", session: null })}
      />
    </SidebarLayout>
  );
}

