import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../AuthContext.jsx";
import {
  ACCESS_TOKEN_KEY,
  clearAccessToken,
  loginWithPassword,
} from "../services/api.js";

function formatApiError(err) {
  const d = err.data?.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d)) {
    return d.map((x) => (x.msg ? `${x.loc?.join(".")}: ${x.msg}` : JSON.stringify(x))).join("; ");
  }
  return err.message || "Greška pri prijavi.";
}

export default function Login() {
  const navigate = useNavigate();
  const { refreshUser } = useAuth();
  const [loading, setLoading] = useState(false);
  const [feedback, setFeedback] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    setFeedback(null);
    const form = e.currentTarget;
    const fd = new FormData(form);
    const email = String(fd.get("email") || "").trim();
    const password = String(fd.get("password") || "");

    if (!email || !password) {
      setFeedback({ type: "err", text: "Unesi email i lozinku." });
      return;
    }

    const asAdmin = fd.get("login_role") === "admin";

    setLoading(true);
    try {
      const data = await loginWithPassword(email, password, { asAdmin });
      if (data?.access_token) {
        localStorage.setItem(ACCESS_TOKEN_KEY, data.access_token);
        await refreshUser();
        setFeedback({ type: "ok", text: "Uspešna prijava." });
        navigate("/profile", { replace: true });
      } else {
        setFeedback({ type: "err", text: "Neočekivani odgovor servera." });
      }
    } catch (err) {
      clearAccessToken();
      setFeedback({ type: "err", text: formatApiError(err) });
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="page-login" aria-labelledby="login-title">
      <h1 id="login-title" className="page-title">
        Prijava
      </h1>
      <div className="card">
        <form className="form-login" onSubmit={handleSubmit} noValidate>
          <div className="field">
            <label htmlFor="login-email">Email</label>
            <input
              id="login-email"
              name="email"
              type="email"
              autoComplete="username"
              required
            />
          </div>
          <div className="field">
            <label htmlFor="login-password">Lozinka</label>
            <input
              id="login-password"
              name="password"
              type="password"
              autoComplete="current-password"
              required
            />
          </div>
          <fieldset className="field role-fieldset">
            <legend className="role-legend">Tip prijave</legend>
            <div className="role-options">
              <label className="role-option">
                <input type="radio" name="login_role" value="user" defaultChecked />
                Korisnik
              </label>
              <label className="role-option">
                <input type="radio" name="login_role" value="admin" />
                Administrator
              </label>
            </div>
          </fieldset>
          <button type="submit" className="btn" disabled={loading}>
            {loading ? "Šaljem…" : "Prijavi se"}
          </button>
        </form>
        {feedback && (
          <p className={feedback.type === "ok" ? "feedback ok" : "feedback err"}>{feedback.text}</p>
        )}
      </div>
    </section>
  );
}
