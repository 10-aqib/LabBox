import React, { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Cloud, Code2, Database, Eye, EyeOff, Lock, Mail, Terminal, User } from "lucide-react";
import { extractApiError } from "../api/client";
import BrandLogo from "../components/BrandLogo";
import { useAuth } from "../context/AuthContext";

export default function AuthPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { login, register, isAuthenticated, user } = useAuth();

  const [mode, setMode] = useState(
    searchParams.get("mode") === "register" ? "register" : "login"
  );
  const [portal, setPortal] = useState("student");
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (isAuthenticated && user) {
      navigate(user.role === "instructor" ? "/instructor" : "/student", {
        replace: true,
      });
    }
  }, [isAuthenticated, user, navigate]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    if (!email.trim() || !password) {
      setError("Please enter your email address and password.");
      return;
    }

    if (mode === "register") {
      if (fullName.trim().length < 2) {
        setError("Please enter your full name (at least 2 characters).");
        return;
      }
      if (password.length < 8) {
        setError("Password must be at least 8 characters and include upper, lower, and a number.");
        return;
      }
    }

    setSubmitting(true);
    try {
      if (mode === "register") {
        const created = await register({
          email: email.trim(),
          full_name: fullName.trim(),
          password,
        });
        navigate(created.role === "instructor" ? "/instructor" : "/student", {
          replace: true,
        });
      } else {
        const loggedIn = await login({
          email: email.trim(),
          password,
          portal,
        });
        navigate(loggedIn.role === "instructor" ? "/instructor" : "/student", {
          replace: true,
        });
      }
    } catch (err) {
      setError(extractApiError(err, "Authentication failed."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-vh-100 bg-white d-flex flex-column">
      <div className="container-fluid flex-grow-1 d-flex p-0">
        <div className="row g-0 flex-grow-1 w-100">
          {/* Left Visual Panel matching reference design */}
          <div className="col-lg-6 d-none d-lg-flex flex-column justify-content-between lb-auth-left p-5">
            <div>
              <Link to="/" className="text-decoration-none">
                <BrandLogo />
              </Link>
            </div>

            <div className="text-center my-auto px-4">
              <div
                className="d-inline-flex align-items-center justify-content-center rounded-circle mb-4"
                style={{
                  width: 112,
                  height: 112,
                  backgroundColor: "#FFFFFF",
                  border: "1px solid #D7E5FF",
                  boxShadow: "0 10px 28px rgba(36, 107, 253, 0.12)",
                  color: "#246BFD",
                }}
              >
                <Cloud size={52} />
              </div>

              <div className="d-flex justify-content-center gap-3 mb-4">
                {[
                  { icon: Terminal, label: "Python 3.12" },
                  { icon: Code2, label: "C++" },
                  { icon: Database, label: "MySQL 8" },
                ].map((env) => {
                  const Icon = env.icon;
                  return (
                    <div
                      key={env.label}
                      className="lb-card px-3 py-2 d-flex align-items-center gap-2"
                    >
                      <Icon size={17} style={{ color: "#246BFD" }} />
                      <span className="small fw-semibold">{env.label}</span>
                    </div>
                  );
                })}
              </div>

              <h2 className="h4 fw-bold mb-2" style={{ color: "#172B4D" }}>
                Learn · Code · Build
              </h2>
              <p className="text-secondary mb-0">
                Your personal containerized programming lab environment, in the cloud.
              </p>
            </div>

            <div className="small text-secondary">
              Secured with JWT authentication, isolated Docker containers, and role-verified access.
            </div>
          </div>

          {/* Right Form Panel */}
          <div className="col-lg-6 d-flex align-items-center justify-content-center p-4 p-md-5 bg-white">
            <div className="w-100" style={{ maxWidth: 420 }}>
              <div className="text-center mb-4">
                <div className="d-inline-block mb-3">
                  <BrandLogo size={34} />
                </div>
                <h1 className="h3 fw-bold mb-1" style={{ color: "#172B4D" }}>
                  {mode === "register" ? "Create Student Account" : "Welcome Back!"}
                </h1>
                <p className="text-secondary small mb-0">
                  {mode === "register"
                    ? "Register to launch Python, C++, and MySQL lab environments"
                    : "Sign in to access your lab environment"}
                </p>
              </div>

              {mode === "login" && (
                <div
                  className="d-flex p-1 rounded-3 mb-4 border"
                  style={{ backgroundColor: "#F7F9FC", borderColor: "#E5EAF1" }}
                  role="tablist"
                  aria-label="Account role portal"
                >
                  {["student", "instructor"].map((roleOpt) => (
                    <button
                      key={roleOpt}
                      type="button"
                      role="tab"
                      aria-selected={portal === roleOpt}
                      onClick={() => {
                        setPortal(roleOpt);
                        setError("");
                      }}
                      className={`btn btn-sm flex-fill fw-semibold text-capitalize border-0 ${
                        portal === roleOpt ? "bg-white shadow-sm text-primary" : "text-secondary"
                      }`}
                      style={{ borderRadius: 7, padding: "0.45rem" }}
                    >
                      {roleOpt}
                    </button>
                  ))}
                </div>
              )}

              {error && (
                <div className="alert alert-danger py-2 px-3 small" role="alert">
                  {error}
                </div>
              )}

              <form onSubmit={handleSubmit} noValidate>
                {mode === "register" && (
                  <div className="mb-3">
                    <label htmlFor="fullName" className="form-label small fw-semibold">
                      Full Name
                    </label>
                    <div className="input-group">
                      <span className="input-group-text bg-white border-end-0 text-secondary">
                        <User size={16} />
                      </span>
                      <input
                        id="fullName"
                        type="text"
                        className="form-control lb-input border-start-0"
                        placeholder="Muhammad Aqib"
                        value={fullName}
                        onChange={(e) => setFullName(e.target.value)}
                        required
                      />
                    </div>
                  </div>
                )}

                <div className="mb-3">
                  <label htmlFor="email" className="form-label small fw-semibold">
                    Email Address
                  </label>
                  <div className="input-group">
                    <span className="input-group-text bg-white border-end-0 text-secondary">
                      <Mail size={16} />
                    </span>
                    <input
                      id="email"
                      type="email"
                      className="form-control lb-input border-start-0"
                      placeholder="name@university.edu"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      required
                    />
                  </div>
                </div>

                <div className="mb-4">
                  <label htmlFor="password" className="form-label small fw-semibold">
                    Password
                  </label>
                  <div className="input-group">
                    <span className="input-group-text bg-white border-end-0 text-secondary">
                      <Lock size={16} />
                    </span>
                    <input
                      id="password"
                      type={showPassword ? "text" : "password"}
                      className="form-control lb-input border-start-0 border-end-0"
                      placeholder="Enter your password"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      required
                    />
                    <button
                      type="button"
                      className="input-group-text bg-white border-start-0 text-secondary"
                      aria-label={showPassword ? "Hide password" : "Show password"}
                      onClick={() => setShowPassword(!showPassword)}
                    >
                      {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                    </button>
                  </div>
                  {mode === "register" && (
                    <div className="form-text small">
                      Minimum 8 characters with uppercase, lowercase, and a number.
                    </div>
                  )}
                </div>

                <button
                  type="submit"
                  className="btn btn-lb-primary w-100 py-2"
                  disabled={submitting}
                >
                  {submitting
                    ? "Please wait..."
                    : mode === "register"
                    ? "Create Student Account"
                    : "Sign In"}
                </button>
              </form>

              <div className="text-center mt-4 small text-secondary">
                {mode === "register" ? (
                  <>
                    Already have an account?{" "}
                    <button
                      type="button"
                      className="btn btn-link p-0 small fw-semibold text-decoration-none"
                      onClick={() => {
                        setMode("login");
                        setError("");
                      }}
                    >
                      Sign In
                    </button>
                  </>
                ) : portal === "instructor" ? (
                  <span>
                    Instructor accounts are provisioned by system administrators.
                  </span>
                ) : (
                  <>
                    Don&apos;t have an account?{" "}
                    <button
                      type="button"
                      className="btn btn-link p-0 small fw-semibold text-decoration-none"
                      onClick={() => {
                        setMode("register");
                        setError("");
                      }}
                    >
                      Register as Student
                    </button>
                  </>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

