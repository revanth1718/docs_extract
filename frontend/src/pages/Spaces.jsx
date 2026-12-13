import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, useLoad } from "../api.js";
import { Empty } from "../components/ui.jsx";

export default function Spaces() {
  const [spaces] = useLoad(() => api.spaces(), []);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();

  async function create(event) {
    event.preventDefault();
    try {
      const space = await api.createSpace({ name, description });
      navigate(`/spaces/${space.id}?tab=fields`);
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <>
      <header className="page-head">
        <div>
          <h1>Spaces</h1>
          <p className="muted">A space holds one kind of document, or one client, with its own fields and results.</p>
        </div>
      </header>

      <form className="inline-form" onSubmit={create}>
        <input required placeholder="Space name, for example Supplier invoices" value={name} onChange={(e) => setName(e.target.value)} />
        <input placeholder="Description (optional)" value={description} onChange={(e) => setDescription(e.target.value)} />
        <button className="primary">Create space</button>
      </form>
      {error && <p className="error">{error}</p>}

      {spaces && spaces.length === 0 && (
        <Empty title="No spaces yet">Create your first space, then define the fields to extract or pick a template from the marketplace.</Empty>
      )}
      {spaces && spaces.length > 0 && (
        <table>
          <thead>
            <tr><th>Space</th><th>Fields</th><th className="num">Documents</th><th className="num">Awaiting review</th></tr>
          </thead>
          <tbody>
            {spaces.map((s) => (
              <tr key={s.id}>
                <td>
                  <Link to={`/spaces/${s.id}`}>{s.name}</Link>
                  <div className="muted small">{s.description}</div>
                </td>
                <td>{s.fields.length}</td>
                <td className="num">{s.document_count}</td>
                <td className="num">{s.review_count}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}
