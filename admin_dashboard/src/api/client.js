import axios from "axios";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api/v1";

const client = axios.create({
  baseURL: API_URL,
  timeout: 20000,
});

client.interceptors.request.use((config) => {
  const token = localStorage.getItem("halal_admin_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export async function adminLogin(email, password) {
  const res = await client.post("/auth/login", { email, password });
  if (res.data.user.role !== "admin") {
    throw new Error("Administrator role required to access this portal.");
  }
  localStorage.setItem("halal_admin_token", res.data.access_token);
  localStorage.setItem("halal_admin_user", JSON.stringify(res.data.user));
  return res.data;
}

export function adminLogout() {
  localStorage.removeItem("halal_admin_token");
  localStorage.removeItem("halal_admin_user");
}

export async function getAnalytics() {
  const res = await client.get("/admin/analytics");
  return res.data;
}

export async function getDatasetProducts(region = "", limit = 50) {
  const res = await client.get(`/admin/dataset?region=${encodeURIComponent(region)}&limit=${limit}`);
  return res.data;
}

export async function getKnowledgeBase(q = "", statusFilter = "") {
  const res = await client.get(
    `/knowledge-base?q=${encodeURIComponent(q)}&status_filter=${encodeURIComponent(statusFilter)}`
  );
  return res.data;
}

export async function upsertKnowledgeBase(entry) {
  const res = await client.post("/knowledge-base", entry);
  return res.data;
}

export async function rebuildKnowledgeBase() {
  const res = await client.post("/admin/dataset/rebuild-kb");
  return res.data;
}

export async function getUsers() {
  const res = await client.get("/admin/users");
  return res.data;
}

export async function updateUserRole(userId, role, is_active) {
  const res = await client.patch(`/admin/users/${userId}`, { role, is_active });
  return res.data;
}

export async function getSystemLogs(limit = 100) {
  const res = await client.get(`/admin/logs?limit=${limit}`);
  return res.data;
}
