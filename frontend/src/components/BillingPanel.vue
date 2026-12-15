<!-- BillingPanel.vue -->
<script setup>
import { ref, onMounted } from "vue";
import api from "../api";
import { useNotify } from "../composables/useNotify";
import { useLang } from "../composables/useLang";

const props = defineProps({
  role: { type: String, required: true },
});
const { notify, extractError } = useNotify();
const { lang, t } = useLang();

const payments = ref([]);
const agreements = ref([]);
const loadingPay = ref(false);
const verifyingId = ref(null);
const activeReceipt = ref(null);

const payForm = ref({
  agreement: "",
  customer_phone: "255712345678",
  amount_tzs: "",
  due_date: new Date().toISOString().slice(0, 10),
  channel: "TRIVAPESA", // 'TRIVAPESA' | 'MOCK'
});

function statusLabel(status) {
  if (status === "CONFIRMED") return t("statusConfirmed");
  if (status === "FAILED") return t("statusFailed");
  return t("statusPending");
}

async function loadPayments() {
  try {
    const res = await api.get("/billing/payments/");
    payments.value = res.data.results || res.data;
  } catch (err) {
    notify(extractError(err), true);
  }
}

async function loadAgreements() {
  if (props.role !== "TENANT") return;
  try {
    const res = await api.get("/tenancies/agreements/");
    agreements.value = res.data.results || res.data;
    if (!payForm.value.agreement && agreements.value.length) {
      payForm.value.agreement = agreements.value[0].id;
      payForm.value.amount_tzs = agreements.value[0].monthly_rent_tzs;
    }
  } catch {
    // Endapo hakuna mikataba bado, fomu bado itaonekana
  }
}

async function initiatePayment() {
  loadingPay.value = true;
  try {
    if (payForm.value.channel === "TRIVAPESA") {
      const res = await api.post("/billing/trivapesa/collect/", {
        agreement: payForm.value.agreement,
        customer_phone: payForm.value.customer_phone,
        amount_tzs: payForm.value.amount_tzs,
        due_date: payForm.value.due_date,
      });
      await loadPayments();
      notify(
        res.data.message ||
          (lang.value === "en"
            ? "TrivaPesa USSD push sent to phone!"
            : "Ombi la USSD push la TrivaPesa limetumwa kwenye simu!")
      );
    } else {
      await api.post("/billing/payments/mock-initiate/", {
        agreement: payForm.value.agreement,
        amount_tzs: payForm.value.amount_tzs,
        due_date: payForm.value.due_date,
        payment_method: "MOCK_MOBILE_MONEY",
      });
      await loadPayments();
      notify(
        lang.value === "en"
          ? "Sandbox payment initiated (PENDING)."
          : "Malipo ya majaribio yameanzishwa (PENDING)."
      );
    }
  } catch (err) {
    notify(extractError(err), true);
  } finally {
    loadingPay.value = false;
  }
}

async function verifyTrivaPesa(paymentId) {
  if (verifyingId.value === paymentId) return;
  verifyingId.value = paymentId;
  try {
    const res = await api.post(`/billing/trivapesa/payments/${paymentId}/verify/`);
    await loadPayments();
    const providerStatus = res.data.provider_status || "CHECKED";
    const failureReason = res.data.provider_data?.failure?.reason;
    if (failureReason) {
      notify(`TrivaPesa (${providerStatus}): ${failureReason}`, true);
    } else {
      notify(`TrivaPesa Status: ${providerStatus}`);
    }
  } catch (err) {
    notify(extractError(err), true);
  } finally {
    verifyingId.value = null;
  }
}

async function confirmPayment(paymentId) {
  try {
    const res = await api.post(`/billing/payments/${paymentId}/confirm/`);
    activeReceipt.value = res.data.receipt || null;
    await loadPayments();
    const msg =
      lang.value === "en"
        ? `Payment confirmed. Receipt: ${res.data.receipt?.receipt_number || "OK"}`
        : `Malipo yamethibitishwa. Risiti: ${res.data.receipt?.receipt_number || "OK"}`;
    notify(msg);
  } catch (err) {
    notify(extractError(err), true);
  }
}

onMounted(async () => {
  await Promise.all([loadPayments(), loadAgreements()]);
});

defineExpose({ reload: loadPayments });
</script>

<template>
  <section class="space-y-5">
    <!-- TENANT PAYMENT FORM (TRIVAPESA USSD PUSH / MOCK) -->
    <div v-if="role === 'TENANT'" class="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <h3 class="text-base font-bold text-slate-900">{{ t("payTitle") }}</h3>
      <p class="mt-1 mb-3 text-xs text-slate-500">{{ t("payHint") }}</p>

      <form @submit.prevent="initiatePayment" class="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <label class="flex flex-col gap-1 text-xs font-bold text-slate-600 lg:col-span-2">
          {{ t("agreementLabel") }}
          <select v-model="payForm.agreement" required class="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-normal text-slate-900">
            <option value="" disabled>{{ t("selectAgreement") }}</option>
            <option v-for="agr in agreements" :key="agr.id" :value="agr.id">
              {{ agr.property_title || agr.id }} ({{ agr.status }})
            </option>
          </select>
        </label>

        <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
          {{ t("phoneLabel") }}
          <input v-model="payForm.customer_phone" type="text" required placeholder="255712345678" class="rounded-lg border border-slate-300 px-3 py-2 text-sm font-normal text-slate-900" />
        </label>

        <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
          {{ t("amountLabel") }}
          <input v-model="payForm.amount_tzs" type="number" min="100" required class="rounded-lg border border-slate-300 px-3 py-2 text-sm font-normal text-slate-900" />
        </label>

        <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
          {{ t("channelLabel") }}
          <select v-model="payForm.channel" class="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-normal text-slate-900">
            <option value="TRIVAPESA">{{ t("channelTrivapesa") }}</option>
            <option value="MOCK">{{ t("channelMock") }}</option>
          </select>
        </label>

        <button
          type="submit"
          :disabled="loadingPay"
          class="rounded-lg bg-teal-700 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-800 disabled:opacity-60 cursor-pointer sm:col-span-2 lg:col-span-5"
        >
          {{ loadingPay ? t("sendingPayment") : t("sendPayment") }}
        </button>
      </form>
    </div>

    <!-- RECEIPT BANNER -->
    <div v-if="activeReceipt" class="rounded-xl border border-emerald-300 bg-emerald-50 p-4 text-xs text-emerald-950">
      <div class="flex items-center justify-between">
        <strong class="text-sm">{{ t("receiptTitle") }}: {{ activeReceipt.receipt_number }}</strong>
        <button type="button" class="font-bold underline cursor-pointer" @click="activeReceipt = null">{{ t("close") }}</button>
      </div>
      <div class="mt-1">
        {{ lang === "en" ? "Property" : "Nyumba" }}: <strong>{{ activeReceipt.property_title }}</strong> ·
        {{ lang === "en" ? "Amount" : "Kiasi" }}: <strong>TZS {{ Number(activeReceipt.amount_tzs).toLocaleString() }}</strong> ·
        Ref: <strong>{{ activeReceipt.reference_code }}</strong>
      </div>
    </div>

    <!-- PAYMENTS & RECEIPTS LIST -->
    <section class="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <h3 class="mb-3 text-base font-bold text-slate-900">{{ t("paymentsTitle") }}</h3>

      <div v-if="!payments.length" class="py-4 text-xs text-slate-500">
        {{ lang === "en" ? "No payment records yet." : "Hakuna rekodi za malipo bado." }}
      </div>

      <div v-for="pay in payments" :key="pay.id" class="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 py-3 last:border-b-0">
        <div>
          <strong class="text-sm text-slate-900">TZS {{ Number(pay.amount_tzs).toLocaleString() }}</strong> ·
          <span
            class="rounded-full border px-2.5 py-0.5 text-xs font-bold"
            :class="
              pay.status === 'CONFIRMED'
                ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                : pay.status === 'FAILED'
                  ? 'border-red-200 bg-red-50 text-red-800'
                  : 'border-slate-300 bg-slate-100 text-slate-800'
            "
          >
            {{ statusLabel(pay.status) }}
          </span>
          <div class="mt-1 text-xs text-slate-500">
            {{ pay.payment_method || "PAYMENT" }} · Ref: {{ pay.reference_code || pay.reference }} · {{ t("dueLabel") }}: {{ pay.due_date }}
          </div>
          <div v-if="pay.receipt_number || pay.receipt?.receipt_number" class="mt-1 text-xs font-semibold text-emerald-700">
            {{ t("receiptTitle") }}: {{ pay.receipt_number || pay.receipt?.receipt_number }}
          </div>
        </div>

        <div class="flex flex-wrap gap-2">
          <button
            v-if="pay.payment_method === 'TRIVAPESA_MOBILE_MONEY' && pay.status !== 'CONFIRMED'"
            type="button"
            :disabled="verifyingId === pay.id"
            class="rounded-lg border border-teal-700 px-3 py-1.5 text-xs font-semibold text-teal-800 hover:bg-teal-50 disabled:opacity-60 cursor-pointer"
            @click="verifyTrivaPesa(pay.id)"
          >
            {{ verifyingId === pay.id ? (lang === "en" ? "Checking..." : "Inahakiki...") : t("verifyTrivapesa") }}
          </button>

          <button
            v-if="role === 'LANDLORD' && pay.status !== 'CONFIRMED'"
            type="button"
            class="rounded-lg bg-teal-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-800 cursor-pointer"
            @click="confirmPayment(pay.id)"
          >
            {{ t("confirmPayment") }}
          </button>
        </div>
      </div>
    </section>
  </section>
</template>