import { useEffect, useMemo, useState } from "react";
import {
  fetchAdminData,
  fetchGroupPairs,
  generateGroupPairs,
  saveSantaRound,
  setActiveAdminGroup,
  updatePairReceiver,
} from "../services/api.js";

function formatErr(err) {
  const d = err.data?.detail;
  if (typeof d === "string") return d;
  return err.message || "Greška.";
}

function formatRoundDate(iso) {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  const day = String(d.getDate()).padStart(2, "0");
  const month = String(d.getMonth() + 1).padStart(2, "0");
  const year = d.getFullYear();
  return `${day}.${month}.${year}`;
}

function activePairParticipantIds(activePairs) {
  const s = new Set();
  for (const p of activePairs) {
    s.add(p.giver_id);
    s.add(p.receiver_id);
  }
  return s;
}

/** Opcije u dropdown-u: učesnici runde, bez samog sebe, bez već «zauzetih» primalaca (osim trenutnog). */
function receiverChoicesForPair(activePairs, pair, usersById) {
  const pool = activePairParticipantIds(activePairs);
  const taken = new Set(
    activePairs.filter((x) => x.id !== pair.id).map((x) => x.receiver_id),
  );
  const ids = [...pool].filter(
    (uid) => uid !== pair.giver_id && (!taken.has(uid) || uid === pair.receiver_id),
  );
  const users = ids
    .map((id) => usersById.get(id))
    .filter(Boolean)
    .sort((a, b) =>
      `${a.first_name} ${a.last_name}`.localeCompare(`${b.first_name} ${b.last_name}`, "sr"),
    );
  const cur = usersById.get(pair.receiver_id);
  if (cur && !users.some((u) => u.id === cur.id)) {
    return [...users, cur].sort((a, b) =>
      `${a.first_name} ${a.last_name}`.localeCompare(`${b.first_name} ${b.last_name}`, "sr"),
    );
  }
  return users;
}

export default function Admin() {
  const [data, setData] = useState(null);
  const [err, setErr] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);
  const [groupId, setGroupId] = useState(null);
  const [selectedIds, setSelectedIds] = useState(() => new Set());
  const [groupPairs, setGroupPairs] = useState([]);
  const [pairsLoading, setPairsLoading] = useState(false);

  const usersById = useMemo(
    () => new Map((data?.users ?? []).map((u) => [u.id, u])),
    [data],
  );

  const hasAnyGroup = (data?.groups?.length ?? 0) > 0;
  /** Generate: iz postojeće grupe u listi, ili prvi put od označenih korisnika (nema još grupa). */
  const canGenerate =
    Boolean(groupId) || (!hasAnyGroup && !groupId && selectedIds.size >= 2);

  function applyOverview(o, preferredGroupId = null) {
    setData(o);
    const next =
      preferredGroupId != null && o.groups?.some((g) => g.id === preferredGroupId)
        ? preferredGroupId
        : groupId != null && o.groups?.some((g) => g.id === groupId)
          ? groupId
          : o.groups?.find((g) => g.is_active)?.id ?? o.groups?.[0]?.id ?? null;
    setGroupId(next);
    const g = o.groups?.find((x) => x.id === next);
    setSelectedIds(new Set(g?.member_ids ?? []));
  }

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoading(true);
      setErr(null);
      try {
        const o = await fetchAdminData();
        if (cancelled) return;
        applyOverview(o, null);
      } catch (e) {
        if (!cancelled) setErr(formatErr(e));
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- samo mount
  }, []);

  useEffect(() => {
    if (!groupId || !data) {
      setGroupPairs([]);
      setPairsLoading(false);
      return;
    }
    let cancelled = false;
    (async () => {
      setPairsLoading(true);
      try {
        const pairs = await fetchGroupPairs(groupId);
        if (!cancelled) setGroupPairs(pairs);
      } catch {
        if (!cancelled) setGroupPairs([]);
      } finally {
        if (!cancelled) setPairsLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [groupId, data]);

  async function runAction(fn) {
    setBusy(true);
    setMsg(null);
    setErr(null);
    try {
      const customMsg = await fn();
      setMsg(typeof customMsg === "string" ? customMsg : "Gotovo.");
    } catch (e) {
      setErr(formatErr(e));
    } finally {
      setBusy(false);
    }
  }

  function toggleUser(id) {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  return (
    <section className="admin-page" aria-labelledby="admin-title">
      <h1 id="admin-title" className="page-title">
        Admin
      </h1>

      {loading && <p className="muted">Učitavanje…</p>}
      {!loading && err && <p className="feedback err">{err}</p>}
      {!loading && data && (
        <>
          {msg && <p className="feedback ok">{msg}</p>}

          {/* 1. Tabela korisnika */}
          <div className="admin-section">
            <h2 className="admin-section-title">
              <span className="admin-section-num">1</span> Korisnici
            </h2>
            <div className="card admin-table-wrap">
              <table className="admin-table">
                <thead>
                  <tr>
                    <th>U žrebu</th>
                    <th>ID</th>
                    <th>Ime</th>
                    <th>Prezime</th>
                    <th>Email</th>
                    <th>Admin</th>
                  </tr>
                </thead>
                <tbody>
                  {data.users?.map((u) => (
                    <tr key={u.id}>
                      <td>
                        <input
                          type="checkbox"
                          checked={selectedIds.has(u.id)}
                          disabled={busy}
                          onChange={() => toggleUser(u.id)}
                          title="Član sledeće runde (Save)"
                        />
                      </td>
                      <td>{u.id}</td>
                      <td>{u.first_name}</td>
                      <td>{u.last_name}</td>
                      <td>{u.email}</td>
                      <td>{u.is_admin ? "Da" : "Ne"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* 2. Generate · 3. Save */}
          <div className="admin-section">
            <h2 className="admin-section-title">
              <span className="admin-section-num">2–3</span> Grupa i akcije
            </h2>
            <div className="card admin-toolbar">
              <div className="admin-row">
                <label className="admin-label">
                  Izvor članova za Generate (stara grupa ostaje u istoriji)
                  <select
                    className="admin-select"
                    value={groupId ?? ""}
                    onChange={(e) => {
                      const v = e.target.value ? Number(e.target.value) : null;
                      setGroupId(v);
                      const g = data.groups?.find((x) => x.id === v);
                      setSelectedIds(new Set(g?.member_ids ?? []));
                    }}
                  >
                    {data.groups?.length === 0 && (
                      <option value="">
                        — Nema još grupa — označi bar 2 učesnika u tabeli, zatim Generate ili Save —
                      </option>
                    )}
                    {data.groups?.map((g) => (
                      <option key={g.id} value={g.id}>
                        Grupa #{g.id} {g.is_active ? "(aktivna)" : "(neaktivna)"} — {g.member_count}{" "}
                        čl.
                      </option>
                    ))}
                  </select>
                </label>
                <button
                  type="button"
                  className="btn btn-secondary"
                  disabled={busy || !groupId || data.groups?.find((g) => g.id === groupId)?.is_active}
                  onClick={() =>
                    runAction(async () => {
                      await setActiveAdminGroup(groupId);
                      const o = await fetchAdminData();
                      applyOverview(o, groupId);
                      return `Grupa #${groupId} je sada aktivna runda.`;
                    })
                  }
                >
                  Postavi kao aktivnu rundu
                </button>
              </div>
              <div className="admin-actions admin-actions-labeled">
                <div className="admin-action-block">
                  <span className="admin-action-label">
                    <span className="admin-section-num inline">2</span> Generate
                  </span>
                  <button
                    type="button"
                    className="btn"
                    disabled={busy || !canGenerate}
                    onClick={() =>
                      runAction(async () => {
                        let result;
                        if (groupId) {
                          result = await generateGroupPairs(groupId);
                        } else {
                          result = await saveSantaRound([...selectedIds]);
                        }
                        const o = await fetchAdminData();
                        applyOverview(o, result.group_id);
                        return `Nova grupa #${result.group_id} — ${result.pairs_created} parova (${result.worker_count} radnika${result.admin_in_draw ? ", admin u žrebu" : ""}).`;
                      })
                    }
                  >
                    {groupId ? "Ponovo izvuci parove" : "Izvuci parove od označenih"}
                  </button>
                </div>
                <div className="admin-action-block">
                  <span className="admin-action-label">
                    <span className="admin-section-num inline">3</span> Save
                  </span>
                  <button
                    type="button"
                    className="btn btn-primary-strong"
                    disabled={busy || selectedIds.size < 2}
                    onClick={() =>
                      runAction(async () => {
                        const result = await saveSantaRound([...selectedIds]);
                        const o = await fetchAdminData();
                        applyOverview(o, result.group_id);
                        return `Nova runda sačuvana — grupa #${result.group_id}, ${result.pairs_created} parova (${result.worker_count} radnika${result.admin_in_draw ? ", admin u žrebu" : ""}).`;
                      })
                    }
                  >
                    Sačuvaj novu rundu
                  </button>
                </div>
              </div>
              <p className="muted admin-hint">
                <strong>Save (3)</strong>: nova aktivna grupa od <em>čekiranih</em> korisnika, automatski žreb;
                prethodna aktivna grupa postaje neaktivna. <strong>Generate (2)</strong>: ako je u listi izabrana
                grupa — nova runda sa <em>istim članovima</em> te grupe, novi žreb (stara grupa ostaje u istoriji).
                Ako još <strong>nema grupa</strong>, Generate koristi iste označene učesnike kao Save (prva runda).
                Treba najmanje <strong>dva radnika</strong> (ne-admin) među učesnicima. Parno radnika — admin ne
                ulazi u žreb; <strong>neparno</strong> — u krug ulazi ulogovani admin.
              </p>
            </div>
          </div>

          {/* 4. Lista parova */}
          <div className="admin-section">
            <h2 className="admin-section-title">
              <span className="admin-section-num">4</span> Parovi izabrane grupe
            </h2>
            <p className="muted admin-hint" style={{ marginTop: 0 }}>
              Izborom grupe gore prikazuju se parovi te runde — i <strong>neaktivne</strong> možeš uređivati.
              Radnici vide dodjelu samo za <strong>aktivnu</strong> rundu.
            </p>
            <div className="card admin-table-wrap">
              <table className="admin-table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Grupa</th>
                    <th>Davalac</th>
                    <th>Primalac</th>
                  </tr>
                </thead>
                <tbody>
                  {!groupId && (
                    <tr>
                      <td colSpan={4} className="muted">
                        Izaberi grupu u listi iznad.
                      </td>
                    </tr>
                  )}
                  {groupId && pairsLoading && (
                    <tr>
                      <td colSpan={4} className="muted">
                        Učitavanje parova…
                      </td>
                    </tr>
                  )}
                  {groupId && !pairsLoading && groupPairs.length === 0 && (
                    <tr>
                      <td colSpan={4} className="muted">
                        Nema parova za ovu grupu.
                      </td>
                    </tr>
                  )}
                  {groupId &&
                    !pairsLoading &&
                    groupPairs.map((p) => {
                      const choices = receiverChoicesForPair(groupPairs, p, usersById);
                      return (
                        <tr key={p.id}>
                          <td>{p.id}</td>
                          <td>{p.group_id}</td>
                          <td>{p.giver_name}</td>
                          <td>
                            <select
                              className="admin-select admin-pair-receiver-select"
                              aria-label={`Primalac za ${p.giver_name}`}
                              value={p.receiver_id}
                              disabled={busy}
                              onChange={(e) => {
                                const rid = Number(e.target.value);
                                if (rid === p.receiver_id) return;
                                runAction(async () => {
                                  await updatePairReceiver(p.id, rid);
                                  const o = await fetchAdminData();
                                  applyOverview(o, groupId);
                                  return "Primalac ažuriran.";
                                });
                              }}
                            >
                              {choices.map((u) => (
                                <option key={u.id} value={u.id}>
                                  {u.first_name} {u.last_name}
                                </option>
                              ))}
                            </select>
                          </td>
                        </tr>
                      );
                    })}
                </tbody>
              </table>
              <p className="muted admin-hint admin-active-pairs-hint">
                Ručno menjanje primaoca (bilo koja grupa). Validacija na serveru: nije sebi, nema duplog primaoca.
              </p>
            </div>
          </div>

          {/* 5. Istorija */}
          <div className="admin-section">
            <h2 className="admin-section-title">
              <span className="admin-section-num">5</span> Istorija rundi
            </h2>
            <div className="card admin-history">
              {!data.history_rounds?.length && (
                <p className="muted admin-history-line">Nema istorije.</p>
              )}
              {data.history_rounds?.map((r) => (
                <p key={r.group_id} className="admin-history-line">
                  <span className="admin-history-meta">
                    Grupa #{r.group_id} {formatRoundDate(r.created_at)}
                  </span>{" "}
                  <span className="admin-history-chain">{r.chain}</span>
                </p>
              ))}
            </div>
          </div>
        </>
      )}
    </section>
  );
}
