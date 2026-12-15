import React, { useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  CloudUpload,
  Code2,
  Cpu,
  HardDrive,
  Layers,
  Lock,
  Menu,
  ShieldCheck,
  Terminal,
  X,
  Zap,
} from "lucide-react";
import BrandLogo from "../components/BrandLogo";
import { useAuth } from "../context/AuthContext";

const FEATURES = [
  {
    icon: Zap,
    title: "Instant Lab Provisioning",
    desc: "Launch isolated Python 3.12, C++, or MySQL 8 containers in seconds directly from the portal.",
  },
  {
    icon: Lock,
    title: "Isolated Programming Environments",
    desc: "Dedicated non-privileged Docker containers with CPU, memory, and network isolation per student.",
  },
  {
    icon: Code2,
    title: "Browser-Based VS Code",
    desc: "Full code-server workspace with integrated terminal, file explorer, and language tooling in any browser.",
  },
  {
    icon: HardDrive,
    title: "Persistent Workspaces",
    desc: "Docker persistent volumes retain your source files and databases safely across stops and restarts.",
  },
  {
    icon: CloudUpload,
    title: "Automated Cloud Backup",
    desc: "Scheduled snapshots with SHA-256 verification uploaded to Azure Blob Storage for disaster recovery.",
  },
  {
    icon: Activity,
    title: "Live Resource Monitoring",
    desc: "Real-time CPU, memory, and container health telemetry powered by cAdvisor, Prometheus, and Grafana.",
  },
];

const STEPS = [
  {
    num: "01",
    title: "Select Your Lab",
    desc: "Sign in to your LabBox student dashboard and choose Python 3.12, C++, or MySQL 8.",
  },
  {
    num: "02",
    title: "Launch Your Environment",
    desc: "LabBox provisions a resource-capped container, attaches your persistent volume, and configures Traefik routing.",
  },
  {
    num: "03",
    title: "Start Coding",
    desc: "Open your unique session URL and build, compile, query, and execute inside browser-based VS Code.",
  },
];

const TECH_STACK = [
  { name: "Microsoft Azure", role: "Ubuntu 24.04 VM & Blob Storage" },
  { name: "Docker Engine", role: "Isolated Container Runtime" },
  { name: "React & Vite", role: "Responsive SaaS Portal" },
  { name: "Python & Flask", role: "REST API & Docker SDK Control Plane" },
  { name: "PostgreSQL 16", role: "Application & Audit Database" },
  { name: "Prometheus & Grafana", role: "Live Container Telemetry" },
];

export default function LandingPage() {
  const { isAuthenticated, user } = useAuth();
  const [navOpen, setNavOpen] = useState(false);

  const dashboardPath = user?.role === "instructor" ? "/instructor" : "/student";

  return (
    <div className="bg-white min-vh-100 d-flex flex-column">
      {/* Navbar */}
      <header
        className="bg-white border-bottom sticky-top"
        style={{ borderColor: "#E5EAF1" }}
      >
        <div className="container py-3 d-flex align-items-center justify-content-between">
          <Link to="/" className="text-decoration-none">
            <BrandLogo />
          </Link>

          <nav className="d-none d-lg-flex align-items-center gap-4">
            <a href="#home" className="text-decoration-none fw-medium text-secondary">
              Home
            </a>
            <a href="#features" className="text-decoration-none fw-medium text-secondary">
              Features
            </a>
            <a
              href="#how-it-works"
              className="text-decoration-none fw-medium text-secondary"
            >
              How It Works
            </a>
            <a href="#about" className="text-decoration-none fw-medium text-secondary">
              About
            </a>
          </nav>

          <div className="d-none d-lg-flex align-items-center gap-2">
            {isAuthenticated ? (
              <Link to={dashboardPath} className="btn btn-lb-primary btn-sm px-3">
                Go to Dashboard
              </Link>
            ) : (
              <>
                <Link to="/login" className="btn btn-lb-outline btn-sm px-3">
                  Login
                </Link>
                <Link
                  to="/login?mode=register"
                  className="btn btn-lb-primary btn-sm px-3"
                >
                  Get Started
                </Link>
              </>
            )}
          </div>

          <button
            type="button"
            className="btn btn-sm btn-lb-outline d-lg-none"
            aria-label="Toggle menu"
            onClick={() => setNavOpen(!navOpen)}
          >
            {navOpen ? <X size={18} /> : <Menu size={18} />}
          </button>
        </div>

        {navOpen && (
          <div className="container pb-3 d-lg-none border-top pt-3">
            <div className="d-flex flex-column gap-2">
              <a
                href="#home"
                className="text-decoration-none text-secondary py-1"
                onClick={() => setNavOpen(false)}
              >
                Home
              </a>
              <a
                href="#features"
                className="text-decoration-none text-secondary py-1"
                onClick={() => setNavOpen(false)}
              >
                Features
              </a>
              <a
                href="#how-it-works"
                className="text-decoration-none text-secondary py-1"
                onClick={() => setNavOpen(false)}
              >
                How It Works
              </a>
              <a
                href="#about"
                className="text-decoration-none text-secondary py-1"
                onClick={() => setNavOpen(false)}
              >
                About
              </a>
              <div className="d-flex gap-2 pt-2">
                <Link to="/login" className="btn btn-lb-outline btn-sm flex-fill">
                  Login
                </Link>
                <Link
                  to="/login?mode=register"
                  className="btn btn-lb-primary btn-sm flex-fill"
                >
                  Get Started
                </Link>
              </div>
            </div>
          </div>
        )}
      </header>

      {/* Hero Section */}
      <section id="home" className="lb-hero-bg py-5">
        <div className="container py-lg-4">
          <div className="row align-items-center g-5">
            <div className="col-lg-6">
              <div
                className="d-inline-flex align-items-center gap-2 px-3 py-1 rounded-pill mb-3"
                style={{
                  backgroundColor: "#EEF4FF",
                  color: "#246BFD",
                  fontSize: "0.82rem",
                  fontWeight: 600,
                }}
              >
                <Layers size={14} />
                Virtual Lab Platform
              </div>

              <h1
                className="display-5 fw-bold mb-3"
                style={{ color: "#172B4D", letterSpacing: "-0.025em", lineHeight: 1.15 }}
              >
                Your Programming Lab. Anywhere. Anytime.
              </h1>

              <p
                className="lead mb-4"
                style={{ color: "#64748B", fontSize: "1.08rem", lineHeight: 1.65 }}
              >
                Access ready-to-use programming environments directly from your browser.
                No installations. No complicated configurations. Just code.
              </p>

              <div className="d-flex flex-wrap gap-3">
                <Link
                  to={isAuthenticated ? dashboardPath : "/login?mode=register"}
                  className="btn btn-lb-primary d-inline-flex align-items-center gap-2 px-4 py-2"
                >
                  <span>Get Started</span>
                  <ArrowRight size={17} />
                </Link>
                <a
                  href="#features"
                  className="btn btn-lb-outline d-inline-flex align-items-center gap-2 px-4 py-2"
                >
                  <span>Explore Features</span>
                </a>
              </div>
            </div>

            <div className="col-lg-6">
              {/* Product Illustration: Laptop with code editor & cloud container visual */}
              <div className="lb-card p-3 p-md-4" style={{ backgroundColor: "#FFFFFF" }}>
                <div className="d-flex align-items-center justify-content-between mb-3">
                  <div className="d-flex align-items-center gap-2">
                    <span
                      className="rounded-circle d-inline-block"
                      style={{ width: 10, height: 10, backgroundColor: "#DC5555" }}
                    />
                    <span
                      className="rounded-circle d-inline-block"
                      style={{ width: 10, height: 10, backgroundColor: "#E5A23A" }}
                    />
                    <span
                      className="rounded-circle d-inline-block"
                      style={{ width: 10, height: 10, backgroundColor: "#16A36A" }}
                    />
                    <span className="ms-2 small font-mono text-secondary">
                      python-u1.labs.localhost — code-server
                    </span>
                  </div>
                  <span className="lb-badge lb-badge-success">
                    <span className="lb-dot" />
                    Container Running
                  </span>
                </div>

                <div
                  className="rounded-3 p-3 font-mono"
                  style={{
                    backgroundColor: "#0F172A",
                    color: "#E2E8F0",
                    fontSize: "0.84rem",
                    lineHeight: 1.6,
                  }}
                >
                  <div className="text-info mb-1"># /home/coder/workspace/main.py</div>
                  <div>
                    <span style={{ color: "#93C5FD" }}>def</span>{" "}
                    <span style={{ color: "#FDE68A" }}>greet</span>(name):
                  </div>
                  <div className="ps-3">
                    <span style={{ color: "#93C5FD" }}>return</span>{" "}
                    <span style={{ color: "#86EFAC" }}>f&quot;Hello, &#123;name&#125;!&quot;</span>
                  </div>
                  <div className="mt-2">
                    <span style={{ color: "#93C5FD" }}>if</span> __name__ =={" "}
                    <span style={{ color: "#86EFAC" }}>&quot;__main__&quot;</span>:
                  </div>
                  <div className="ps-3">
                    print(greet(<span style={{ color: "#86EFAC" }}>&quot;LabBox&quot;</span>))
                  </div>
                  <div
                    className="mt-3 pt-2 border-top d-flex align-items-center justify-content-between"
                    style={{ borderColor: "#334155" }}
                  >
                    <span>
                      <span className="text-success">$</span> python3 main.py → Hello, LabBox!
                    </span>
                    <span className="badge bg-primary bg-opacity-25 text-info">
                      1.0 vCPU · 1 GB RAM
                    </span>
                  </div>
                </div>

                <div className="row g-2 mt-3">
                  <div className="col-4">
                    <div
                      className="p-2 rounded-3 text-center border"
                      style={{ backgroundColor: "#F7F9FC", borderColor: "#E5EAF1" }}
                    >
                      <Terminal size={16} className="text-primary mb-1" />
                      <div className="small fw-semibold">Python 3.12</div>
                    </div>
                  </div>
                  <div className="col-4">
                    <div
                      className="p-2 rounded-3 text-center border"
                      style={{ backgroundColor: "#F7F9FC", borderColor: "#E5EAF1" }}
                    >
                      <Code2 size={16} className="text-primary mb-1" />
                      <div className="small fw-semibold">GCC / C++</div>
                    </div>
                  </div>
                  <div className="col-4">
                    <div
                      className="p-2 rounded-3 text-center border"
                      style={{ backgroundColor: "#F7F9FC", borderColor: "#E5EAF1" }}
                    >
                      <Cpu size={16} className="text-success mb-1" />
                      <div className="small fw-semibold">MySQL 8</div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Trust bar */}
          <div className="row g-3 mt-5 pt-4 border-top" style={{ borderColor: "#E5EAF1" }}>
            {[
              { icon: CloudUpload, text: "Powered by Microsoft Azure" },
              { icon: Layers, text: "Isolated Docker Containers" },
              { icon: Zap, text: "Instant Browser Setup" },
              { icon: ShieldCheck, text: "Secure & Role-Verified" },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <div className="col-6 col-md-3" key={item.text}>
                  <div className="d-flex align-items-center gap-2 text-secondary small fw-medium">
                    <Icon size={17} style={{ color: "#246BFD" }} />
                    <span>{item.text}</span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="py-5 bg-white">
        <div className="container py-3">
          <div className="text-center mb-5">
            <span className="lb-badge lb-badge-blue mb-2">Platform Capabilities</span>
            <h2 className="h2 fw-bold" style={{ color: "#172B4D" }}>
              Everything a University Programming Lab Needs
            </h2>
            <p className="text-secondary mx-auto" style={{ maxWidth: 620 }}>
              Built for computer science courses, workshops, and exams with strict container
              isolation and automated instructor oversight.
            </p>
          </div>

          <div className="row g-4">
            {FEATURES.map((feat) => {
              const Icon = feat.icon;
              return (
                <div className="col-md-6 col-lg-4" key={feat.title}>
                  <div className="lb-card lb-card-hover p-4 h-100">
                    <div
                      className="d-inline-flex align-items-center justify-content-center rounded-3 mb-3"
                      style={{
                        width: 44,
                        height: 44,
                        backgroundColor: "#EEF4FF",
                        color: "#246BFD",
                      }}
                    >
                      <Icon size={21} />
                    </div>
                    <h3 className="h5 fw-bold mb-2" style={{ color: "#172B4D" }}>
                      {feat.title}
                    </h3>
                    <p className="text-secondary mb-0" style={{ fontSize: "0.93rem" }}>
                      {feat.desc}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section
        id="how-it-works"
        className="py-5"
        style={{ backgroundColor: "#F7F9FC", borderTop: "1px solid #E5EAF1", borderBottom: "1px solid #E5EAF1" }}
      >
        <div className="container py-3">
          <div className="text-center mb-5">
            <span className="lb-badge lb-badge-blue mb-2">Workflow</span>
            <h2 className="h2 fw-bold" style={{ color: "#172B4D" }}>
              How It Works
            </h2>
            <p className="text-secondary">From login to a full browser IDE in three steps.</p>
          </div>

          <div className="row g-4">
            {STEPS.map((step) => (
              <div className="col-md-4" key={step.num}>
                <div className="lb-card p-4 h-100">
                  <div
                    className="font-mono fw-bold mb-2"
                    style={{ color: "#246BFD", fontSize: "0.9rem" }}
                  >
                    STEP {step.num}
                  </div>
                  <h3 className="h5 fw-bold mb-2">{step.title}</h3>
                  <p className="text-secondary mb-0" style={{ fontSize: "0.92rem" }}>
                    {step.desc}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* About / Technology Stack */}
      <section id="about" className="py-5 bg-white">
        <div className="container py-3">
          <div className="row align-items-center g-4 mb-4">
            <div className="col-lg-6">
              <span className="lb-badge lb-badge-blue mb-2">Architecture</span>
              <h2 className="h2 fw-bold mb-3">
                Engineered with Modern Cloud & Container Standards
              </h2>
              <p className="text-secondary mb-0">
                LabBox combines a Flask REST control plane, Docker SDK orchestration,
                Traefik v3 reverse proxying, PostgreSQL 16 state management, Prometheus &
                Grafana observability, and Azure Blob Storage backups.
              </p>
            </div>
            <div className="col-lg-6">
              <div className="row g-3">
                {TECH_STACK.map((tech) => (
                  <div className="col-6" key={tech.name}>
                    <div
                      className="p-3 rounded-3 border h-100"
                      style={{ backgroundColor: "#F7F9FC", borderColor: "#E5EAF1" }}
                    >
                      <div className="fw-bold small" style={{ color: "#172B4D" }}>
                        {tech.name}
                      </div>
                      <div className="text-secondary" style={{ fontSize: "0.8rem" }}>
                        {tech.role}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer
        className="mt-auto py-4 bg-white border-top"
        style={{ borderColor: "#E5EAF1" }}
      >
        <div className="container d-flex flex-column flex-md-row align-items-center justify-content-between gap-3">
          <BrandLogo size={24} />
          <div className="text-secondary small">
            LabBox — On-Demand Containerized Programming Lab Environments · Virtual Systems & Services
          </div>
          <div className="d-flex gap-3 small">
            <a href="#features" className="text-decoration-none text-secondary">
              Features
            </a>
            <a href="#how-it-works" className="text-decoration-none text-secondary">
              How It Works
            </a>
            <Link to="/login" className="text-decoration-none text-primary fw-medium">
              Sign In
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}

