import { useCallback, useEffect, useState } from "react";

async function req(path, options) {
  const res = await fetch(`/api${path}`, options);
  if (!res.ok) {
    let message = res.statusText;
    try {
      const body = await res.json();
      message = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {}
    throw new Error(message);
  }
  return res.json();
}

const send = (method, body) => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const api = {
  spaces: () => req("/spaces"),
  space: (id) => req(`/spaces/${id}`),
  createSpace: (body) => req("/spaces", send("POST", body)),
  updateSpace: (id, body) => req(`/spaces/${id}`, send("PUT", body)),
  generateFields: (description) => req("/fields/generate", send("POST", { description })),
  documents: (id) => req(`/spaces/${id}/documents`),
  upload: (id, files) => {
    const form = new FormData();
    files.forEach((file) => form.append("files", file));
    return req(`/spaces/${id}/documents`, { method: "POST", body: form });
  },
  doc: (id) => req(`/documents/${id}`),
  reprocess: (id) => req(`/documents/${id}/reprocess`, { method: "POST" }),
  review: (id, fields) => req(`/documents/${id}/review`, send("POST", { fields, approve: true })),
  queue: () => req("/review-queue"),
  stats: (id) => req(`/spaces/${id}/stats`),
  marketplace: () => req("/marketplace"),
  publish: (body) => req("/marketplace", send("POST", body)),
  applyTemplate: (spaceId, templateId) => req(`/spaces/${spaceId}/apply-template/${templateId}`, { method: "POST" }),
};

export function useLoad(fn, deps, interval) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const load = useCallback(() => fn().then((d) => { setData(d); setError(null); }).catch(setError), deps);
  useEffect(() => { load(); }, [load]);
  const ms = typeof interval === "function" ? interval(data) : interval;
  useEffect(() => {
    if (!ms) return;
    const timer = setInterval(load, ms);
    return () => clearInterval(timer);
  }, [load, ms]);
  return [data, load, error];
}
