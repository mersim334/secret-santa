import { useState } from "react";
import { registerUser } from "../services/api.js";

function formatApiError(err) {
  const d = err.data?.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d)) {
    return d.map((x) => (x.msg ? `${x.loc?.join(".")}: ${x.msg}` : JSON.stringify(x))).join("; ");
  }
  if (d && typeof d === "object") return JSON.stringify(d);
  return err.message || "Greška pri registraciji.";
}

export default function Register() {
  const [loading, setLoading] = useState(false);
  const [feedback, setFeedback] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    setFeedback(null);
    const form = e.currentTarget;
    const fd = new FormData(form);
    const first_name = String(fd.get("first_name") || "").trim();
    const last_name = String(fd.get("last_name") || "").trim();
    const email = String(fd.get("email") || "").trim();
    const password = String(fd.get("password") || "");
    const date_of_birth = String(fd.get("date_of_birth") || "");

    if (!first_name || !last_name || !email || !date_of_birth) {
      setFeedback({ type: "err", text: "Popuni ime, prezime, email i datum rođenja." });
      return;
    }
    if (password.length < 8) {
      setFeedback({ type: "err", text: "Lozinka mora imati najmanje 8 karaktera." });
      return;
    }

    setLoading(true);
    try {
      await registerUser({
        first_name,
        last_name,
        email,
        password,
        date_of_birth,
      });
      setFeedback({ type: "ok", text: "Nalog je kreiran. Možeš se prijaviti." });
      form.reset();
    } catch (err) {
      setFeedback({ type: "err", text: formatApiError(err) });
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="page-register" aria-labelledby="register-title">
      <h1 id="register-title" className="page-title">
        Registracija
      </h1>
      <div className="card">
        <form className="form-register" onSubmit={handleSubmit} noValidate>
          <div className="field">
            <label htmlFor="register-first-name">Ime</label>
            <input
              id="register-first-name"
              name="first_name"
              type="text"
              autoComplete="given-name"
              required
            />
          </div>
          <div className="field">
            <label htmlFor="register-last-name">Prezime</label>
            <input
              id="register-last-name"
              name="last_name"
              type="text"
              autoComplete="family-name"
              required
            />
          </div>
          <div className="field">
            <label htmlFor="register-email">Email</label>
            <input id="register-email" name="email" type="email" autoComplete="email" required />
          </div>
          <div className="field">
            <label htmlFor="register-password">Lozinka</label>
            <input
              id="register-password"
              name="password"
              type="password"
              autoComplete="new-password"
              minLength={8}
              required
            />
          </div>
          <div className="field">
            <label htmlFor="register-dob">Datum rođenja</label>
            <input id="register-dob" name="date_of_birth" type="date" required />
          </div>
          <button type="submit" className="btn" disabled={loading}>
            {loading ? "Šaljem…" : "Registruj se"}
          </button>
        </form>
        {feedback && (
          <p className={feedback.type === "ok" ? "feedback ok" : "feedback err"}>{feedback.text}</p>
        )}
        <p className="muted">
          Lozinka se šalje kao običan tekst preko HTTPS-a; backend je hešira (bcrypt) i u bazi čuva samo
          heš u koloni <code>password_hash</code>.
        </p>
      </div>
    </section>
  );
}
