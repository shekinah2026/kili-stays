<script setup>
import { ref, onMounted, watch } from "vue";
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
const { statusMessage, errorMessage, notify, clearNotify } = useNotify();
const { lang, t } = useLang();

const activeTab = ref("properties");
const showAuthModal = ref(false);
const pendingAction = ref(null);
const panelRefreshKey = ref(0);

watch(isAuthenticated, (authed) => {
  if (authed) {
    showAuthModal.value = false;
  } else if (activeTab.value !== "properties") {
    activeTab.value = "properties";
  }
});

async function runPendingAction() {
  const action = pendingAction.value;
  pendingAction.value = null;

  if (!action) return;

  if (action.type === "tab" && action.tab) {
    if (action.tab === "audit" && currentUser.value?.role !== "ADMIN") {
      activeTab.value = "properties";
      return;
    }
    activeTab.value = action.tab;
    return;
  }

  if (action.type === "open-apply") {
    activeTab.value = "properties";
    panelRefreshKey.value += 1;
  }
}

async function handleLoggedIn() {
  try {
    await loadProfile();
    showAuthModal.value = false;
    panelRefreshKey.value += 1;
    await runPendingAction();
  } catch {
    logout();
  }
}

function handleLogout() {
  pendingAction.value = null;
  showAuthModal.value = false;
  logout();
  activeTab.value = "properties";
  panelRefreshKey.value += 1;
  notify(lang.value === "en" ? "You have been logged out." : "Umetoka kwenye mfumo.");
}

function handleOpenAuth(nextAction = null) {
  clearNotify();
  if (nextAction && typeof nextAction === "object" && nextAction.type) {
    pendingAction.value = nextAction;
  } else {
    pendingAction.value = null;
  }
  showAuthModal.value = true;
}

function handleSelectTab(tabName) {
  if (tabName === "audit" && currentUser.value?.role !== "ADMIN") {
    return;
  }
  if (!isAuthenticated.value && tabName !== "properties") {
    handleOpenAuth({ type: "tab", tab: tabName });
    return;
  }
  activeTab.value = tabName;
}

function handlePanelChanged(payload) {
  if (typeof payload === "string") {
    handleSelectTab(payload);
    return;
  }
  if (payload && typeof payload === "object") {
    if (payload.requireAuth) {
      handleOpenAuth(payload.action || null);
      return;
    }
    if (payload.tab) {
      handleSelectTab(payload.tab);
    }
  }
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
    <TopBar
      :user="currentUser"
      @logout="handleLogout"
      @open-auth="handleOpenAuth()"
    />

    <div class="mx-auto max-w-7xl px-4 pb-12 sm:px-6">
      <div
        v-if="statusMessage"
        class="mb-4 flex items-center justify-between gap-3 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800"
      >
        <span>{{ statusMessage }}</span>
        <button
          type="button"
          class="text-xs font-bold underline cursor-pointer"
          @click="clearNotify"
        >
          {{ lang === "en" ? "Dismiss" : "Funga" }}
        </button>
      </div>

      <div
        v-if="errorMessage"
        class="mb-4 flex items-center justify-between gap-3 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800"
      >
        <span>{{ errorMessage }}</span>
        <button
          type="button"
          class="text-xs font-bold underline cursor-pointer"
          @click="clearNotify"
        >
          {{ lang === "en" ? "Dismiss" : "Funga" }}
        </button>
      </div>

      <nav class="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div class="flex flex-wrap gap-2">
          <button
            type="button"
            class="rounded-xl px-4 py-2 text-sm font-bold transition cursor-pointer"
            :class="activeTab === 'properties' ? 'bg-teal-800 text-white shadow-2xs' : 'bg-white text-slate-700 border border-slate-200 hover:bg-slate-100'"
            @click="handleSelectTab('properties')"
          >
            {{ t("tabProperties") }}
          </button>

          <button
            type="button"
            class="rounded-xl px-4 py-2 text-sm font-bold transition cursor-pointer"
            :class="activeTab === 'tenancies' ? 'bg-teal-800 text-white shadow-2xs' : 'bg-white text-slate-700 border border-slate-200 hover:bg-slate-100'"
            @click="handleSelectTab('tenancies')"
          >
            {{ t("tabTenancies") }}
          </button>

          <button
            type="button"
            class="rounded-xl px-4 py-2 text-sm font-bold transition cursor-pointer"
            :class="activeTab === 'billing' ? 'bg-teal-800 text-white shadow-2xs' : 'bg-white text-slate-700 border border-slate-200 hover:bg-slate-100'"
            @click="handleSelectTab('billing')"
          >
            {{ t("tabBilling") }}
          </button>

          <button
            v-if="isAuthenticated && currentUser?.role === 'ADMIN'"
            type="button"
            class="rounded-xl px-4 py-2 text-sm font-bold transition cursor-pointer"
            :class="activeTab === 'audit' ? 'bg-teal-800 text-white shadow-2xs' : 'bg-white text-slate-700 border border-slate-200 hover:bg-slate-100'"
            @click="handleSelectTab('audit')"
          >
            Audit Logs
          </button>
        </div>

        <p v-if="!isAuthenticated" class="text-xs font-medium text-slate-500">
          {{ lang === "en"
            ? "Browse verified homes freely — sign in when ready to apply, sign leases, or pay."
            : "Vinjari nyumba zilizohakikiwa kwanza — ingia kwenye akaunti unapotaka kuomba, kusaini mkataba au kulipa." }}
        </p>
      </nav>

      <main>
        <PropertiesPanel
          v-if="activeTab === 'properties'"
          :key="`${isAuthenticated ? currentUser?.role || 'USER' : 'GUEST'}-${panelRefreshKey}`"
          :role="isAuthenticated ? (currentUser?.role || 'TENANT') : 'GUEST'"
          @changed="handlePanelChanged"
        />

        <template v-if="isAuthenticated">
          <TenanciesPanel
            v-if="activeTab === 'tenancies'"
            :role="currentUser?.role || 'TENANT'"
            @changed="handlePanelChanged"
          />
          <BillingPanel
            v-if="activeTab === 'billing'"
            :role="currentUser?.role || 'TENANT'"
          />
          <AuditLogsPanel
            v-if="activeTab === 'audit' && currentUser?.role === 'ADMIN'"
          />
        </template>
      </main>
    </div>

    <div
      v-if="!isAuthenticated && showAuthModal"
      class="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/65 p-3 sm:p-6 backdrop-blur-2xs overflow-y-auto"
      @click.self="showAuthModal = false"
    >
      <div class="relative my-auto w-full max-w-5xl">
        <button
          type="button"
          class="absolute right-4 top-4 z-10 rounded-full border border-slate-200 bg-white/95 px-3 py-1.5 text-xs font-bold text-slate-700 shadow-sm hover:bg-slate-100 cursor-pointer"
          @click="showAuthModal = false"
        >
          {{ lang === "en" ? "Close" : "Funga" }} ✕
        </button>

        <LoginView @logged-in="handleLoggedIn" />
      </div>
    </div>
  </div>
</template>
