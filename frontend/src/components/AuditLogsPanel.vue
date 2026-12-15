<!-- AuditLogsPanel.vue -->
<script setup>
import { ref, onMounted } from "vue";
import api from "../api";
import { useNotify } from "../composables/useNotify";
import { useLang } from "../composables/useLang";

const { notify, extractError } = useNotify();
const { lang } = useLang();
const logs = ref([]);

async function loadLogs() {
  try {
    const res = await api.get("/audit-logs/");
    logs.value = res.data.results || res.data;
  } catch (err) {
    notify(extractError(err), true);
  }
}

onMounted(loadLogs);
defineExpose({ reload: loadLogs });
</script>

<template>
  <section class="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
    <h3 class="mb-3 text-base font-extrabold text-slate-900">
      {{ lang === "en" ? "System Audit Logs" : "Kumbukumbu za Ukaguzi wa Mfumo (Audit Logs)" }}
    </h3>

    <div v-if="!logs.length" class="py-4 text-xs text-slate-500">
      {{ lang === "en" ? "No audit logs recorded yet." : "Hakuna kumbukumbu za ukaguzi zilizorekodiwa bado." }}
    </div>

    <div v-for="log in logs" :key="log.id" class="border-b border-slate-100 py-3 last:border-b-0">
      <strong class="text-sm text-slate-900">{{ log.action }}</strong>
      <span class="text-sm text-slate-600">
        {{ lang === "en" ? "on" : "kwenye" }} {{ log.entity_type }}
      </span>
      ·
      <span
        class="rounded-full border px-2.5 py-0.5 text-xs font-bold"
        :class="
          ['SUCCESS', 'ALLOWED', 'CONFIRMED'].includes(String(log.outcome || '').toUpperCase())
            ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
            : 'border-amber-200 bg-amber-50 text-amber-800'
        "
      >
        {{ log.outcome }}
      </span>
      <div class="mt-1 text-xs text-slate-500">
        {{ lang === "en" ? "Actor" : "Mtumiaji" }}: {{ log.actor_username }} ({{ log.actor_role }}) · {{ log.created_at }}
      </div>
    </div>
  </section>
</template>