import { NavLink, Route, Routes, useNavigate } from "react-router-dom";
import { useAuth } from "./AuthContext.jsx";
import Admin from "./pages/Admin.jsx";
import Login from "./pages/Login.jsx";
import Profile from "./pages/Profile.jsx";
import Register from "./pages/Register.jsx";

const linkClass = ({ isActive }) => (isActive ? "nav-link active" : "nav-link");

export default function App() {
  const navigate = useNavigate();
  const { user, logout } = useAuth();

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  return (
    <div className="layout">
      <header className="header">
        <strong className="brand">Secret Santa</strong>
        <nav className="nav">
          {!user && (
            <>
              <NavLink to="/login" className={linkClass}>
                Prijava
              </NavLink>
              <NavLink to="/register" className={linkClass}>
                Registracija
              </NavLink>
            </>
          )}
          {user && (
            <>
              <NavLink to="/profile" className={linkClass}>
                Profil
              </NavLink>
              {user.is_admin && (
                <NavLink to="/admin" className={linkClass}>
                  Admin
                </NavLink>
              )}
            </>
          )}
        </nav>
        {user && (
          <div className="nav-session">
            <span className="nav-session-email muted" title={user.email}>
              {user.email}
            </span>
            <button type="button" className="btn btn-secondary btn-small" onClick={handleLogout}>
              Odjava
            </button>
          </div>
        )}
      </header>
      <main className="main">
        <Routes>
          <Route path="/" element={<Login />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/profile" element={<Profile />} />
          <Route path="/admin" element={<Admin />} />
        </Routes>
      </main>
    </div>
  );
}
