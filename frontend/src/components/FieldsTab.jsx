import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";

const TYPES = ["string", "number", "date", "boolean"];

export default function FieldsTab({ space, onSaved }) {
  const [fields, setFields] = useState(space.fields);
  const [instructions, setInstructions] = useState(space.instructions || "");
  const [prompt, setPrompt] = useState("");
  const [pubName, setPubName] = useState(space.name);
  const [pubDesc, setPubDesc] = useState("");
  const [busy, setBusy] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const edit = (index, patch) => {
    setFields(fields.map((f, i) => (i === index ? { ...f, ...patch } : f)));
    setDirty(true);
  };

  async function run(task, done) {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await task();
      setMessage(done);
    } catch (e) {
      setError(e.message);
    }
    setBusy(false);
  }

  const generate = () =>
    run(async () => {
      const result = await api.generateFields(prompt);
      setFields(result.fields);
      setInstructions(result.instructions);
      setDirty(true);
    }, "Fields generated. Review them, then save.");

  const save = () =>
    run(async () => {
      await api.updateSpace(space.id, { fields, instructions });
      setDirty(false);
      onSaved();
    }, "Saved.");

  const publish = () =>
    run(() => api.publish({ space_id: space.id, name: pubName, description: pubDesc }), "Published to the marketplace.");

  return (
    <div className="stack">
      <section>
        <h2>Describe what you need</h2>
        <p className="muted">Write it in plain words. The model turns it into fields and an extraction brief that you can edit.</p>
        <textarea
          rows={3}
          placeholder="Get the invoice number, issue date, supplier name and the total amount payable"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
        />
        <div className="row">
          <button disabled={busy || !prompt.trim()} onClick={generate}>Generate fields</button>
          <span className="muted small">
            or <Link to="/marketplace">use a template from the marketplace</Link>
          </span>
        </div>
      </section>

      <section>
        <h2>Fields</h2>
        <table className="fields">
          <thead>
            <tr><th>Name</th><th>Type</th><th>What to look for</th><th>Required</th><th></th></tr>
          </thead>
          <tbody>
            {fields.map((f, i) => (
              <tr key={i}>
                <td><input value={f.name} onChange={(e) => edit(i, { name: e.target.value })} /></td>
                <td>
                  <select value={f.type} onChange={(e) => edit(i, { type: e.target.value })}>
                    {TYPES.map((t) => <option key={t}>{t}</option>)}
                  </select>
                </td>
                <td><input value={f.description} onChange={(e) => edit(i, { description: e.target.value })} /></td>
                <td><input type="checkbox" checked={f.required} onChange={(e) => edit(i, { required: e.target.checked })} /></td>
                <td><button className="link" onClick={() => { setFields(fields.filter((_, j) => j !== i)); setDirty(true); }}>Remove</button></td>
              </tr>
            ))}
          </tbody>
        </table>
        <button className="link" onClick={() => { setFields([...fields, { name: "", type: "string", description: "", required: false }]); setDirty(true); }}>
          Add field
        </button>
      </section>

      <section>
        <h2>Extraction brief</h2>
        <textarea rows={3} value={instructions} onChange={(e) => { setInstructions(e.target.value); setDirty(true); }} placeholder="Optional guidance sent to the model with every document" />
        <div className="row">
          <button className="primary" disabled={busy || !dirty} onClick={save}>Save fields</button>
          {message && <span className="ok small">{message}</span>}
          {error && <span className="error small">{error}</span>}
        </div>
      </section>

      <section>
        <h2>Share to the marketplace</h2>
        <div className="inline-form">
          <input value={pubName} onChange={(e) => setPubName(e.target.value)} placeholder="Template name" />
          <input value={pubDesc} onChange={(e) => setPubDesc(e.target.value)} placeholder="What is it for?" />
          <button disabled={busy || dirty || fields.length === 0} onClick={publish}>Publish</button>
        </div>
        {dirty && <p className="muted small">Save your changes before publishing.</p>}
      </section>
    </div>
  );
}
