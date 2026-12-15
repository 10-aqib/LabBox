import React, { useCallback, useEffect, useState } from "react";
import {
  Activity,
  Container,
  Cpu,
  DatabaseBackup,
  ExternalLink,
  HardDrive,
  Layers,
  LayoutDashboard,
  RefreshCw,
  RotateCcw,
  Search,
  Server,
  Settings,
  Square,
  Users,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import apiClient, { extractApiError } from "../api/client";
import ConfirmModal from "../components/ConfirmModal";
import LabIcon from "../components/LabIcon";
import SidebarLayout from "../components/SidebarLayout";
import StatusBadge from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";

const INSTRUCTOR_NAV = [
  { key: "overview", label: "Overview", icon: LayoutDashboard },
  { key: "sessions", label: "Active Sessions", icon: Container },
  { key: "templates", label: "Lab Templates", icon: Layers },
  { key: "monitoring", label: "Resource Monitoring", icon: Activity },
  { key: "backups", label: "Backup & Recovery", icon: DatabaseBackup },
  { key: "settings", label: "Settings", icon: Settings },
];

const PIE_COLORS = ["#246BFD", "#6366F1", "#16A36A", "#E5A23A"];

export default function InstructorDashboard() {
  const { user, logout } = useAuth();
  const [activeTab, setActiveTab] = useState("overview");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  // Overview state
  const [overview, setOverview] = useState(null);
  // Sessions state
  const [sessions, setSessions] = useState([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [selectedSession, setSelectedSession] = useState(null);
  // Templates state
  const [templates, setTemplates] = useState([]);
  const [editingTpl, setEditingTpl] = useState(null);
  // Monitoring state
  const [monitoring, setMonitoring] = useState(null);
  const [monitoringSubtab, setMonitoringSubtab] = useState("metrics");
  // Backups state
  const [backupData, setBackupData] = useState(null);
  const [selectedWorkspaceId, setSelectedWorkspaceId] = useState("");
  // Global config state
  const [globalConfig, setGlobalConfig] = useState(null);

  const [busy, setBusy] = useState(false);
  const [confirmAction, setConfirmAction] = useState({
    open: false,
    kind: "",
    payload: null,
  });
  const [restoreMode, setRestoreMode] = useState("new_volume");

  const fetchOverview = useCallback(async () => {
    try {
      const res = await apiClient.get("/instructor/dashboard");
      setOverview(res.data);
      setError("");
    } catch (err) {
      setError(extractApiError(err, "Failed to load instructor overview."));
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchSessions = useCallback(async () => {
    try {
      const res = await apiClient.get("/instructor/sessions", {
        params: { q: searchTerm || undefined, status: statusFilter || undefined },
      });
      setSessions(res.data.sessions || []);
    } catch (err) {
      setError(extractApiError(err, "Failed to load sessions."));
    }
  }, [searchTerm, statusFilter]);

  const fetchTemplates = useCallback(async () => {
    try {
      const res = await apiClient.get("/instructor/templates");
      setTemplates(res.data.templates || []);
    } catch (err) {
      setError(extractApiError(err, "Failed to load lab templates."));
    }
  }, []);

  const fetchMonitoring = useCallback(async () => {
    try {
      const res = await apiClient.get("/instructor/monitoring");
      setMonitoring(res.data);
    } catch (err) {
      setError(extractApiError(err, "Failed to load monitoring telemetry."));
    }
  }, []);

  const fetchBackups = useCallback(async () => {
    try {
      const res = await apiClient.get("/instructor/backups");
      setBackupData(res.data);
      if (!selectedWorkspaceId && res.data.workspaces?.length > 0) {
        setSelectedWorkspaceId(String(res.data.workspaces[0].id));
      }
    } catch (err) {
      setError(extractApiError(err, "Failed to load backups."));
    }
  }, [selectedWorkspaceId]);

  const fetchConfig = useCallback(async () => {
    try {
      const res = await apiClient.get("/instructor/config");
      setGlobalConfig(res.data.config);
    } catch (err) {
      setError(extractApiError(err, "Failed to load global settings."));
    }
  }, []);

  useEffect(() => {
    fetchOverview();
  }, [fetchOverview]);

  useEffect(() => {
    if (activeTab === "sessions") fetchSessions();
    if (activeTab === "templates") fetchTemplates();
    if (activeTab === "monitoring") fetchMonitoring();
    if (activeTab === "backups") fetchBackups();
    if (activeTab === "settings") fetchConfig();
  }, [
    activeTab,
    fetchSessions,
    fetchTemplates,
    fetchMonitoring,
    fetchBackups,
    fetchConfig,
  ]);

  const handleStopOrRestart = async (sessionId, action) => {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await apiClient.post(`/instructor/sessions/${sessionId}/${action}`);
      setNotice(`Session ${action} completed.`);
      setConfirmAction({ open: false, kind: "", payload: null });
      await Promise.all([fetchOverview(), fetchSessions()]);
    } catch (err) {
      setError(extractApiError(err, `Failed to ${action} session.`));
    } finally {
      setBusy(false);
    }
  };

  const handleSaveTemplate = async (e) => {
    e.preventDefault();
    if (!editingTpl) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await apiClient.put(`/instructor/templates/${editingTpl.id}`, {
        name: editingTpl.name,
        version: editingTpl.version,
        description: editingTpl.description,
        is_enabled: editingTpl.is_enabled,
        cpu_limit: Number(editingTpl.cpu_limit),
        memory_limit_mb: Number(editingTpl.memory_limit_mb),
        max_sessions_per_user: Number(editingTpl.max_sessions_per_user),
        idle_timeout_minutes: Number(editingTpl.idle_timeout_minutes),
      });
      setNotice(`${editingTpl.name} template configuration saved.`);
      setEditingTpl(null);
      await fetchTemplates();
    } catch (err) {
      setError(extractApiError(err, "Failed to update template."));
    } finally {
      setBusy(false);
    }
  };

  const handleCreateBackup = async () => {
    if (!selectedWorkspaceId) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await apiClient.post("/instructor/backups", {
        workspace_id: Number(selectedWorkspaceId),
      });
      setNotice("Workspace backup created and verified.");
      await fetchBackups();
    } catch (err) {
      setError(extractApiError(err, "Backup operation failed."));
      await fetchBackups();
    } finally {
      setBusy(false);
    }
  };

  const handleRestoreBackup = async (backupId) => {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const res = await apiClient.post(`/instructor/backups/${backupId}/restore`, {
        confirm_overwrite: true,
        target_mode: restoreMode,
      });
      setNotice(
        `Backup restored cleanly to volume ${res.data.target_volume} (SHA-256 verified).`
      );
      setConfirmAction({ open: false, kind: "", payload: null });
      await fetchBackups();
    } catch (err) {
      setError(extractApiError(err, "Restore operation failed."));
    } finally {
      setBusy(false);
    }
  };

  const handleSaveConfig = async (e) => {
    e.preventDefault();
    if (!globalConfig) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const res = await apiClient.put("/instructor/config", {
        max_total_containers: Number(globalConfig.max_total_containers),
        default_max_sessions_per_student: Number(
          globalConfig.default_max_sessions_per_student
        ),
        default_cpu_limit: Number(globalConfig.default_cpu_limit),
        default_memory_limit_mb: Number(globalConfig.default_memory_limit_mb),
        default_idle_timeout_minutes: Number(globalConfig.default_idle_timeout_minutes),
        preserve_workspace_on_delete: Boolean(globalConfig.preserve_workspace_on_delete),
      });
      setGlobalConfig(res.data.config);
      setNotice("Global resource configuration updated.");
    } catch (err) {
      setError(extractApiError(err, "Failed to update global configuration."));
    } finally {
      setBusy(false);
    }
  };

  const handleTriggerIdleCleanup = async () => {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const res = await apiClient.post("/instructor/sessions/cleanup-idle");
      setNotice(
        `Idle cleanup checked ${res.data.checked} running session(s); stopped ${res.data.stopped_session_ids.length}.`
      );
      await fetchOverview();
    } catch (err) {
      setError(extractApiError(err, "Idle cleanup trigger failed."));
    } finally {
      setBusy(false);
    }
  };

  const telemetry = overview?.telemetry;
  const stats = overview?.stats;
  const dockerAvailable = telemetry?.docker?.available;
  const promAvailable = telemetry?.prometheus?.available;
  const hasDistributionData = (overview?.lab_distribution || []).some(
    (d) => d.count > 0
  );

  const headerRight = (
    <div className="d-flex align-items-center gap-2 flex-wrap">
      <StatusBadge
        status={dockerAvailable ? "healthy" : "unavailable"}
        label={dockerAvailable ? "Docker Healthy" : "Docker Unavailable"}
      />
      <StatusBadge
        status={promAvailable ? "healthy" : "unavailable"}
        label={promAvailable ? "Prometheus Live" : "Telemetry Offline"}
      />
      <button
        type="button"
        className="btn btn-sm btn-lb-outline d-inline-flex align-items-center gap-1"
        onClick={() => {
          if (activeTab === "overview") fetchOverview();
          if (activeTab === "sessions") fetchSessions();
          if (activeTab === "templates") fetchTemplates();
          if (activeTab === "monitoring") fetchMonitoring();
          if (activeTab === "backups") fetchBackups();
        }}
      >
        <RefreshCw size={14} />
        <span className="d-none d-sm-inline">Refresh</span>
      </button>
    </div>
  );

  return (
    <SidebarLayout
      navItems={INSTRUCTOR_NAV}
      activeKey={activeTab}
      onSelect={setActiveTab}
      user={user}
      onLogout={logout}
      headerTitle="Dashboard Overview"
      headerSubtitle="Real-time insights into your containerized lab environment"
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

      {loading && !overview && activeTab === "overview" ? (
        <div className="lb-card p-5 text-center">
          <div className="spinner-border text-primary mb-2" role="status" />
          <div className="text-secondary small">Loading instructor control center...</div>
        </div>
      ) : activeTab === "overview" ? (
        <>
          {/* KPI Cards */}
          <div className="row g-3 mb-4">
            {[
              {
                label: "Active Sessions",
                value: stats?.active_sessions ?? 0,
                sub: `${stats?.total_students ?? 0} registered students`,
                icon: Users,
                bg: "#EEF4FF",
                color: "#246BFD",
              },
              {
                label: "Running Containers",
                value:
                  stats?.running_containers !== null &&
                  stats?.running_containers !== undefined
                    ? stats.running_containers
                    : "Unavailable",
                sub: dockerAvailable ? "Docker Engine live" : "Docker Engine unreachable",
                icon: Container,
                bg: "#ECFDF5",
                color: "#16A36A",
              },
              {
                label: "CPU Utilization",
                value:
                  stats?.avg_cpu_percent !== null &&
                  stats?.avg_cpu_percent !== undefined
                    ? `${stats.avg_cpu_percent}%`
                    : "No Telemetry",
                sub: `Source: ${telemetry?.telemetry_source || "unavailable"}`,
                icon: Cpu,
                bg: "#F5F3FF",
                color: "#6366F1",
              },
              {
                label: "Memory Utilization",
                value:
                  stats?.total_memory_mb !== null &&
                  stats?.total_memory_mb !== undefined
                    ? `${stats.total_memory_mb} MB`
                    : "No Telemetry",
                sub: promAvailable ? "Prometheus cAdvisor" : "Direct container stats",
                icon: HardDrive,
                bg: "#FFFBEB",
                color: "#E5A23A",
              },
            ].map((kpi) => {
              const Icon = kpi.icon;
              return (
                <div className="col-sm-6 col-xl-3" key={kpi.label}>
                  <div className="lb-card p-3 h-100">
                    <div className="d-flex align-items-center gap-3">
                      <div
                        className="rounded-3 d-flex align-items-center justify-content-center flex-shrink-0"
                        style={{ width: 44, height: 44, backgroundColor: kpi.bg, color: kpi.color }}
                      >
                        <Icon size={20} />
                      </div>
                      <div>
                        <div className="small text-secondary">{kpi.label}</div>
                        <div className="h4 fw-bold mb-0" style={{ color: "#172B4D" }}>
                          {kpi.value}
                        </div>
                        <div className="text-secondary" style={{ fontSize: "0.75rem" }}>
                          {kpi.sub}
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Charts Row */}
          <div className="row g-3 mb-4">
            <div className="col-lg-4">
              <div className="lb-card p-3 h-100">
                <h3 className="h6 fw-bold mb-3">CPU Usage Over Time</h3>
                {telemetry?.timeseries?.length > 0 ? (
                  <ResponsiveContainer width="100%" height={200}>
                    <AreaChart data={telemetry.timeseries}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF1" />
                      <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} unit="%" />
                      <Tooltip />
                      <Area
                        type="monotone"
                        dataKey="cpu_percent"
                        stroke="#246BFD"
                        fill="#EEF4FF"
                        strokeWidth={2}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                ) : (
                  <div
                    className="d-flex align-items-center justify-content-center text-center rounded-3 p-4"
                    style={{ height: 200, backgroundColor: "#F7F9FC" }}
                  >
                    <div className="small text-secondary">
                      {promAvailable
                        ? "No running lab container series in the last hour."
                        : "Prometheus telemetry is currently unavailable."}
                    </div>
                  </div>
                )}
              </div>
            </div>

            <div className="col-lg-4">
              <div className="lb-card p-3 h-100">
                <h3 className="h6 fw-bold mb-3">Memory Usage (MB)</h3>
                {telemetry?.timeseries?.length > 0 ? (
                  <ResponsiveContainer width="100%" height={200}>
                    <AreaChart data={telemetry.timeseries}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF1" />
                      <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Area
                        type="monotone"
                        dataKey="memory_mb"
                        stroke="#6366F1"
                        fill="#EEF2FF"
                        strokeWidth={2}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                ) : (
                  <div
                    className="d-flex align-items-center justify-content-center text-center rounded-3 p-4"
                    style={{ height: 200, backgroundColor: "#F7F9FC" }}
                  >
                    <div className="small text-secondary">
                      {promAvailable
                        ? "No memory telemetry series recorded yet."
                        : "Prometheus telemetry is currently unavailable."}
                    </div>
                  </div>
                )}
              </div>
            </div>

            <div className="col-lg-4">
              <div className="lb-card p-3 h-100">
                <h3 className="h6 fw-bold mb-3">Lab Distribution</h3>
                {hasDistributionData ? (
                  <div className="d-flex align-items-center gap-2">
                    <ResponsiveContainer width="55%" height={200}>
                      <PieChart>
                        <Pie
                          data={overview.lab_distribution}
                          dataKey="count"
                          nameKey="name"
                          innerRadius={45}
                          outerRadius={75}
                          paddingAngle={3}
                        >
                          {overview.lab_distribution.map((entry, idx) => (
                            <Cell
                              key={entry.slug}
                              fill={PIE_COLORS[idx % PIE_COLORS.length]}
                            />
                          ))}
                        </Pie>
                        <Tooltip />
                      </PieChart>
                    </ResponsiveContainer>
                    <div className="d-flex flex-column gap-2 small">
                      {overview.lab_distribution.map((d, idx) => (
                        <div key={d.slug} className="d-flex align-items-center gap-2">
                          <span
                            className="rounded-circle d-inline-block"
                            style={{
                              width: 10,
                              height: 10,
                              backgroundColor: PIE_COLORS[idx % PIE_COLORS.length],
                            }}
                          />
                          <span>
                            {d.name}: <strong>{d.count}</strong>
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                ) : (
                  <div
                    className="d-flex align-items-center justify-content-center text-center rounded-3 p-4"
                    style={{ height: 200, backgroundColor: "#F7F9FC" }}
                  >
                    <div className="small text-secondary">
                      No lab sessions have been created yet.
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Active Container Table */}
          <div className="lb-card p-4">
            <div className="d-flex align-items-center justify-content-between mb-3">
              <h3 className="h6 fw-bold mb-0">Active Student Containers</h3>
              <button
                type="button"
                className="btn btn-sm btn-lb-outline"
                onClick={() => setActiveTab("sessions")}
              >
                View All Sessions
              </button>
            </div>
            {(overview?.active_sessions || []).length === 0 ? (
              <p className="text-secondary small mb-0">
                No active student containers running right now.
              </p>
            ) : (
              <div className="table-responsive">
                <table className="table lb-table mb-0">
                  <thead>
                    <tr>
                      <th>Student</th>
                      <th>Lab Environment</th>
                      <th>Status</th>
                      <th>Quota</th>
                      <th>Created At</th>
                      <th className="text-end">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {overview.active_sessions.map((s) => (
                      <tr key={s.id}>
                        <td>
                          <div className="fw-semibold">{s.student?.full_name}</div>
                          <div className="small text-secondary">{s.student?.email}</div>
                        </td>
                        <td>{s.template_name}</td>
                        <td>
                          <StatusBadge status={s.status} />
                        </td>
                        <td className="small">
                          {s.cpu_limit} vCPU · {s.memory_limit_mb} MB
                        </td>
                        <td className="small text-secondary">
                          {new Date(s.created_at).toLocaleString()}
                        </td>
                        <td className="text-end">
                          <button
                            type="button"
                            className="btn btn-sm btn-lb-outline text-danger"
                            onClick={() =>
                              setConfirmAction({
                                open: true,
                                kind: "stop_session",
                                payload: s,
                              })
                            }
                          >
                            Stop
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      ) : activeTab === "sessions" ? (
        <div className="lb-card p-4">
          <div className="d-flex flex-column flex-md-row align-items-md-center justify-content-between gap-2 mb-3">
            <h2 className="h5 fw-bold mb-0">Student Lab Sessions</h2>
            <div className="d-flex gap-2">
              <div className="input-group input-group-sm" style={{ maxWidth: 240 }}>
                <span className="input-group-text bg-white">
                  <Search size={14} />
                </span>
                <input
                  type="text"
                  className="form-control lb-input"
                  placeholder="Search student or slug..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                />
              </div>
              <select
                className="form-select form-select-sm lb-input"
                style={{ maxWidth: 140 }}
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
              >
                <option value="">All Statuses</option>
                <option value="running">Running</option>
                <option value="stopped">Stopped</option>
                <option value="error">Error</option>
              </select>
              <button
                type="button"
                className="btn btn-sm btn-lb-primary"
                onClick={fetchSessions}
              >
                Filter
              </button>
            </div>
          </div>

          {sessions.length === 0 ? (
            <p className="text-secondary small mb-0">No matching lab sessions found.</p>
          ) : (
            <div className="table-responsive">
              <table className="table lb-table mb-0">
                <thead>
                  <tr>
                    <th>Student</th>
                    <th>Lab Environment</th>
                    <th>Status</th>
                    <th>CPU / Memory</th>
                    <th>Created At</th>
                    <th className="text-end">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {sessions.map((s) => (
                    <tr key={s.id}>
                      <td>
                        <div className="fw-semibold">{s.student?.full_name}</div>
                        <div className="small text-secondary">{s.student?.email}</div>
                      </td>
                      <td>
                        <div className="d-flex align-items-center gap-2">
                          <LabIcon slug={s.template_slug} size={30} />
                          <div>
                            <div className="fw-semibold">{s.template_name}</div>
                            <div className="font-mono small text-secondary">
                              {s.session_slug}
                            </div>
                          </div>
                        </div>
                      </td>
                      <td>
                        <StatusBadge status={s.status} />
                      </td>
                      <td className="small">
                        {s.live_stats
                          ? `${s.live_stats.cpu_percent}% / ${s.live_stats.memory_usage_mb} MB`
                          : `${s.cpu_limit} vCPU / ${s.memory_limit_mb} MB`}
                      </td>
                      <td className="small text-secondary">
                        {new Date(s.created_at).toLocaleString()}
                      </td>
                      <td className="text-end">
                        <div className="d-inline-flex gap-1">
                          <button
                            type="button"
                            className="btn btn-sm btn-lb-outline"
                            onClick={() => setSelectedSession(s)}
                          >
                            Details
                          </button>
                          {s.status === "running" && (
                            <>
                              <button
                                type="button"
                                className="btn btn-sm btn-lb-outline"
                                title="Restart"
                                onClick={() => handleStopOrRestart(s.id, "restart")}
                              >
                                <RotateCcw size={14} />
                              </button>
                              <button
                                type="button"
                                className="btn btn-sm btn-lb-outline text-danger"
                                title="Stop"
                                onClick={() =>
                                  setConfirmAction({
                                    open: true,
                                    kind: "stop_session",
                                    payload: s,
                                  })
                                }
                              >
                                <Square size={14} />
                              </button>
                            </>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {selectedSession && (
            <div className="mt-3 p-3 rounded-3 border" style={{ backgroundColor: "#F7F9FC" }}>
              <div className="d-flex justify-content-between align-items-center mb-2">
                <h3 className="h6 fw-bold mb-0">
                  Session Details — {selectedSession.session_slug}
                </h3>
                <button
                  type="button"
                  className="btn btn-sm btn-lb-outline"
                  onClick={() => setSelectedSession(null)}
                >
                  Close
                </button>
              </div>
              <div className="row g-2 small">
                <div className="col-md-4">
                  <strong>Container:</strong> {selectedSession.container_name || "—"}
                </div>
                <div className="col-md-4">
                  <strong>Volume:</strong> {selectedSession.volume_name || "—"}
                </div>
                <div className="col-md-4">
                  <strong>IDE URL:</strong> {selectedSession.ide_url || "—"}
                </div>
              </div>
            </div>
          )}
        </div>
      ) : activeTab === "templates" ? (
        <div className="row g-3">
          {templates.map((tpl) => (
            <div className="col-lg-4" key={tpl.id}>
              <div className="lb-card p-4 h-100 d-flex flex-column justify-content-between">
                <div>
                  <div className="d-flex align-items-start justify-content-between mb-3">
                    <LabIcon slug={tpl.slug} size={44} />
                    <StatusBadge status={tpl.is_enabled ? "available" : "disabled"} />
                  </div>
                  <h3 className="h5 fw-bold mb-1">{tpl.name}</h3>
                  <div className="small text-secondary mb-2">Version: {tpl.version}</div>
                  <p className="small text-secondary">{tpl.description}</p>
                  <div
                    className="p-2 rounded-3 border font-mono small mb-3"
                    style={{ backgroundColor: "#F7F9FC", borderColor: "#E5EAF1" }}
                  >
                    Image: {tpl.docker_image}
                  </div>
                  <ul className="list-unstyled small text-secondary mb-3">
                    <li>CPU Limit: <strong>{tpl.cpu_limit} vCPU</strong></li>
                    <li>Memory Limit: <strong>{tpl.memory_limit_mb} MB</strong></li>
                    <li>Max Sessions / Student: <strong>{tpl.max_sessions_per_user}</strong></li>
                    <li>Idle Timeout: <strong>{tpl.idle_timeout_minutes} min</strong></li>
                  </ul>
                </div>

                <button
                  type="button"
                  className="btn btn-sm btn-lb-primary w-100"
                  onClick={() => setEditingTpl({ ...tpl })}
                >
                  Configure Template
                </button>
              </div>
            </div>
          ))}

          {editingTpl && (
            <div className="col-12">
              <div className="lb-card p-4 mt-2">
                <h3 className="h6 fw-bold mb-3">
                  Edit Template: {editingTpl.name} ({editingTpl.slug})
                </h3>
                <form onSubmit={handleSaveTemplate} className="row g-3">
                  <div className="col-md-3">
                    <label className="form-label small fw-semibold">CPU Limit (vCPU)</label>
                    <input
                      type="number"
                      step="0.25"
                      min="0.25"
                      max="4"
                      className="form-control lb-input"
                      value={editingTpl.cpu_limit}
                      onChange={(e) =>
                        setEditingTpl({ ...editingTpl, cpu_limit: e.target.value })
                      }
                    />
                  </div>
                  <div className="col-md-3">
                    <label className="form-label small fw-semibold">Memory Limit (MB)</label>
                    <input
                      type="number"
                      step="128"
                      min="128"
                      max="8192"
                      className="form-control lb-input"
                      value={editingTpl.memory_limit_mb}
                      onChange={(e) =>
                        setEditingTpl({
                          ...editingTpl,
                          memory_limit_mb: e.target.value,
                        })
                      }
                    />
                  </div>
                  <div className="col-md-2">
                    <label className="form-label small fw-semibold">Quota / Student</label>
                    <input
                      type="number"
                      min="1"
                      max="5"
                      className="form-control lb-input"
                      value={editingTpl.max_sessions_per_user}
                      onChange={(e) =>
                        setEditingTpl({
                          ...editingTpl,
                          max_sessions_per_user: e.target.value,
                        })
                      }
                    />
                  </div>
                  <div className="col-md-2">
                    <label className="form-label small fw-semibold">Idle Timeout (min)</label>
                    <input
                      type="number"
                      min="5"
                      max="240"
                      className="form-control lb-input"
                      value={editingTpl.idle_timeout_minutes}
                      onChange={(e) =>
                        setEditingTpl({
                          ...editingTpl,
                          idle_timeout_minutes: e.target.value,
                        })
                      }
                    />
                  </div>
                  <div className="col-md-2 d-flex align-items-end">
                    <div className="form-check form-switch mb-2">
                      <input
                        id="tplEnabled"
                        className="form-check-input"
                        type="checkbox"
                        checked={editingTpl.is_enabled}
                        onChange={(e) =>
                          setEditingTpl({
                            ...editingTpl,
                            is_enabled: e.target.checked,
                          })
                        }
                      />
                      <label htmlFor="tplEnabled" className="form-check-label small fw-semibold">
                        Enabled
                      </label>
                    </div>
                  </div>
                  <div className="col-12 d-flex gap-2">
                    <button type="submit" className="btn btn-sm btn-lb-primary" disabled={busy}>
                      {busy ? "Saving..." : "Save Template"}
                    </button>
                    <button
                      type="button"
                      className="btn btn-sm btn-lb-outline"
                      onClick={() => setEditingTpl(null)}
                    >
                      Cancel
                    </button>
                  </div>
                </form>
              </div>
            </div>
          )}
        </div>
      ) : activeTab === "monitoring" ? (
        <div className="lb-card p-4">
          <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-3 border-bottom pb-2">
            <div className="d-flex gap-2">
              {[
                { key: "metrics", label: "Monitoring" },
                { key: "events", label: "Recent Events" },
                { key: "health", label: "System Health" },
              ].map((sub) => (
                <button
                  key={sub.key}
                  type="button"
                  className={`btn btn-sm ${
                    monitoringSubtab === sub.key ? "btn-lb-primary" : "btn-lb-outline"
                  }`}
                  onClick={() => setMonitoringSubtab(sub.key)}
                >
                  {sub.label}
                </button>
              ))}
            </div>

            {monitoring?.telemetry?.grafana?.url && (
              <a
                href={monitoring.telemetry.grafana.url}
                target="_blank"
                rel="noreferrer"
                className="btn btn-sm btn-lb-outline d-inline-flex align-items-center gap-1"
              >
                <span>Open Grafana</span>
                <ExternalLink size={14} />
              </a>
            )}
          </div>

          {monitoringSubtab === "metrics" && (
            <div className="row g-3">
              <div className="col-lg-8">
                <h3 className="h6 fw-bold mb-2">Container Metrics (Prometheus)</h3>
                {monitoring?.telemetry?.timeseries?.length > 0 ? (
                  <ResponsiveContainer width="100%" height={240}>
                    <AreaChart data={monitoring.telemetry.timeseries}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF1" />
                      <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Area
                        type="monotone"
                        dataKey="cpu_percent"
                        name="CPU %"
                        stroke="#246BFD"
                        fill="#EEF4FF"
                      />
                      <Area
                        type="monotone"
                        dataKey="memory_mb"
                        name="Memory MB"
                        stroke="#6366F1"
                        fill="#EEF2FF"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                ) : (
                  <div
                    className="p-4 rounded-3 border text-secondary small"
                    style={{ backgroundColor: "#F7F9FC" }}
                  >
                    {monitoring?.telemetry?.prometheus?.error ||
                      "No active Prometheus time-series metrics available."}
                  </div>
                )}
              </div>

              <div className="col-lg-4">
                <h3 className="h6 fw-bold mb-2">Infrastructure Overview</h3>
                <div className="d-flex flex-column gap-2">
                  <div className="p-3 rounded-3 border d-flex justify-content-between align-items-center">
                    <div className="d-flex align-items-center gap-2">
                      <Server size={18} className="text-primary" />
                      <span className="small fw-semibold">Docker Engine</span>
                    </div>
                    <StatusBadge
                      status={monitoring?.telemetry?.docker?.available ? "healthy" : "unavailable"}
                    />
                  </div>
                  <div className="p-3 rounded-3 border d-flex justify-content-between align-items-center">
                    <div className="d-flex align-items-center gap-2">
                      <Activity size={18} className="text-primary" />
                      <span className="small fw-semibold">Prometheus</span>
                    </div>
                    <StatusBadge
                      status={
                        monitoring?.telemetry?.prometheus?.available ? "healthy" : "unavailable"
                      }
                    />
                  </div>
                  <div className="p-3 rounded-3 border d-flex justify-content-between align-items-center">
                    <div className="d-flex align-items-center gap-2">
                      <Cpu size={18} className="text-primary" />
                      <span className="small fw-semibold">cAdvisor</span>
                    </div>
                    <StatusBadge
                      status={
                        monitoring?.telemetry?.cadvisor?.available ? "healthy" : "unavailable"
                      }
                    />
                  </div>
                </div>
              </div>
            </div>
          )}

          {monitoringSubtab === "events" && (
            <div className="table-responsive">
              <table className="table lb-table mb-0">
                <thead>
                  <tr>
                    <th>Timestamp</th>
                    <th>Action</th>
                    <th>Resource</th>
                    <th>Actor</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {(monitoring?.recent_audits || []).map((ev) => (
                    <tr key={ev.id}>
                      <td className="small text-secondary">
                        {new Date(ev.created_at).toLocaleString()}
                      </td>
                      <td className="font-mono small">{ev.action}</td>
                      <td className="small">
                        {ev.resource_type} {ev.resource_id ? `#${ev.resource_id}` : ""}
                      </td>
                      <td className="small">{ev.actor_email || "system"}</td>
                      <td>
                        <StatusBadge
                          status={ev.status === "success" ? "completed" : "failed"}
                          label={ev.status}
                        />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {monitoringSubtab === "health" && (
            <div className="small text-secondary">
              <pre className="p-3 rounded-3 bg-light border mb-0">
                {JSON.stringify(monitoring?.telemetry, null, 2)}
              </pre>
            </div>
          )}
        </div>
      ) : activeTab === "backups" ? (
        <div className="d-flex flex-column gap-3">
          <div className="lb-card p-4">
            <div className="row g-3 align-items-end">
              <div className="col-md-5">
                <h2 className="h5 fw-bold mb-1">Backup & Recovery</h2>
                <p className="text-secondary small mb-0">
                  Azure Blob Storage:{" "}
                  <StatusBadge
                    status={
                      backupData?.summary?.azure_configured ? "healthy" : "not_configured"
                    }
                    label={
                      backupData?.summary?.azure_configured
                        ? "Azure Configured"
                        : "Local Staging Only"
                    }
                  />
                </p>
                <div className="small text-secondary mt-2">
                  Last successful backup:{" "}
                  <strong>
                    {backupData?.summary?.last_successful_backup?.completed_at
                      ? new Date(
                          backupData.summary.last_successful_backup.completed_at
                        ).toLocaleString()
                      : "None yet"}
                  </strong>
                </div>
              </div>

              <div className="col-md-4">
                <label className="form-label small fw-semibold">
                  Select Student Workspace
                </label>
                <select
                  className="form-select lb-input"
                  value={selectedWorkspaceId}
                  onChange={(e) => setSelectedWorkspaceId(e.target.value)}
                >
                  <option value="">Choose workspace...</option>
                  {(backupData?.workspaces || []).map((w) => (
                    <option key={w.id} value={w.id}>
                      {w.student_name} — {w.lab_name} ({w.volume_name})
                    </option>
                  ))}
                </select>
              </div>

              <div className="col-md-3">
                <button
                  type="button"
                  className="btn btn-lb-primary w-100"
                  disabled={!selectedWorkspaceId || busy}
                  onClick={handleCreateBackup}
                >
                  {busy ? "Creating Backup..." : "Create Snapshot"}
                </button>
              </div>
            </div>
          </div>

          <div className="lb-card p-4">
            <h3 className="h6 fw-bold mb-3">Available Backup Snapshots</h3>
            {(backupData?.backups || []).length === 0 ? (
              <p className="text-secondary small mb-0">No backup snapshots recorded yet.</p>
            ) : (
              <div className="table-responsive">
                <table className="table lb-table mb-0">
                  <thead>
                    <tr>
                      <th>Workspace</th>
                      <th>Student / Lab</th>
                      <th>Provider</th>
                      <th>Size</th>
                      <th>Status</th>
                      <th>Timestamp</th>
                      <th className="text-end">Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {backupData.backups.map((b) => (
                      <tr key={b.id}>
                        <td className="font-mono small">{b.volume_name}</td>
                        <td className="small">
                          {b.student_name} · {b.lab_name}
                        </td>
                        <td className="small">{b.storage_provider}</td>
                        <td className="small">{b.size_bytes} B</td>
                        <td>
                          <StatusBadge status={b.status} />
                        </td>
                        <td className="small text-secondary">
                          {new Date(b.created_at).toLocaleString()}
                        </td>
                        <td className="text-end">
                          <button
                            type="button"
                            className="btn btn-sm btn-lb-outline"
                            disabled={
                              busy || !["completed", "restored"].includes(b.status)
                            }
                            onClick={() =>
                              setConfirmAction({
                                open: true,
                                kind: "restore_backup",
                                payload: b,
                              })
                            }
                          >
                            Restore
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="lb-card p-4" style={{ maxWidth: 640 }}>
          <h2 className="h5 fw-bold mb-3">Global Resource & Idle Policy</h2>
          {globalConfig && (
            <form onSubmit={handleSaveConfig} className="row g-3">
              <div className="col-md-6">
                <label className="form-label small fw-semibold">
                  Max Total Running Containers
                </label>
                <input
                  type="number"
                  className="form-control lb-input"
                  value={globalConfig.max_total_containers}
                  onChange={(e) =>
                    setGlobalConfig({
                      ...globalConfig,
                      max_total_containers: e.target.value,
                    })
                  }
                />
              </div>
              <div className="col-md-6">
                <label className="form-label small fw-semibold">
                  Default Idle Timeout (minutes)
                </label>
                <input
                  type="number"
                  className="form-control lb-input"
                  value={globalConfig.default_idle_timeout_minutes}
                  onChange={(e) =>
                    setGlobalConfig({
                      ...globalConfig,
                      default_idle_timeout_minutes: e.target.value,
                    })
                  }
                />
              </div>
              <div className="col-12">
                <div className="form-check">
                  <input
                    id="preserveWs"
                    type="checkbox"
                    className="form-check-input"
                    checked={globalConfig.preserve_workspace_on_delete}
                    onChange={(e) =>
                      setGlobalConfig({
                        ...globalConfig,
                        preserve_workspace_on_delete: e.target.checked,
                      })
                    }
                  />
                  <label htmlFor="preserveWs" className="form-check-label small">
                    Preserve student Docker workspace volume when session is deleted
                  </label>
                </div>
              </div>
              <div className="col-12 d-flex gap-2">
                <button type="submit" className="btn btn-sm btn-lb-primary" disabled={busy}>
                  Save Global Policy
                </button>
                <button
                  type="button"
                  className="btn btn-sm btn-lb-outline"
                  disabled={busy}
                  onClick={handleTriggerIdleCleanup}
                >
                  Run Idle Cleanup Now
                </button>
              </div>
            </form>
          )}
        </div>
      )}

      <ConfirmModal
        open={confirmAction.open}
        title={
          confirmAction.kind === "restore_backup"
            ? "Confirm Backup Restore"
            : "Stop Student Container"
        }
        message={
          confirmAction.kind === "restore_backup"
            ? `Restore snapshot #${confirmAction.payload?.id} (${confirmAction.payload?.volume_name})? Choose whether to restore safely into a new volume or in-place after an automatic pre-restore snapshot.`
            : `Stop session ${confirmAction.payload?.session_slug} for ${confirmAction.payload?.student?.full_name}?`
        }
        confirmLabel={
          confirmAction.kind === "restore_backup" ? "Execute Restore" : "Stop Container"
        }
        confirmVariant={confirmAction.kind === "restore_backup" ? "primary" : "danger"}
        loading={busy}
        onConfirm={() => {
          if (confirmAction.kind === "restore_backup") {
            handleRestoreBackup(confirmAction.payload.id);
          } else {
            handleStopOrRestart(confirmAction.payload.id, "stop");
          }
        }}
        onCancel={() => setConfirmAction({ open: false, kind: "", payload: null })}
      >
        {confirmAction.kind === "restore_backup" && (
          <div className="mt-2">
            <label className="form-label small fw-semibold">Restore Target Mode</label>
            <select
              className="form-select form-select-sm lb-input"
              value={restoreMode}
              onChange={(e) => setRestoreMode(e.target.value)}
            >
              <option value="new_volume">
                Restore to new non-destructive volume (Recommended)
              </option>
              <option value="in_place">
                Overwrite existing volume (creates safety snapshot first)
              </option>
            </select>
          </div>
        )}
      </ConfirmModal>
    </SidebarLayout>
  );
}

