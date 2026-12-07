import React, { useEffect, useState } from "react";
import { getUsers, updateUserRole } from "../api/client";

export default function UserManagementView() {
  const [users, setUsers] = useState([]);

  const loadUsers = async () => {
    const list = await getUsers();
    setUsers(list);
  };

  useEffect(() => {
    loadUsers();
  }, []);

  const toggleRole = async (user) => {
    const nextRole = user.role === "admin" ? "user" : "admin";
    await updateUserRole(user.id, nextRole, user.is_active);
    await loadUsers();
  };

  const toggleActive = async (user) => {
    await updateUserRole(user.id, user.role, !user.is_active);
    await loadUsers();
  };

  return (
    <div>
      <div className="page-header">
        <h2>User & Role Access Control</h2>
      </div>

      <div className="card">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Username</th>
              <th>Email</th>
              <th>Role</th>
              <th>Status</th>
              <th>Joined</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id}>
                <td>#{u.id}</td>
                <td style={{ fontWeight: 700 }}>{u.username}</td>
                <td>{u.email}</td>
                <td>
                  <span className={`pill ${u.role === "admin" ? "pill-Mushbooh" : "pill-Halal"}`}>
                    {u.role.toUpperCase()}
                  </span>
                </td>
                <td>{u.is_active ? "Active" : "Suspended"}</td>
                <td>{new Date(u.created_at).toLocaleDateString()}</td>
                <td style={{ display: "flex", gap: 8 }}>
                  <button className="btn-outline" onClick={() => toggleRole(u)}>
                    Switch to {u.role === "admin" ? "User" : "Admin"}
                  </button>
                  <button className="btn-outline" onClick={() => toggleActive(u)}>
                    {u.is_active ? "Suspend" : "Activate"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
