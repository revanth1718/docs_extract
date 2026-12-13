import { Link } from "react-router-dom";
import { api, useLoad } from "../api.js";
import { Empty, pct } from "../components/ui.jsx";

export default function Review() {
  const [docs] = useLoad(() => api.queue(), [], 5000);
  return (
    <>
      <header className="page-head">
        <div>
          <h1>Review queue</h1>
          <p className="muted">Documents with fields the system was not sure about. Least confident first.</p>
        </div>
      </header>
      {docs && docs.length === 0 && (
        <Empty title="Nothing to review">Documents appear here when a field falls below the confidence threshold or fails validation.</Empty>
      )}
      {docs && docs.length > 0 && (
        <table>
          <thead>
            <tr><th>Document</th><th>Space</th><th className="num">Confidence</th><th></th></tr>
          </thead>
          <tbody>
            {docs.map((d) => (
              <tr key={d.id}>
                <td>{d.filename}</td>
                <td>{d.space_name}</td>
                <td className="num">{pct(d.avg_confidence)}</td>
                <td className="num"><Link to={`/documents/${d.id}`}>Review</Link></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}
