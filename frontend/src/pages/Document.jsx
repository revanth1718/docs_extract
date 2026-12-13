import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, useLoad } from "../api.js";
import { StatusBadge, pct } from "../components/ui.jsx";

const isImage = (name) => /\.(png|jpe?g|webp|tiff?|bmp)$/i.test(name);
const isPdf = (name) => /\.pdf$/i.test(name);

function Evidence({ text, value }) {
  if (!text) return null;
  const at = value ? text.toLowerCase().indexOf(value.toLowerCase()) : -1;
  if (at < 0) return <p className="evidence">{text}</p>;
  return (
    <p className="evidence">
      {text.slice(0, at)}
      <mark>{text.slice(at, at + value.length)}</mark>
      {text.slice(at + value.length)}
    </p>
  );
}

export default function Document() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [doc, reload, error] = useLoad(() => api.doc(id), [id], (d) => (["queued", "processing"].includes(d?.status) ? 2500 : 0));
  const [values, setValues] = useState({});
  const [view, setView] = useState("original");
  const [saving, setSaving] = useState(false);
  const [failure, setFailure] = useState("");

  useEffect(() => {
    if (doc) setValues(Object.fromEntries(doc.extractions.map((e) => [e.name, e.value ?? ""])));
  }, [doc?.id, doc?.status]);

  if (error) return <p className="error">{error.message}</p>;
  if (!doc) return null;

  const original = isImage(doc.filename) || isPdf(doc.filename);
  const mode = original ? view : "parsed";
  const pending = doc.status === "review";

  async function approve() {
    setSaving(true);
    setFailure("");
    try {
      await api.review(id, values);
      const queue = await api.queue();
      const next = queue.find((d) => d.id !== doc.id);
      navigate(next ? `/documents/${next.id}` : "/review");
    } catch (e) {
      setFailure(e.message);
      setSaving(false);
    }
  }

  async function reprocess() {
    await api.reprocess(id);
    reload();
  }

  return (
    <>
      <header className="page-head">
        <div>
          <h1>{doc.filename}</h1>
          <p className="muted">
            <Link to={`/spaces/${doc.space_id}`}>{doc.space_name}</Link>
            {doc.route && ` – read by the ${doc.route === "vision" ? "vision model" : "parser and text model"}`}
            {doc.attempts > 1 && `, ${doc.attempts - 1} validation ${doc.attempts === 2 ? "retry" : "retries"}`}
          </p>
        </div>
        <StatusBadge status={doc.status} />
      </header>

      {doc.status === "failed" && (
        <p className="error">{doc.error} <button className="link" onClick={reprocess}>Try again</button></p>
      )}
      {["queued", "processing"].includes(doc.status) && <p className="muted">Extraction is running. This page updates on its own.</p>}

      {doc.extractions.length > 0 && (
        <div className="split">
          <section className="preview">
            {original && (
              <div className="tabs small-tabs">
                <button className={mode === "original" ? "on" : ""} onClick={() => setView("original")}>Original</button>
                <button className={mode === "parsed" ? "on" : ""} onClick={() => setView("parsed")}>Parsed text</button>
              </div>
            )}
            {mode === "original" && isImage(doc.filename) && <img src={`/api/documents/${doc.id}/file`} alt={doc.filename} />}
            {mode === "original" && isPdf(doc.filename) && <iframe title={doc.filename} src={`/api/documents/${doc.id}/file`} />}
            {mode === "parsed" && <pre>{doc.parsed_text || "No text was read from this file. The vision model read the image directly."}</pre>}
          </section>

          <section className="results">
            {doc.extractions.map((e) => (
              <div key={e.id} className={`field ${e.status}`}>
                <div className="field-head">
                  <label htmlFor={`f-${e.id}`}>{e.name}</label>
                  <span className="muted small">{e.type} · {pct(e.confidence)}</span>
                </div>
                <input id={`f-${e.id}`} value={values[e.name] ?? ""} onChange={(ev) => setValues({ ...values, [e.name]: ev.target.value })} />
                {e.error && <p className="error small">{e.error}</p>}
                <Evidence text={e.evidence} value={e.value} />
                {!e.evidence && e.value && !e.error && <p className="muted small">Not found verbatim in the document text. Check it against the original.</p>}
              </div>
            ))}
            <div className="actions">
              {failure && <span className="error small">{failure}</span>}
              <button onClick={reprocess}>Reprocess</button>
              <button className="primary" disabled={saving} onClick={approve}>
                {pending ? "Approve and next" : "Save changes"}
              </button>
            </div>
          </section>
        </div>
      )}
    </>
  );
}
