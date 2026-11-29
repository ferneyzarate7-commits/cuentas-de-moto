(() => {
  const projectUrl = "https://bodxgcspzazmosjoxwdp.supabase.co";
  const publishableKey = "sb_publishable_MwrGwukhDwvPpYcs0rUPGA_m4DJWw9Y";
  const storageKey = "moto_supabase_session";

  function readSession() {
    try {
      return JSON.parse(localStorage.getItem(storageKey) || "null");
    } catch {
      return null;
    }
  }

  function saveSession(session) {
    localStorage.setItem(storageKey, JSON.stringify(session));
  }

  async function authRequest(path, body) {
    const response = await fetch(`${projectUrl}/auth/v1/${path}`, {
      method: "POST",
      headers: {
        apikey: publishableKey,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(body),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.msg || data.message || "No se pudo iniciar sesión.");
    return data;
  }

  async function requestCode(email) {
    await authRequest("otp", { email, create_user: true });
  }

  async function verifyCode(email, token) {
    const session = await authRequest("verify", { email, token, type: "email" });
    saveSession(session);
    return session.user;
  }

  async function accessToken() {
    let session = readSession();
    if (!session?.access_token || !session?.refresh_token) return null;
    if (session.expires_at && session.expires_at * 1000 > Date.now() + 60_000) {
      return session.access_token;
    }
    try {
      session = await authRequest("token?grant_type=refresh_token", { refresh_token: session.refresh_token });
      saveSession(session);
      return session.access_token;
    } catch {
      localStorage.removeItem(storageKey);
      return null;
    }
  }

  async function currentUser() {
    const token = await accessToken();
    if (!token) return null;
    const session = readSession();
    return session?.user || null;
  }

  async function accountRequest(method, owner, version, data) {
    const token = await accessToken();
    if (!token) throw new Error("Inicia sesión para sincronizar.");
    const filter = `owner=eq.${encodeURIComponent(owner)}`;
    const isInsert = version === 0;
    const url = isInsert
      ? `${projectUrl}/rest/v1/moto_accounts`
      : `${projectUrl}/rest/v1/moto_accounts?${filter}&version=eq.${version}`;
    const payload = isInsert
      ? { owner, version: 1, payload: data }
      : { version: version + 1, payload: data, updated_at: new Date().toISOString() };
    const response = await fetch(url, {
      method: isInsert ? "POST" : method,
      headers: {
        apikey: publishableKey,
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        Prefer: "return=representation",
      },
      body: JSON.stringify(payload),
    });
    if (response.status === 401) throw new Error("Vuelve a iniciar sesión para sincronizar.");
    if (!response.ok) throw new Error("No se pudo guardar la sincronización.");
    const result = await response.json();
    return result[0] || null;
  }

  async function readAccount(owner) {
    const token = await accessToken();
    if (!token) throw new Error("Inicia sesión para sincronizar.");
    const url = `${projectUrl}/rest/v1/moto_accounts?select=version,payload&owner=eq.${encodeURIComponent(owner)}`;
    const response = await fetch(url, {
      headers: { apikey: publishableKey, Authorization: `Bearer ${token}` },
      cache: "no-store",
    });
    if (!response.ok) throw new Error("No se pudo leer la sincronización.");
    const rows = await response.json();
    return rows.length ? { version: rows[0].version, data: rows[0].payload } : { version: 0, data: null };
  }

  async function writeAccount(owner, version, data) {
    return accountRequest(version === 0 ? "POST" : "PATCH", owner, version, data);
  }

  function signOut() {
    localStorage.removeItem(storageKey);
  }

  window.MotoCloud = { requestCode, verifyCode, currentUser, readAccount, writeAccount, signOut };
})();
