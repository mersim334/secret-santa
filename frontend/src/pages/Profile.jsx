import { useEffect, useState } from "react";
import { ACCESS_TOKEN_KEY, fetchWorkerDashboard } from "../services/api.js";

function formatApiError(err) {
  const d = err.data?.detail;
  if (typeof d === "string") return d;
  return err.message || "Greška.";
}

export default function Profile() {
  const [data, setData] = useState(null);
  const [err, setErr] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem(ACCESS_TOKEN_KEY);
    if (!token) {
      setLoading(false);
      setErr("Nisi prijavljen.");
      return;
    }
    let cancelled = false;
    (async () => {
      try {
        const d = await fetchWorkerDashboard();
        if (!cancelled) setData(d);
      } catch (e) {
        if (!cancelled) setErr(formatApiError(e));
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <section className="page-profile worker-dashboard" aria-labelledby="profile-title">
      <h1 id="profile-title" className="page-title">
        Profil
      </h1>
      <p className="page-lead muted">Radnički pregled — ko ti je dodeljen kao primalac poklona.</p>
      <div className="card worker-dashboard-card">
        {loading && <p className="muted" style={{ margin: 0 }}>Učitavanje…</p>}
        {!loading && err && <p className="feedback err" style={{ margin: 0 }}>{err}</p>}
        {!loading && data && (
          <dl className="profile-dl worker-dashboard-dl">
            <dt>Ime</dt>
            <dd>{data.first_name}</dd>
            <dt>Prezime</dt>
            <dd>{data.last_name}</dd>
            <dt>Email</dt>
            <dd>{data.email}</dd>
            <dt>Kupuješ poklon za</dt>
            <dd>
              {data.secret_santa_assignee ? (
                <strong>{data.secret_santa_assignee}</strong>
              ) : (
                <span className="muted" style={{ margin: 0 }}>
                  {data.secret_santa_pending_message}
                </span>
              )}
            </dd>
          </dl>
        )}
      </div>
    </section>
  );
}
