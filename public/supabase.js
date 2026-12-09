(() => {
  const projectUrl = "https://bodxgcspzazmosjoxwdp.supabase.co";
  const publishableKey = "sb_publishable_MwrGwukhDwvPpYcs0rUPGA_m4DJWw9Y";
  const storageKey = "moto_supabase_session";
  let refreshing=null;
  const terminalRefreshCodes=new Set(["refresh_token_not_found","refresh_token_already_used","session_not_found","session_expired","user_not_found","user_banned"]);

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
    if (!response.ok) throw Object.assign(new Error(data.msg || data.message || "No se pudo iniciar sesión."),{status:response.status,code:data.error_code});
    return data;
  }

  async function signIn(email, password) {
    const session = await authRequest("token?grant_type=password", { email, password });
    if (!session.access_token || !session.user?.id) throw new Error("No se pudo iniciar sesión.");
    saveSession(session);
    return session.user;
  }

  async function signUp(email, password) {
    const result = await authRequest("signup", { email, password });
    if (result.access_token && result.user?.id) {
      saveSession(result);
      return { user: result.user, needsConfirmation: false };
    }
    return { user: result.user || null, needsConfirmation: true };
  }

  async function consumeEmailRedirect() {
    const params = new URLSearchParams(location.hash.replace(/^#/, ""));
    const accessToken = params.get("access_token");
    if (!accessToken) return null;
    const response = await fetch(`${projectUrl}/auth/v1/user`, {
      headers: { apikey: publishableKey, Authorization: `Bearer ${accessToken}` },
      cache: "no-store",
    });
    const user = await response.json().catch(() => null);
    if (!response.ok || !user?.id) throw new Error("El enlace de acceso venció o ya fue usado. Solicita otro.");
    const expiresIn = Number(params.get("expires_in") || 3600);
    saveSession({
      access_token: accessToken,
      refresh_token: params.get("refresh_token"),
      expires_at: Number(params.get("expires_at") || Math.floor(Date.now() / 1000) + expiresIn),
      user,
    });
    history.replaceState(null, "", location.pathname + location.search);
    return user;
  }

  async function accessToken() {
    const session=readSession();
    if(!session?.access_token||!session.refresh_token)return null;
    if(session.expires_at&&session.expires_at*1000>Date.now()+60000)return session.access_token;
    if(refreshing?.token===session.refresh_token)return refreshing.promise;
    const request={token:session.refresh_token};
    const sameSession=()=>{
      const saved=readSession();
      return saved?.user?.id===session.user?.id&&saved?.refresh_token===session.refresh_token;
    };
    request.promise=(async()=>{
      try {
        const updated=await authRequest("token?grant_type=refresh_token",{refresh_token:session.refresh_token});
        if(!sameSession())return null;
        if(!updated.access_token||!updated.refresh_token||!updated.user?.id||updated.user.id!==session.user?.id)
          throw new Error("La renovación de sesión no se pudo comprobar.");
        saveSession(updated);
        return updated.access_token;
      } catch(error){
        if(!sameSession())return null;
        if((error.status===400||error.status===401||error.status===403)&&terminalRefreshCodes.has(error.code)){
          localStorage.removeItem(storageKey);
          return null;
        }
        // Keep the existing identity on transient failures; it is not a new login.
        throw error;
      } finally {
        if(refreshing===request)refreshing=null;
      }
    })();
    refreshing=request;
    return request.promise;
  }

  async function currentUser() {
    const redirectedUser=await consumeEmailRedirect();
    if(redirectedUser)return redirectedUser;
    const cached=readSession();
    try {
      return await accessToken()?readSession()?.user||null:null;
    } catch(error){
      const latest=readSession();
      if(cached?.user?.id&&latest?.user?.id===cached.user.id&&latest.refresh_token===cached.refresh_token)return cached.user;
      throw error;
    }
  }

  async function accountRequest(method, owner, version, data) {
    const token = await accessToken();
    if (!token || readSession()?.user?.id!==owner) throw new Error("Inicia sesión para sincronizar.");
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
    if (!token || readSession()?.user?.id!==owner) throw new Error("Inicia sesión para sincronizar.");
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

    async function updateUser(attributes) {
    const token = await accessToken();
    if (!token) throw new Error("Inicia sesión para administrar el perfil.");
    const response = await fetch(`${projectUrl}/auth/v1/user`, {
      method: "PUT",
      headers: { apikey: publishableKey, Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
      body: JSON.stringify(attributes),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.msg || data.message || "No se pudo actualizar el perfil.");
    const session = readSession();
    if (session) { session.user = data; saveSession(session); }
    return data;
  }

window.MotoCloud = { signIn, signUp, currentUser, readAccount, writeAccount, signOut, updateUser };
})();
