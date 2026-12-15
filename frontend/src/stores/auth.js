import { ref, computed } from "vue";
import api from "../api";

const currentUser = ref(null);
const accessToken = ref(localStorage.getItem("ks_access_token") || "");

export function useAuth() {
  const isAuthenticated = computed(() => Boolean(accessToken.value && currentUser.value));

  async function setSessionTokens(access, refresh) {
    accessToken.value = access;
    localStorage.setItem("ks_access_token", access);
    if (refresh) {
      localStorage.setItem("ks_refresh_token", refresh);
    }
    await loadProfile();
  }

  async function login(username, password) {
    const res = await api.post("/auth/login/", { username, password });
    await setSessionTokens(res.data.access, res.data.refresh);
  }

  async function loadProfile() {
    const storedToken = localStorage.getItem("ks_access_token") || "";
    if (!accessToken.value && storedToken) {
      accessToken.value = storedToken;
    }
    if (!accessToken.value) {
      currentUser.value = null;
      return null;
    }
    const res = await api.get("/auth/me/");
    currentUser.value = res.data;
    return currentUser.value;
  }

  function logout() {
    accessToken.value = "";
    currentUser.value = null;
    localStorage.removeItem("ks_access_token");
    localStorage.removeItem("ks_refresh_token");
  }

  return {
    currentUser,
    accessToken,
    isAuthenticated,
    login,
    setSessionTokens,
    loadProfile,
    logout,
  };
}