const LABELS = {
  queued: "Queued",
  processing: "Processing",
  review: "Needs review",
  approved: "Approved",
  failed: "Failed",
  auto: "Auto-accepted",
  corrected: "Corrected",
};

export const StatusBadge = ({ status }) => <span className={`badge ${status}`}>{LABELS[status] || status}</span>;

export const pct = (value) => (value == null ? "–" : `${Math.round(value * 100)}%`);

export const Empty = ({ title, children }) => (
  <div className="empty">
    <h3>{title}</h3>
    <p>{children}</p>
  </div>
);
