import React, { useEffect, useState } from "react";
import { getAnalytics } from "../api/client";

export default function AnalyticsView() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getAnalytics()
      .then(setData)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p>Loading system analytics...</p>;
  if (!data) return <p>Unable to load analytics metrics.</p>;

  const totalVerdicts =
    (data.verdict_distribution.Halal || 0) +
    (data.verdict_distribution.Mushbooh || 0) +
    (data.verdict_distribution.Haram || 0);

  const pct = (val) => (totalVerdicts > 0 ? Math.round((val / totalVerdicts) * 100) : 0);

  return (
    <div>
      <div className="page-header">
        <h2>System Analytics & Verification Telemetry</h2>
      </div>

      <div className="kpi-grid">
        <div className="card">
          <div className="kpi-label">Total Scans Processed</div>
          <div className="kpi-value">{data.total_scans}</div>
        </div>
        <div className="card">
          <div className="kpi-label">Registered Users</div>
          <div className="kpi-value">{data.total_users}</div>
        </div>
        <div className="card">
          <div className="kpi-label">Dataset Products (BD / Intl)</div>
          <div className="kpi-value">
            {data.dataset_stats.total_products}{" "}
            <span style={{ fontSize: 13, color: "var(--muted)" }}>
              ({data.dataset_stats.bangladeshi_products} / {data.dataset_stats.international_products})
            </span>
          </div>
        </div>
        <div className="card">
          <div className="kpi-label">Knowledge Base Rules</div>
          <div className="kpi-value">{data.dataset_stats.knowledge_base_entries}</div>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>
        <div className="card">
          <h3 style={{ marginBottom: 16 }}>Verification Verdict Distribution</h3>
          {[
            { label: "Halal", count: data.verdict_distribution.Halal || 0, color: "var(--halal)" },
            { label: "Mushbooh", count: data.verdict_distribution.Mushbooh || 0, color: "var(--mushbooh)" },
            { label: "Haram", count: data.verdict_distribution.Haram || 0, color: "var(--haram)" },
          ].map((item) => (
            <div key={item.label} style={{ marginBottom: 14 }}>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13 }}>
                <span>{item.label}</span>
                <span>
                  {item.count} ({pct(item.count)}%)
                </span>
              </div>
              <div className="bar-track">
                <div
                  className="bar-fill"
                  style={{ width: `${pct(item.count)}%`, background: item.color }}
                />
              </div>
            </div>
          ))}
        </div>

        <div className="card">
          <h3 style={{ marginBottom: 16 }}>Top Flagged Critical Ingredients</h3>
          {data.top_flagged_ingredients.length === 0 ? (
            <p style={{ color: "var(--muted)", fontSize: 13 }}>
              No Haram or Mushbooh ingredients flagged in recent scans yet.
            </p>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>Ingredient</th>
                  <th>Detections</th>
                </tr>
              </thead>
              <tbody>
                {data.top_flagged_ingredients.map((row) => (
                  <tr key={row.ingredient}>
                    <td style={{ textTransform: "capitalize", fontWeight: 600 }}>
                      {row.ingredient}
                    </td>
                    <td>{row.count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  );
}
