import React from "react";
import { Code2, Database, Terminal } from "lucide-react";

export default function LabIcon({ slug, size = 40 }) {
  const key = (slug || "").toLowerCase();
  if (key === "python") {
    return (
      <div
        className="d-inline-flex align-items-center justify-content-center rounded-3 flex-shrink-0"
        style={{
          width: size,
          height: size,
          backgroundColor: "#EEF4FF",
          color: "#246BFD",
          border: "1px solid #D7E5FF",
        }}
      >
        <Terminal size={Math.round(size * 0.5)} />
      </div>
    );
  }
  if (key === "cpp") {
    return (
      <div
        className="d-inline-flex align-items-center justify-content-center rounded-3 flex-shrink-0"
        style={{
          width: size,
          height: size,
          backgroundColor: "#EEF4FF",
          color: "#1D4ED8",
          border: "1px solid #D7E5FF",
        }}
      >
        <Code2 size={Math.round(size * 0.5)} />
      </div>
    );
  }
  return (
    <div
      className="d-inline-flex align-items-center justify-content-center rounded-3 flex-shrink-0"
      style={{
        width: size,
        height: size,
        backgroundColor: "#ECFDF5",
        color: "#16A36A",
        border: "1px solid #C6F6D5",
      }}
    >
      <Database size={Math.round(size * 0.5)} />
    </div>
  );
}

