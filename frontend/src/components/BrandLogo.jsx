import React from "react";

export default function BrandLogo({ size = 30, compact = false }) {
  return (
    <span className="d-inline-flex align-items-center gap-2 text-decoration-none">
      <svg
        width={size}
        height={size}
        viewBox="0 0 36 36"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
      >
        <path
          d="M18 3L31 10.5V25.5L18 33L5 25.5V10.5L18 3Z"
          fill="#246BFD"
          fillOpacity="0.12"
          stroke="#246BFD"
          strokeWidth="2.4"
          strokeLinejoin="round"
        />
        <path
          d="M18 3V18M18 18L31 10.5M18 18L5 10.5M18 18V33"
          stroke="#246BFD"
          strokeWidth="2.2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      {!compact && (
        <span
          style={{
            fontWeight: 700,
            fontSize: "1.22rem",
            letterSpacing: "-0.02em",
            color: "#172B4D",
          }}
        >
          Lab<span style={{ color: "#246BFD" }}>Box</span>
        </span>
      )}
    </span>
  );
}

