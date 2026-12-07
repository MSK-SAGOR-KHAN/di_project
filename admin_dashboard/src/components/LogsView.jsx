import React, { useEffect, useState } from "react";
import { getSystemLogs } from "../api/client";

export default function LogsView() {
  const [logs, setLogs] = useState([]);

  const loadLogs = async () => {
    const rows = await getSystemLogs(120);
    setLogs(rows);
  };

  useEffect(() => {
    loadLogs();
  }, []);

  return (
    <div>
      <div className="page-header">
        <h2>System Audit & AI Inference Logs</h2>
        <button className="btn-outline" onClick={loadLogs}>
          Refresh Logs
        </button>
      </div>

      <div className="card">
        <table>
          <thead>
            <tr>
              <th>Timestamp</th>
              <th>Level</th>
              <th>Module</th>
              <th>User</th>
              <th>Event Message</th>
            </tr>
          </thead>
          <tbody>
            {logs.map((log) => (
              <tr key={log.id}>
                <td style={{ whiteSpace: "nowrap", color: "var(--muted)" }}>
                  {new Date(log.created_at).toLocaleString()}
                </td>
                <td>
                  <span className={`pill pill-${log.level}`}>{log.level}</span>
                </td>
                <td style={{ fontWeight: 600 }}>{log.module}</td>
                <td>{log.user_email || "system"}</td>
                <td>{log.message}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
