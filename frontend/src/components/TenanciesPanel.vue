<!-- TenanciesPanel.vue -->
<script setup>
import { ref, onMounted } from "vue";
import api from "../api";
import { useNotify } from "../composables/useNotify";
import { useLang } from "../composables/useLang";

defineProps({
  role: { type: String, required: true },
});
const emit = defineEmits(["changed"]);
const { notify, extractError } = useNotify();
const { lang } = useLang();

const applications = ref([]);
const agreements = ref([]);
const loading = ref(false);
const decidingId = ref(null);
const signingId = ref(null);

function statusText(status) {
  const s = String(status || "").toUpperCase();
  if (lang.value === "en") {
    if (s === "SUBMITTED") return "SUBMITTED";
    if (s === "APPROVED") return "APPROVED";
    if (s === "REJECTED") return "REJECTED";
    if (s === "ACTIVE") return "ACTIVE";
    if (s === "PENDING_SIGNATURES") return "AWAITING SIGNATURES";
    return s;
  }
  if (s === "SUBMITTED") return "LIMETUMWA (INASUBIRI)";
  if (s === "APPROVED") return "LIMEKUBALIWA";
  if (s === "REJECTED") return "LIMEKATALIWA";
  if (s === "ACTIVE") return "HAI (ACTIVE)";
  if (s === "PENDING_SIGNATURES") return "INASUBIRI SAINI";
  return s;
}

async function loadTenancies() {
  loading.value = true;
  try {
    const [appRes, agrRes] = await Promise.all([
      api.get("/tenancies/applications/"),
      api.get("/tenancies/agreements/"),
    ]);
    applications.value = appRes.data.results || appRes.data || [];
    agreements.value = agrRes.data.results || agrRes.data || [];
  } catch (err) {
    notify(extractError(err), true);
  } finally {
    loading.value = false;
  }
}

async function decideApplication(appId, decision) {
  decidingId.value = appId;
  try {
    await api.post(`/tenancies/applications/${appId}/decision/`, { decision });
    await loadTenancies();
    notify(
      lang.value === "en"
        ? `Application updated: ${decision}.`
        : `Maombi yamefanyiwa uamuzi: ${decision === "APPROVE" ? "YAMEKUBALIWA" : "YAMEKATALIWA"}.`
    );
  } catch (err) {
    notify(extractError(err), true);
  } finally {
    decidingId.value = null;
  }
}

async function signAgreement(agreementId) {
  signingId.value = agreementId;
  try {
    const res = await api.post(`/tenancies/agreements/${agreementId}/sign/`);
    await loadTenancies();
    if (res.data?.status === "ACTIVE") {
      notify(
        lang.value === "en"
          ? "Both parties have signed! Your lease is now ACTIVE — you can proceed to pay rent."
          : "Pande zote zimesaini! Mkataba sasa ni HAI (ACTIVE) — unaweza kuendelea kulipa kodi."
      );
    } else {
      notify(
        lang.value === "en"
          ? "Lease agreement signed successfully! Waiting for the other party to sign."
          : "Mkataba umesainiwa kikamilifu! Inasubiri upande mwingine kusaini."
      );
    }
  } catch (err) {
    notify(extractError(err), true);
  } finally {
    signingId.value = null;
  }
}

function goToPayment() {
  notify(
    lang.value === "en"
      ? "Proceed to pay via TrivaPesa Mobile Money."
      : "Endelea kufanya malipo kwa simu (TrivaPesa)."
  );
  emit("changed", "billing");
}

onMounted(loadTenancies);
defineExpose({ reload: loadTenancies });
</script>

<template>
  <section class="space-y-5">
    <!-- MIKATABA YA UPANGAJI (IMEWEKWA JUU ILI IONEKANE MARA MOJA) -->
    <div class="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 class="text-base font-extrabold text-slate-900">
            {{ lang === "en" ? "Rental Agreements" : "Mikataba ya Upangaji (Rental Agreements)" }}
          </h3>
          <p class="mt-1 text-xs text-slate-500">
            {{
              lang === "en"
                ? "Sign your digital lease agreement and proceed to pay rent via mobile money."
                : "Saini mkataba wako wa kidijitali kisha endelea kulipa kodi kwa simu."
            }}
          </p>
        </div>
        <button
          type="button"
          class="rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-bold text-slate-700 hover:bg-slate-100 cursor-pointer"
          @click="loadTenancies"
        >
          {{ lang === "en" ? "Refresh" : "Onyesha Upya" }}
        </button>
      </div>

      <div v-if="loading && !agreements.length" class="mt-4 text-sm text-slate-500">
        {{ lang === "en" ? "Loading agreements..." : "Inapakia mikataba..." }}
      </div>

      <div
        v-else-if="!agreements.length"
        class="mt-4 rounded-xl border border-dashed border-slate-200 bg-slate-50 p-4 text-xs text-slate-600"
      >
        {{
          lang === "en"
            ? "No rental agreements yet. Once you apply for a property, your digital lease appears right here for signing."
            : "Hakuna mikataba kwa sasa. Mara tu unapotuma maombi ya kupanga nyumba, mkataba wako wa kidijitali utatokea hapa hapa tayari kwa kusaini."
        }}
      </div>

      <div v-else class="mt-3 divide-y divide-slate-100">
        <div
          v-for="agr in agreements"
          :key="agr.id"
          class="flex flex-wrap items-center justify-between gap-4 py-4"
        >
          <div class="space-y-1">
            <div class="flex flex-wrap items-center gap-2">
              <strong class="text-sm text-slate-900">
                {{ agr.property_title || (lang === "en" ? `Agreement #${agr.id}` : `Mkataba #${agr.id}`) }}
              </strong>
              <span
                class="rounded-full border px-2.5 py-0.5 text-xs font-bold"
                :class="
                  agr.status === 'ACTIVE'
                    ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                    : 'border-amber-200 bg-amber-50 text-amber-800'
                "
              >
                {{ statusText(agr.status) }}
              </span>
            </div>

            <div class="text-xs text-slate-500">
              {{ agr.start_date }} → {{ agr.end_date }} ·
              {{ lang === "en" ? "Rent:" : "Kodi:" }}
              <strong class="text-slate-800">TZS {{ Number(agr.monthly_rent_tzs).toLocaleString() }}</strong>
            </div>

            <div class="flex flex-wrap gap-3 pt-0.5 text-[11px] font-semibold">
              <span :class="agr.tenant_signed_at ? 'text-emerald-700' : 'text-amber-700'">
                {{
                  agr.tenant_signed_at
                    ? (lang === "en" ? "✓ Tenant Signed" : "✓ Mpangaji Amesaini")
                    : (lang === "en" ? "• Awaiting Tenant Signature" : "• Inasubiri Saini ya Mpangaji")
                }}
              </span>
              <span :class="agr.landlord_signed_at ? 'text-emerald-700' : 'text-amber-700'">
                {{
                  agr.landlord_signed_at
                    ? (lang === "en" ? "✓ Landlord Signed" : "✓ Mwenye Nyumba Amesaini")
                    : (lang === "en" ? "• Awaiting Landlord Signature" : "• Inasubiri Saini ya Mwenye Nyumba")
                }}
              </span>
            </div>
          </div>

          <div class="flex flex-wrap items-center gap-2">
            <button
              v-if="(role === 'TENANT' && !agr.tenant_signed_at) || (role === 'LANDLORD' && !agr.landlord_signed_at)"
              type="button"
              :disabled="signingId === agr.id"
              class="rounded-xl bg-teal-700 px-4 py-2 text-xs font-bold text-white shadow-2xs transition hover:bg-teal-800 disabled:opacity-60 cursor-pointer"
              @click="signAgreement(agr.id)"
            >
              {{
                signingId === agr.id
                  ? (lang === "en" ? "Signing..." : "Inasaini...")
                  : (lang === "en" ? "Sign Agreement" : "Saini Mkataba")
              }}
            </button>

            <button
              v-if="role === 'TENANT' && agr.status === 'ACTIVE'"
              type="button"
              class="rounded-xl bg-emerald-800 px-4 py-2 text-xs font-bold text-white shadow-2xs transition hover:bg-emerald-900 cursor-pointer"
              @click="goToPayment"
            >
              {{ lang === "en" ? "Pay Rent (TrivaPesa)" : "Lipa Kodi (TrivaPesa)" }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- MAOMBI YA UPANGAJI -->
    <div class="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <h3 class="text-base font-extrabold text-slate-900">
        {{ lang === "en" ? "Rental Applications" : "Maombi ya Upangaji (Rental Applications)" }}
      </h3>
      <p class="mt-1 mb-4 text-xs text-slate-500">
        {{
          lang === "en"
            ? "Track your submitted rental requests and approvals."
            : "Fuatilia historia ya maombi ya nyumba yaliyotumwa."
        }}
      </p>

      <div v-if="loading && !applications.length" class="text-sm text-slate-500">
        {{ lang === "en" ? "Loading applications..." : "Inapakia maombi..." }}
      </div>
      <div v-else-if="!applications.length" class="text-sm text-slate-500">
        {{ lang === "en" ? "No rental applications at the moment." : "Hakuna maombi kwa sasa." }}
      </div>

      <div
        v-for="app in applications"
        :key="app.id"
        class="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 py-3.5 last:border-b-0"
      >
        <div>
          <strong class="text-sm text-slate-900">
            {{ lang === "en" ? "Property:" : "Nyumba:" }}
          </strong>
          <span class="text-sm font-semibold text-slate-800">{{ app.property_title || app.property }}</span> ·
          <span
            class="rounded-full border px-2.5 py-0.5 text-xs font-bold"
            :class="
              app.status === 'APPROVED'
                ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                : app.status === 'REJECTED'
                  ? 'border-red-200 bg-red-50 text-red-800'
                  : 'border-amber-200 bg-amber-50 text-amber-800'
            "
          >
            {{ statusText(app.status) }}
          </span>
          <div class="mt-1 text-xs text-slate-500">
            {{ lang === "en" ? "Move-in Date:" : "Tarehe ya Kuhamia:" }} <strong>{{ app.intended_move_in }}</strong> ·
            {{ lang === "en" ? "Months:" : "Miezi:" }} <strong>{{ app.proposed_months }}</strong>
          </div>
          <div v-if="app.move_in_notes" class="mt-0.5 text-xs text-slate-500">
            {{ app.move_in_notes }}
          </div>
        </div>

        <div v-if="role === 'LANDLORD' && app.status === 'SUBMITTED'" class="flex gap-2">
          <button
            type="button"
            :disabled="decidingId === app.id"
            class="rounded-xl bg-teal-700 px-3.5 py-1.5 text-xs font-bold text-white hover:bg-teal-800 disabled:opacity-60 cursor-pointer"
            @click="decideApplication(app.id, 'APPROVE')"
          >
            {{ lang === "en" ? "Approve" : "Kubali (Approve)" }}
          </button>
          <button
            type="button"
            :disabled="decidingId === app.id"
            class="rounded-xl bg-red-700 px-3.5 py-1.5 text-xs font-bold text-white hover:bg-red-800 disabled:opacity-60 cursor-pointer"
            @click="decideApplication(app.id, 'REJECT')"
          >
            {{ lang === "en" ? "Reject" : "Kataa (Reject)" }}
          </button>
        </div>
      </div>
    </div>
  </section>
</template>
