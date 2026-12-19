<script setup>
import { ref } from "vue";
import api from "../api";
import { useAuth } from "../stores/auth";
import { useNotify } from "../composables/useNotify";
import { useLang } from "../composables/useLang";

const emit = defineEmits(["logged-in"]);
const { login } = useAuth();
const { notify, extractError } = useNotify();
const { lang } = useLang();

const mode = ref("login"); // 'login' | 'signup'
const loading = ref(false);

const loginForm = ref({
  username: "",
  password: "",
});

const signupForm = ref({
  username: "",
  email: "",
  phone_number: "",
  nida_or_id_number: "",
  role: "TENANT",
  password: "",
});

async function submitLogin() {
  loading.value = true;
  try {
    await login(loginForm.value.username, loginForm.value.password);
    notify(
      lang.value === "en"
        ? "Welcome back to Kilimanjaro Stays!"
        : "Karibu tena kwenye Kilimanjaro Stays!"
    );
    emit("logged-in");
  } catch (err) {
    notify(extractError(err), true);
  } finally {
    loading.value = false;
  }
}

async function submitSignup() {
  loading.value = true;
  try {
    await api.post("/auth/register/", signupForm.value);
    await login(signupForm.value.username, signupForm.value.password);
    notify(
      lang.value === "en"
        ? "Account created and signed in!"
        : "Akaunti imeundwa na umeingia kwa mafanikio!"
    );
    emit("logged-in");
  } catch (err) {
    notify(extractError(err), true);
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <section class="mx-auto my-6 max-w-5xl overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-xl shadow-slate-900/5">
    <div class="grid grid-cols-1 lg:grid-cols-12">
      <!-- UPANDE WA KUSHOTO: BRAND SHOWCASE -->
      <div class="relative flex flex-col justify-between bg-gradient-to-br from-emerald-950 via-teal-900 to-teal-800 p-8 text-white lg:col-span-5 lg:p-10">
        <div>
          <span class="inline-flex items-center gap-1.5 rounded-full bg-white/10 px-3 py-1 text-xs font-semibold text-amber-300 backdrop-blur-xs">
            ★ {{ lang === "en" ? "Tanzania's Modern PropTech Platform" : "Jukwaa la Kisasa la Makazi Tanzania" }}
          </span>
          <h2 class="mt-5 text-2xl font-extrabold leading-snug sm:text-3xl">
            {{
              lang === "en"
                ? "Rent, Manage & Own Homes Digitally."
                : "Panga, Simamia na Miliki Makazi Kidijitali."
            }}
          </h2>
          <p class="mt-3 text-sm leading-relaxed text-teal-100/90">
            {{
              lang === "en"
                ? "No middlemen. Inspect verified photos of homes and rooms, sign digital leases online, and pay transparently and safely."
                : "Hakuna madalali wa kati. Kagua picha halisi za nyumba na vyumba vyake, saini mkataba mtandaoni na lipa kwa uwazi na usalama."
            }}
          </p>
        </div>

        <div class="mt-8 space-y-3 border-t border-white/15 pt-6 text-xs text-teal-100">
          <div class="flex items-center gap-2.5">
            <span class="flex h-6 w-6 items-center justify-center rounded-full bg-amber-400/20 font-bold text-amber-300">✓</span>
            <span>{{ lang === "en" ? "Admin-Verified Properties" : "Nyumba zilizohakikiwa na Admin (Verified Listings)" }}</span>
          </div>
          <div class="flex items-center gap-2.5">
            <span class="flex h-6 w-6 items-center justify-center rounded-full bg-amber-400/20 font-bold text-amber-300">✓</span>
            <span>{{ lang === "en" ? "Real Room Photos & Clear Monthly Rent" : "Picha halisi za vyumba na bei wazi za kodi" }}</span>
          </div>
          <div class="flex items-center gap-2.5">
            <span class="flex h-6 w-6 items-center justify-center rounded-full bg-amber-400/20 font-bold text-amber-300">✓</span>
            <span>{{ lang === "en" ? "Digital Leases & Instant Receipts" : "Mikataba ya kisheria & Risiti za papo hapo" }}</span>
          </div>
        </div>
      </div>

      <!-- UPANDE WA KULIA: LOGIN & SIGN UP -->
      <div class="p-6 sm:p-10 lg:col-span-7">
        <div class="mb-6 flex rounded-xl bg-slate-100 p-1">
          <button
            type="button"
            class="flex-1 rounded-lg py-2 text-sm font-bold transition cursor-pointer"
            :class="mode === 'login' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600 hover:text-slate-900'"
            @click="mode = 'login'"
          >
            {{ lang === "en" ? "Sign In (Login)" : "Ingia (Login)" }}
          </button>
          <button
            type="button"
            class="flex-1 rounded-lg py-2 text-sm font-bold transition cursor-pointer"
            :class="mode === 'signup' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600 hover:text-slate-900'"
            @click="mode = 'signup'"
          >
            {{ lang === "en" ? "Create Account (Sign Up)" : "Jisajili (Sign Up)" }}
          </button>
        </div>

        <!-- FOMU YA LOGIN -->
        <form v-if="mode === 'login'" @submit.prevent="submitLogin" class="space-y-4">
          <label class="flex flex-col gap-1.5 text-xs font-bold uppercase tracking-wide text-slate-600">
            {{ lang === "en" ? "Username or Email" : "Username au Email" }}
            <input
              v-model="loginForm.username"
              type="text"
              required
              :placeholder="lang === 'en' ? 'Enter your username' : 'Weka username yako'"
              class="rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm font-normal text-slate-900 focus:border-teal-700 focus:outline-none"
            />
          </label>
          <label class="flex flex-col gap-1.5 text-xs font-bold uppercase tracking-wide text-slate-600">
            {{ lang === "en" ? "Password" : "Nenosiri (Password)" }}
            <input
              v-model="loginForm.password"
              type="password"
              required
              placeholder="••••••••"
              class="rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm font-normal text-slate-900 focus:border-teal-700 focus:outline-none"
            />
          </label>
          <button
            type="submit"
            :disabled="loading"
            class="w-full rounded-xl bg-gradient-to-r from-emerald-900 to-teal-700 px-4 py-3 text-sm font-bold text-white shadow-md shadow-teal-900/15 transition hover:opacity-95 disabled:opacity-60 cursor-pointer"
          >
            {{
              loading
                ? lang === "en"
                  ? "Signing in..."
                  : "Inaingia..."
                : lang === "en"
                  ? "Sign In to Account"
                  : "Ingia Kwenye Akaunti"
            }}
          </button>
        </form>

        <!-- FOMU YA SIGN UP -->
        <form v-else @submit.prevent="submitSignup" class="space-y-3.5">
          <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
              {{ lang === "en" ? "Account Type" : "Aina ya Akaunti" }}
              <select
                v-model="signupForm.role"
                class="rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm font-normal text-slate-900 focus:border-teal-700 focus:outline-none"
              >
                <option value="TENANT">{{ lang === "en" ? "Tenant (Mpangaji)" : "Mpangaji (Tenant)" }}</option>
                <option value="LANDLORD">{{ lang === "en" ? "Landlord (Mwenye Nyumba)" : "Mwenye Nyumba (Landlord)" }}</option>
              </select>
            </label>
            <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
              Username
              <input v-model="signupForm.username" type="text" required :placeholder="lang === 'en' ? 'e.g. juma_dodoma' : 'mfano: juma_dodoma'" class="rounded-xl border border-slate-300 px-3 py-2.5 text-sm font-normal text-slate-900 focus:border-teal-700 focus:outline-none" />
            </label>
            <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
              Email
              <input v-model="signupForm.email" type="email" required placeholder="juma@example.com" class="rounded-xl border border-slate-300 px-3 py-2.5 text-sm font-normal text-slate-900 focus:border-teal-700 focus:outline-none" />
            </label>
            <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
              {{ lang === "en" ? "Phone Number" : "Namba ya Simu" }}
              <input v-model="signupForm.phone_number" type="text" required placeholder="255712345678" class="rounded-xl border border-slate-300 px-3 py-2.5 text-sm font-normal text-slate-900 focus:border-teal-700 focus:outline-none" />
            </label>
            <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
              {{ lang === "en" ? "NIDA / National ID" : "NIDA / Kitambulisho" }}
              <input v-model="signupForm.nida_or_id_number" type="text" placeholder="19900101-00001-00001-00" class="rounded-xl border border-slate-300 px-3 py-2.5 text-sm font-normal text-slate-900 focus:border-teal-700 focus:outline-none" />
            </label>
            <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
              {{ lang === "en" ? "Password" : "Nenosiri (Password)" }}
              <input v-model="signupForm.password" type="password" required :placeholder="lang === 'en' ? 'At least 8 characters' : 'Angalau herufi 8'" class="rounded-xl border border-slate-300 px-3 py-2.5 text-sm font-normal text-slate-900 focus:border-teal-700 focus:outline-none" />
            </label>
          </div>
          <button
            type="submit"
            :disabled="loading"
            class="w-full rounded-xl bg-gradient-to-r from-emerald-900 to-teal-700 px-4 py-3 text-sm font-bold text-white shadow-md shadow-teal-900/15 transition hover:opacity-95 disabled:opacity-60 cursor-pointer"
          >
            {{
              loading
                ? lang === "en"
                  ? "Creating Account..."
                  : "Inatengeneza Akaunti..."
                : lang === "en"
                  ? "Complete Registration"
                  : "Kamilisha Usajili"
            }}
          </button>
        </form>
      </div>
    </div>
  </section>
</template>
