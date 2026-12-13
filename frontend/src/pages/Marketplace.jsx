import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, useLoad } from "../api.js";
import { Empty } from "../components/ui.jsx";

export default function Marketplace() {
  const [templates] = useLoad(() => api.marketplace(), []);
  const [spaces] = useLoad(() => api.spaces(), []);
  const [target, setTarget] = useState({});
  const [error, setError] = useState("");
  const navigate = useNavigate();

  async function use(template) {
    const spaceId = target[template.id] || spaces?.[0]?.id;
    if (!spaceId) return setError("Create a space first, then apply a template to it.");
    try {
      await api.applyTemplate(spaceId, template.id);
      navigate(`/spaces/${spaceId}?tab=fields`);
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <>
      <header className="page-head">
        <div>
          <h1>Marketplace</h1>
          <p className="muted">Published field sets. Applying one replaces the fields and brief of the space you choose.</p>
        </div>
      </header>
      {error && <p className="error">{error}</p>}
      {templates && templates.length === 0 && <Empty title="No templates yet">Publish a space from its Fields tab to share it here.</Empty>}
      <div className="listing">
        {templates?.map((t) => (
          <article key={t.id}>
            <div>
              <h3>{t.name}</h3>
              <p className="muted">{t.description}</p>
              <p className="small">{t.fields.map((f) => f.name).join(", ")}</p>
              <p className="muted small">Used {t.uses} {t.uses === 1 ? "time" : "times"}</p>
            </div>
            <div className="apply">
              <select aria-label={`Space for ${t.name}`} value={target[t.id] || ""} onChange={(e) => setTarget({ ...target, [t.id]: e.target.value })}>
                {spaces?.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
              </select>
              <button onClick={() => use(t)}>Use template</button>
            </div>
          </article>
        ))}
      </div>
    </>
  );
}
