<!-- TopBar.vue -->
<script setup>
import { useLang } from "../composables/useLang";

defineProps({
  user: { type: Object, default: null },
});
defineEmits(["logout", "open-auth"]);

const { lang, setLang, t } = useLang();

function roleLabel(role) {
  const r = String(role || "").toUpperCase();
  if (lang.value === "en") {
    if (r === "LANDLORD") return "LANDLORD";
    if (r === "ADMIN") return "ADMIN";
    return "TENANT";
  }
  if (r === "LANDLORD") return "MWENYE NYUMBA (LANDLORD)";
  if (r === "ADMIN") return "MSIMAMIZI (ADMIN)";
  return "MPANGAJI (TENANT)";
}
</script>

<template>
  <header class="sticky top-0 z-30 mb-6 border-b border-slate-200/80 bg-white/90 backdrop-blur-md">
    <div class="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3.5 sm:px-6">
      <div class="flex items-center gap-3">
        <div class="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-900 via-teal-800 to-teal-600 text-white shadow-md shadow-teal-900/20">
          <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M3 12l9-8 9 8M5 10v10h14V10M9 20v-6h6v6" />
          </svg>
        </div>
        <div>
          <div class="flex items-center gap-2">
            <h1 class="text-lg font-extrabold tracking-tight text-slate-900 sm:text-xl">{{ t("brandName") }}</h1>
            <span class="hidden rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-amber-800 sm:inline-block">
              {{ t("brandBadge") }}
            </span>
          </div>
          <p class="text-xs text-slate-500">{{ t("brandTagline") }}</p>
        </div>
      </div>

      <div class="flex flex-wrap items-center gap-2.5 sm:gap-3">
        <!-- LANGUAGE SWITCHER (SW / EN) -->
        <div class="inline-flex rounded-xl border border-slate-200 bg-slate-100 p-0.5 text-xs font-extrabold">
          <button
            type="button"
            class="rounded-lg px-2.5 py-1 transition cursor-pointer"
            :class="lang === 'sw' ? 'bg-teal-800 text-white shadow-2xs' : 'text-slate-600 hover:text-slate-900'"
            @click="setLang('sw')"
          >
            SW
          </button>
          <button
            type="button"
            class="rounded-lg px-2.5 py-1 transition cursor-pointer"
            :class="lang === 'en' ? 'bg-teal-800 text-white shadow-2xs' : 'text-slate-600 hover:text-slate-900'"
            @click="setLang('en')"
          >
            EN
          </button>
        </div>

        <template v-if="user">
          <div class="flex items-center gap-2.5 rounded-full border border-slate-200 bg-slate-50 py-1 pl-1.5 pr-3">
            <span class="flex h-7 w-7 items-center justify-center rounded-full bg-teal-800 text-xs font-bold uppercase text-white">
              {{ user.username?.slice(0, 2) }}
            </span>
            <div class="text-left leading-tight">
              <div class="text-xs font-bold text-slate-900">{{ user.username }}</div>
              <div class="text-[10px] font-semibold uppercase tracking-wide text-teal-700">{{ roleLabel(user.role) }}</div>
            </div>
          </div>
          <button
            type="button"
            class="rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 cursor-pointer"
            @click="$emit('logout')"
          >
            {{ t("logout") }}
          </button>
        </template>

        <template v-else>
          <button
            type="button"
            class="rounded-xl bg-gradient-to-r from-emerald-900 to-teal-700 px-4 py-2 text-xs font-semibold text-white shadow-sm transition hover:opacity-95 cursor-pointer"
            @click="$emit('open-auth')"
          >
            {{ lang === "en" ? "Sign In / Sign Up" : "Ingia / Jisajili" }}
          </button>
        </template>
      </div>
    </div>
  </header>
</template>