/**
 * Osnovni HTTP sloj prema backendu (Vite proxy: /api i /health -> :8000).
 * Podrazumevano: šalje Authorization: Bearer <token> iz localStorage na svaki zahtev.
 */

export const ACCESS_TOKEN_KEY = "access_token";

const defaultHeaders = { Accept: "application/json" };

async function parseResponse(res) {
  const text = await res.text();
  if (!text) return null;
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}

function authHeaders(sendAuth) {
  if (sendAuth === false) return {};
  const token =
    typeof localStorage !== "undefined" ? localStorage.getItem(ACCESS_TOKEN_KEY) : null;
  return token ? { Authorization: `Bearer ${token}` } : {};
}

/**
 * @param {string} path
 * @param {RequestInit & { auth?: boolean }} options - auth: false za login/register bez Bearer-a
 */
export async function request(path, options = {}) {
  const url = path.startsWith("http") ? path : path;
  const { headers, body, auth: sendAuth = true, ...rest } = options;
  const isForm = body instanceof FormData;
  const isUrlEncoded = body instanceof URLSearchParams;

  const merged = {
    ...defaultHeaders,
    ...authHeaders(sendAuth),
    ...headers,
  };

  if (!isForm && !isUrlEncoded) {
    merged["Content-Type"] = merged["Content-Type"] ?? "application/json";
  }

  const res = await fetch(url, {
    ...rest,
    headers: merged,
    body:
      isForm || isUrlEncoded || typeof body === "string"
        ? body
        : body !== undefined && body !== null
          ? JSON.stringify(body)
          : body,
  });

  const data = await parseResponse(res);

  if (!res.ok) {
    const err = new Error(typeof data === "string" ? data : res.statusText);
    err.status = res.status;
    err.data = data;
    throw err;
  }

  return data;
}

export function getHealth() {
  return request("/health");
}

export function registerUser(payload) {
  return request("/api/auth/register", { method: "POST", body: payload, auth: false });
}

export function loginWithPassword(email, password, { asAdmin = false } = {}) {
  const body = new URLSearchParams();
  body.set("username", email);
  body.set("password", password);
  if (asAdmin) {
    body.set("as_admin", "true");
  }
  return request("/api/auth/login", { method: "POST", body, auth: false });
}

export function fetchCurrentUser() {
  return request("/api/auth/me");
}

export function fetchWorkerDashboard() {
  return request("/api/worker/my-pair");
}

export function clearAccessToken() {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
}

/** Korisnici + stanje grupa i parova (dva zahteva). */
export async function fetchAdminData() {
  const [users, pairState] = await Promise.all([
    request("/api/admin/users"),
    request("/api/admin/pair-history"),
  ]);
  return {
    users,
    groups: pairState.groups,
    history_rounds: pairState.history_rounds,
  };
}

export function fetchGroupPairs(groupId) {
  return request(`/api/admin/groups/${groupId}/pairs`);
}

/** Nova runda: deaktivira staru aktivnu grupu, pravi novu sa članovima i parovima. */
export function saveSantaRound(userIds) {
  return request("/api/admin/save-pairs", { method: "POST", body: { user_ids: userIds } });
}

export function generateGroupPairs(groupId) {
  return request("/api/admin/generate-pairs", {
    method: "POST",
    body: { group_id: groupId },
  });
}

/** Postavi koji krug je aktivan (ostale grupe postaju neaktivne). */
export function setActiveAdminGroup(groupId) {
  return request(`/api/admin/active-group/${groupId}`, { method: "POST" });
}

export function updatePairReceiver(pairId, receiverId) {
  return request(`/api/admin/pair/${pairId}`, {
    method: "PUT",
    body: { receiver_id: receiverId },
  });
}
