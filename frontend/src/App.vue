<script setup>
import { ref, onMounted } from "vue";
import { useAuth } from "./stores/auth";
import { useNotify } from "./composables/useNotify";
import { useLang } from "./composables/useLang";
import TopBar from "./components/TopBar.vue";
import LoginView from "./components/LoginView.vue";
import PropertiesPanel from "./components/PropertiesPanel.vue";
import TenanciesPanel from "./components/TenanciesPanel.vue";
import BillingPanel from "./components/BillingPanel.vue";
import AuditLogsPanel from "./components/AuditLogsPanel.vue";

const { currentUser, isAuthenticated, loadProfile, logout } = useAuth();
const { statusMessage, errorMessage, notify } = useNotify();
const { lang, t } = useLang();
const activeTab = ref("properties");

async function handleLoggedIn() {
  try {
    await loadProfile();
    activeTab.value = "properties";
  } catch {
    logout();
  }
}

function handleLogout() {
  logout();
  activeTab.value = "properties";
  notify(lang.value === "en" ? "You have been logged out." : "Umetoka kwenye mfumo.");
}

function handleOpenAuth() {
  logout();
  activeTab.value = "properties";
}

onMounted(async () => {
  try {
    await loadProfile();
  } catch {
    logout();
  }
});
</script>

<template>
  <div class="min-h-screen bg-slate-50 text-slate-800">
    <TopBar :user="currentUser" @logout="handleLogout" @open-auth="handleOpenAuth" />

    <div class="mx-auto max-w-7xl px-4 pb-12 sm:px-6">
      <div v-if="statusMessage" class="mb-4 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800">
        {{ statusMessage }}
      </div>
      <div v-if="errorMessage" class="mb-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800">
        {{ errorMessage }}
      </div>

      <LoginView v-if="!isAuthenticated" @logged-in="handleLoggedIn" />

      <main v-else>
        <nav class="mb-6 flex flex-wrap gap-2">
          <button
            type="button"
            class="rounded-xl px-4 py-2 text-sm font-bold transition cursor-pointer"
            :class="activeTab === 'properties' ? 'bg-teal-800 text-white shadow-2xs' : 'bg-white text-slate-700 border border-slate-200 hover:bg-slate-100'"
            @click="activeTab = 'properties'"
          >
            {{ t("tabProperties") }}
          </button>
          <button
            type="button"
            class="rounded-xl px-4 py-2 text-sm font-bold transition cursor-pointer"
            :class="activeTab === 'tenancies' ? 'bg-teal-800 text-white shadow-2xs' : 'bg-white text-slate-700 border border-slate-200 hover:bg-slate-100'"
            @click="activeTab = 'tenancies'"
          >
            {{ t("tabTenancies") }}
          </button>
          <button
            type="button"
            class="rounded-xl px-4 py-2 text-sm font-bold transition cursor-pointer"
            :class="activeTab === 'billing' ? 'bg-teal-800 text-white shadow-2xs' : 'bg-white text-slate-700 border border-slate-200 hover:bg-slate-100'"
            @click="activeTab = 'billing'"
          >
            {{ t("tabBilling") }}
          </button>
          <button
            v-if="currentUser?.role === 'ADMIN'"
            type="button"
            class="rounded-xl px-4 py-2 text-sm font-bold transition cursor-pointer"
            :class="activeTab === 'audit' ? 'bg-teal-800 text-white shadow-2xs' : 'bg-white text-slate-700 border border-slate-200 hover:bg-slate-100'"
            @click="activeTab = 'audit'"
          >
            Audit Logs
          </button>
        </nav>

        <PropertiesPanel v-if="activeTab === 'properties'" :role="currentUser.role" @changed="activeTab = $event" />
        <TenanciesPanel v-if="activeTab === 'tenancies'" :role="currentUser.role" @changed="activeTab = $event" />
        <BillingPanel v-if="activeTab === 'billing'" :role="currentUser.role" />
        <AuditLogsPanel v-if="activeTab === 'audit' && currentUser.role === 'ADMIN'" />
      </main>
    </div>
  </div>
</template>