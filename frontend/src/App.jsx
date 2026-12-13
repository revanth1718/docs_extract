import { NavLink, Route, Routes } from "react-router-dom";
import Spaces from "./pages/Spaces.jsx";
import Space from "./pages/Space.jsx";
import Document from "./pages/Document.jsx";
import Review from "./pages/Review.jsx";
import Marketplace from "./pages/Marketplace.jsx";

export default function App() {
  return (
    <div className="shell">
      <nav className="rail">
        <div className="brand">docs_extract</div>
        <NavLink to="/" end>Spaces</NavLink>
        <NavLink to="/review">Review queue</NavLink>
        <NavLink to="/marketplace">Marketplace</NavLink>
      </nav>
      <main>
        <Routes>
          <Route path="/" element={<Spaces />} />
          <Route path="/spaces/:id" element={<Space />} />
          <Route path="/documents/:id" element={<Document />} />
          <Route path="/review" element={<Review />} />
          <Route path="/marketplace" element={<Marketplace />} />
        </Routes>
      </main>
    </div>
  );
}
