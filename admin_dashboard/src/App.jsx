import React, { useState } from "react";
import {
  Activity,
  Database,
  FileText,
  LogOut,
  ShieldCheck,
  Users,
} from "lucide-react";
import { adminLogin, adminLogout } from "./api/client";
import AnalyticsView from "./components/AnalyticsView";
import DatasetManagerView from "./components/DatasetManagerView";
import UserManagementView from "./components/UserManagementView";
import LogsView from "./components/LogsView";

export default function App() {
  const [user, setUser] = useState(() => {
    const saved = localStorage.getItem("halal_admin_user");
    return saved ? JSON.parse(saved) : null;
  });
  const [email, setEmail] = useState("admin@halalverify.com");
  const [password, setPassword] = useState("Admin@1234");
  const [error, setError] = useState("");
  const [activePage, setActivePage] = useState("analytics");

  const handleLogin = async (e) => {
    e.preventDefault();
    setError("");
    try {
      const data = await adminLogin(email, password);
      setUser(data.user);
    } catch (err) {
      setError(err?.response?.data?.detail || err.message || "Login failed");
    }
  };

  const handleLogout = () => {
    adminLogout();
    setUser(null);
  };

  if (!user) {
    return (
      <div className="login-shell">
        <form className="login-card" onSubmit={handleLogin}>
          <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 16 }}>
            <ShieldCheck size={30} color="var(--primary)" />
            <h2>HalalVerify Admin</h2>
          </div>
          <p style={{ color: "var(--muted)", fontSize: 13, marginBottom: 20 }}>
            Sign in with administrator credentials to manage datasets, knowledge base rules, and users.
          </p>
          {error && (
            <p style={{ color: "var(--haram)", fontSize: 13, marginBottom: 12 }}>{error}</p>
          )}
          <div style={{ marginBottom: 14 }}>
            <input
              className="input"
              type="email"
              placeholder="Admin Email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>
          <div style={{ marginBottom: 18 }}>
            <input
              className="input"
              type="password"
              placeholder="Password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </div>
          <button type="submit" className="btn" style={{ width: "100%", justifyContent: "center" }}>
            Sign In to Control Center
          </button>
        </form>
      </div>
    );
  }

  return (
    <div className="app-layout">
      <aside className="sidebar">
        <div>
          <div className="brand-box">
            <ShieldCheck size={26} />
            <span>HalalVerify AI</span>
          </div>

          <button
            className={`nav-btn ${activePage === "analytics" ? "active" : ""}`}
            onClick={() => setActivePage("analytics")}
          >
            <Activity size={18} /> Analytics
          </button>
          <button
            className={`nav-btn ${activePage === "dataset" ? "active" : ""}`}
            onClick={() => setActivePage("dataset")}
          >
            <Database size={18} /> Dataset Manager
          </button>
          <button
            className={`nav-btn ${activePage === "users" ? "active" : ""}`}
            onClick={() => setActivePage("users")}
          >
            <Users size={18} /> User Management
          </button>
          <button
            className={`nav-btn ${activePage === "logs" ? "active" : ""}`}
            onClick={() => setActivePage("logs")}
          >
            <FileText size={18} /> System Logs
          </button>
        </div>

        <div>
          <div style={{ fontSize: 12, color: "var(--muted)", marginBottom: 10, paddingLeft: 8 }}>
            Logged in as <strong>{user.username}</strong>
          </div>
          <button className="nav-btn" onClick={handleLogout}>
            <LogOut size={18} /> Sign Out
          </button>
        </div>
      </aside>

      <main className="main-area">
        {activePage === "analytics" && <AnalyticsView />}
        {activePage === "dataset" && <DatasetManagerView />}
        {activePage === "users" && <UserManagementView />}
        {activePage === "logs" && <LogsView />}
      </main>
    </div>
  );
}
