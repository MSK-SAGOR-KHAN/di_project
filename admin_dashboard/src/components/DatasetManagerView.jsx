import React, { useEffect, useState } from "react";
import {
  getDatasetProducts,
  getKnowledgeBase,
  rebuildKnowledgeBase,
  upsertKnowledgeBase,
} from "../api/client";

export default function DatasetManagerView() {
  const [region, setRegion] = useState("");
  const [products, setProducts] = useState([]);
  const [totalProducts, setTotalProducts] = useState(0);

  const [kbQuery, setKbQuery] = useState("");
  const [kbItems, setKbItems] = useState([]);

  const [newIng, setNewIng] = useState({
    ingredient: "",
    status: "Mushbooh",
    evidence: "",
    reference: "",
    source: "JAKIM / IFANCA",
    confidence: 0.95,
  });

  const loadAll = async () => {
    const [prodRes, kbRes] = await Promise.all([
      getDatasetProducts(region, 30),
      getKnowledgeBase(kbQuery),
    ]);
    setProducts(prodRes.items || []);
    setTotalProducts(prodRes.total || 0);
    setKbItems(kbRes.items || []);
  };

  useEffect(() => {
    loadAll();
  }, [region, kbQuery]);

  const handleSaveKb = async (e) => {
    e.preventDefault();
    if (!newIng.ingredient || !newIng.evidence) return;
    await upsertKnowledgeBase({
      ...newIng,
      confidence: parseFloat(newIng.confidence),
    });
    setNewIng({
      ingredient: "",
      status: "Mushbooh",
      evidence: "",
      reference: "",
      source: "JAKIM / IFANCA",
      confidence: 0.95,
    });
    await loadAll();
  };

  const handleRebuild = async () => {
    await rebuildKnowledgeBase();
    await loadAll();
  };

  return (
    <div>
      <div className="page-header">
        <h2>Dataset & Halal Knowledge Base Manager</h2>
        <button className="btn-outline" onClick={handleRebuild}>
          Reset Default Knowledge Base
        </button>
      </div>

      <div className="card">
        <h3 style={{ marginBottom: 12 }}>Add or Update Halal Jurisprudence Rule</h3>
        <form
          onSubmit={handleSaveKb}
          style={{ display: "grid", gridTemplateColumns: "1fr 140px 2fr 1.5fr 1fr auto", gap: 10 }}
        >
          <input
            className="input"
            placeholder="Ingredient (e.g., e471)"
            value={newIng.ingredient}
            onChange={(e) => setNewIng({ ...newIng, ingredient: e.target.value })}
            required
          />
          <select
            className="select"
            value={newIng.status}
            onChange={(e) => setNewIng({ ...newIng, status: e.target.value })}
          >
            <option value="Halal">Halal</option>
            <option value="Mushbooh">Mushbooh</option>
            <option value="Haram">Haram</option>
          </select>
          <input
            className="input"
            placeholder="Scholarly Evidence"
            value={newIng.evidence}
            onChange={(e) => setNewIng({ ...newIng, evidence: e.target.value })}
            required
          />
          <input
            className="input"
            placeholder="Reference (e.g., JAKIM MS 1500)"
            value={newIng.reference}
            onChange={(e) => setNewIng({ ...newIng, reference: e.target.value })}
            required
          />
          <input
            className="input"
            placeholder="Source Body"
            value={newIng.source}
            onChange={(e) => setNewIng({ ...newIng, source: e.target.value })}
            required
          />
          <button type="submit" className="btn">
            Save Rule
          </button>
        </form>
      </div>

      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 12 }}>
          <h3>Verified Ingredient Knowledge Base ({kbItems.length})</h3>
          <input
            className="input"
            style={{ maxWidth: 260 }}
            placeholder="Search ingredient or evidence..."
            value={kbQuery}
            onChange={(e) => setKbQuery(e.target.value)}
          />
        </div>
        <div style={{ maxHeight: 320, overflowY: "auto" }}>
          <table>
            <thead>
              <tr>
                <th>Ingredient</th>
                <th>Status</th>
                <th>Evidence</th>
                <th>Reference</th>
                <th>Source</th>
                <th>Conf</th>
              </tr>
            </thead>
            <tbody>
              {kbItems.map((item) => (
                <tr key={item.ingredient}>
                  <td style={{ fontWeight: 700 }}>{item.ingredient}</td>
                  <td>
                    <span className={`pill pill-${item.status}`}>{item.status}</span>
                  </td>
                  <td>{item.evidence}</td>
                  <td>{item.reference}</td>
                  <td>{item.source}</td>
                  <td>{item.confidence}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 12 }}>
          <h3>Collected Packaged Food Dataset ({totalProducts} products)</h3>
          <select
            className="select"
            style={{ maxWidth: 200 }}
            value={region}
            onChange={(e) => setRegion(e.target.value)}
          >
            <option value="">All Regions</option>
            <option value="Bangladesh">Bangladesh</option>
            <option value="International">International</option>
          </select>
        </div>
        <table>
          <thead>
            <tr>
              <th>Barcode</th>
              <th>Product Name</th>
              <th>Brand</th>
              <th>Region</th>
              <th>Ingredients Preview</th>
            </tr>
          </thead>
          <tbody>
            {products.length === 0 ? (
              <tr>
                <td colSpan={5} style={{ color: "var(--muted)" }}>
                  No products found in products.csv yet. Run data_pipeline/dataset_builder.py to populate.
                </td>
              </tr>
            ) : (
              products.map((p) => (
                <tr key={p.barcode}>
                  <td>{p.barcode}</td>
                  <td style={{ fontWeight: 600 }}>{p.product_name}</td>
                  <td>{p.brand}</td>
                  <td>{p.region_bucket}</td>
                  <td style={{ maxWidth: 340, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                    {p.ingredients}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
