import { useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { api, useLoad } from "../api.js";
import FieldsTab from "../components/FieldsTab.jsx";
import { Empty, StatusBadge, pct } from "../components/ui.jsx";

const TABS = { documents: "Documents", fields: "Fields", stats: "Statistics" };
const busy = (docs) => (docs?.some((d) => ["queued", "processing"].includes(d.status)) ? 3000 : 0);

function Documents({ space }) {
  const [docs, reload] = useLoad(() => api.documents(space.id), [space.id], busy);
  const [uploading, setUploading] = useState(false);
  const [over, setOver] = useState(false);
  const [error, setError] = useState("");

  async function send(files) {
    if (!files.length) return;
    setUploading(true);
    setError("");
    try {
      await api.upload(space.id, files);
      await reload();
    } catch (e) {
      setError(e.message);
    }
    setUploading(false);
  }

  if (space.fields.length === 0) {
    return (
      <Empty title="Define fields first">
        Tell the space what to extract in the <Link to={`/spaces/${space.id}?tab=fields`}>Fields tab</Link>, then upload documents here.
      </Empty>
    );
  }

  return (
    <>
      <label
        className={`drop ${over ? "over" : ""}`}
        onDragOver={(e) => { e.preventDefault(); setOver(true); }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => { e.preventDefault(); setOver(false); send([...e.dataTransfer.files]); }}
      >
        <input type="file" multiple hidden onChange={(e) => { const files = [...e.target.files]; e.target.value = ""; send(files); }} />
        {uploading ? "Uploading…" : "Drop files here or click to choose. PDF, Word, PowerPoint, Excel, CSV, HTML, text and images."}
      </label>
      {error && <p className="error">{error}</p>}

      {docs && docs.length > 0 && (
        <>
          <div className="row end"><a href={`/api/spaces/${space.id}/export`}>Download CSV</a></div>
          <table>
            <thead>
              <tr><th>Document</th><th>Status</th><th>Route</th><th className="num">Confidence</th></tr>
            </thead>
            <tbody>
              {docs.map((d) => (
                <tr key={d.id}>
                  <td>
                    <Link to={`/documents/${d.id}`}>{d.filename}</Link>
                    {d.error && <div className="error small">{d.error}</div>}
                  </td>
                  <td><StatusBadge status={d.status} /></td>
                  <td>{d.route === "vision" ? "Vision model" : d.route === "text" ? "Parser + text model" : "–"}</td>
                  <td className="num">{pct(d.avg_confidence)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </>
  );
}

function Stats({ space }) {
  const [stats] = useLoad(() => api.stats(space.id), [space.id]);
  if (!stats) return null;
  const by = stats.by_status;
  return (
    <div className="stack">
      <dl className="facts">
        <div><dt>Documents</dt><dd>{stats.documents}</dd></div>
        <div><dt>Straight-through</dt><dd>{pct(stats.straight_through_rate)}</dd></div>
        <div><dt>Awaiting review</dt><dd>{by.review || 0}</dd></div>
        <div><dt>Failed</dt><dd>{by.failed || 0}</dd></div>
      </dl>
      <section>
        <h2>Field accuracy</h2>
        {stats.fields.length === 0 ? (
          <p className="muted">Statistics appear after the first document is processed.</p>
        ) : (
          <table>
            <thead>
              <tr><th>Field</th><th className="num">Extracted</th><th className="num">Avg confidence</th><th className="num">Reviewed</th><th className="num">Reviewer agreement</th></tr>
            </thead>
            <tbody>
              {stats.fields.map((f) => (
                <tr key={f.field}>
                  <td>{f.field}</td>
                  <td className="num">{f.total}</td>
                  <td className="num">{pct(f.avg_confidence)}</td>
                  <td className="num">{f.reviewed}</td>
                  <td className="num">{pct(f.human_agreement)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
}

export default function Space() {
  const { id } = useParams();
  const [params, setParams] = useSearchParams();
  const tab = params.get("tab") || "documents";
  const [space, reload, error] = useLoad(() => api.space(id), [id]);

  if (error) return <p className="error">{error.message}</p>;
  if (!space) return null;

  return (
    <>
      <header className="page-head">
        <div>
          <h1>{space.name}</h1>
          <p className="muted">{space.description}</p>
        </div>
      </header>
      <div className="tabs">
        {Object.entries(TABS).map(([key, label]) => (
          <button key={key} className={tab === key ? "on" : ""} onClick={() => setParams({ tab: key })}>{label}</button>
        ))}
      </div>
      {tab === "documents" && <Documents space={space} />}
      {tab === "fields" && <FieldsTab space={space} onSaved={reload} />}
      {tab === "stats" && <Stats space={space} />}
    </>
  );
}
