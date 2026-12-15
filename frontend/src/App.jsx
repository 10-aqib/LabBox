import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import ProtectedRoute from "./components/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import AuthPage from "./pages/AuthPage";
import InstructorDashboard from "./pages/InstructorDashboard";
import LabWorkspacePage from "./pages/LabWorkspacePage";
import LandingPage from "./pages/LandingPage";
import StudentDashboard from "./pages/StudentDashboard";

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<AuthPage />} />
      <Route
        path="/student"
        element={
          <ProtectedRoute allowedRoles={["student", "instructor"]}>
            <StudentDashboard />
          </ProtectedRoute>
        }
      />
      <Route
        path="/labs/:sessionId"
        element={
          <ProtectedRoute allowedRoles={["student", "instructor"]}>
            <LabWorkspacePage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/instructor"
        element={
          <ProtectedRoute allowedRoles={["instructor"]}>
            <InstructorDashboard />
          </ProtectedRoute>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}

