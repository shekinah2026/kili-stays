<!-- SmartAccessPanel.vue -->
<script setup>
import { ref, onMounted } from "vue";
import api from "../api";
import { useNotify } from "../composables/useNotify";
import { useLang } from "../composables/useLang";

defineProps({
  role: { type: String, required: true },
});
const { notify, extractError } = useNotify();
const { lang } = useLang();

const grants = ref([]);
const unlockPinInputs = ref({});
const unlockingId = ref(null);

async function loadGrants() {
  try {
    const res = await api.get("/smart-access/grants/");
    grants.value = res.data.results || res.data;
  } catch (err) {
    notify(extractError(err), true);
  }
}

async function mockUnlock(grant) {
  if (unlockingId.value === grant.id) return;
  unlockingId.value = grant.id;
  try {
    const pin = unlockPinInputs.value[grant.id] || grant.pin_code;
    const res = await api.post(`/smart-access/grants/${grant.id}/mock-unlock/`, { pin_code: pin });
    const grantedText = res.data.granted
      ? (lang.value === "en" ? "ALLOWED" : "IMEFUNGULIWA")
      : (lang.value === "en" ? "DENIED" : "IMEKATALIWA");
    notify(
      lang.value === "en"
        ? `Access: ${grantedText} (${res.data.reason || "OK"})`
        : `Ufikiaji: ${grantedText} (${res.data.reason || "OK"})`
    );
  } catch (err) {
    notify(extractError(err), true);
  } finally {
    unlockingId.value = null;
  }
}

onMounted(loadGrants);
defineExpose({ reload: loadGrants });
</script>

<template>
  <section class="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
    <h3 class="text-base font-extrabold text-slate-900">
      {{ lang === "en" ? "Smart Access Grants" : "Ruhusa za Kufungua Mlango / Geti (Smart Access)" }}
    </h3>
    <p class="mt-1 mb-4 text-xs text-slate-500">
      {{
        lang === "en"
          ? "Enter your assigned PIN within the valid time window to test door/gate unlock."
          : "Weka PIN yako ndani ya muda uliotengwa ili kujaribu kufungua mlango au geti kwa njia ya kidijitali."
      }}
    </p>

    <div v-if="!grants.length" class="py-4 text-xs text-slate-500">
      {{ lang === "en" ? "No smart access grants available yet." : "Hakuna ruhusa za Smart Access zilizotolewa bado." }}
    </div>

    <div v-for="g in grants" :key="g.id" class="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 py-3.5 last:border-b-0">
      <div>
        <strong class="text-sm text-slate-900">{{ lang === "en" ? "Device:" : "Kifaa:" }}</strong>
        <span class="text-sm text-slate-700">{{ g.mock_device_id }}</span> ·
        <strong class="text-sm text-slate-900">PIN:</strong>
        <code class="rounded bg-slate-100 px-2 py-0.5 font-mono text-xs text-slate-900">{{ g.pin_code }}</code>
        <div class="mt-1 text-xs text-slate-500">
          {{ lang === "en" ? "Window:" : "Muda halali:" }} {{ g.valid_from }} → {{ g.valid_until }}
        </div>
      </div>

      <div v-if="role === 'TENANT'" class="flex items-center gap-2">
        <input
          v-model="unlockPinInputs[g.id]"
          :placeholder="g.pin_code"
          class="w-36 rounded-xl border border-slate-300 px-2.5 py-1.5 text-xs text-slate-900 focus:border-teal-700 focus:outline-none"
        />
        <button
          type="button"
          :disabled="unlockingId === g.id"
          class="rounded-xl bg-teal-800 px-3.5 py-1.5 text-xs font-bold text-white transition hover:bg-teal-900 disabled:opacity-60 cursor-pointer"
          @click="mockUnlock(g)"
        >
          {{
            unlockingId === g.id
              ? (lang === "en" ? "Checking..." : "Inakagua...")
              : (lang === "en" ? "Mock Unlock" : "Jaribu Kufungua")
          }}
        </button>
      </div>
    </div>
  </section>
</template>