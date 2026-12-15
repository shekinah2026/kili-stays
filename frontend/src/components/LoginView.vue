<script setup>
import { ref, onMounted } from "vue";
import api from "../api";
import { useAuth } from "../stores/auth";
import { useNotify } from "../composables/useNotify";
import { useLang } from "../composables/useLang";

const emit = defineEmits(["logged-in"]);
const { login, setSessionTokens } = useAuth();
const { notify, extractError } = useNotify();
const { lang } = useLang();

const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID || "";
const googleBtnContainer = ref(null);

const mode = ref("login"); // 'login' | 'signup'
const loading = ref(false);
const selectedGoogleRole = ref("TENANT");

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

function selectRole(role) {
  selectedGoogleRole.value = role;
  signupForm.value.role = role;
}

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

async function handleGoogleCredentialResponse(response) {
  loading.value = true;
  try {
    const chosenRole =
      mode.value === "signup" ? signupForm.value.role : selectedGoogleRole.value;
    const res = await api.post("/auth/google/", {
      credential: response.credential,
      role: chosenRole,
    });
    await setSessionTokens(res.data.access, res.data.refresh);
    notify(
      lang.value === "en"
        ? "Welcome to Kilimanjaro Stays!"
        : "Karibu kwenye Kilimanjaro Stays!"
    );
    emit("logged-in");
  } catch (err) {
    notify(extractError(err), true);
  } finally {
    loading.value = false;
  }
}

function initGoogleButton() {
  if (!GOOGLE_CLIENT_ID || !window.google?.accounts?.id || !googleBtnContainer.value) {
    return;
  }
  window.google.accounts.id.initialize({
    client_id: GOOGLE_CLIENT_ID,
    callback: handleGoogleCredentialResponse,
  });
  window.google.accounts.id.renderButton(googleBtnContainer.value, {
    theme: "outline",
    size: "large",
    width: 360,
    text: "continue_with",
  });
}

onMounted(() => {
  if (!GOOGLE_CLIENT_ID) return;
  if (window.google?.accounts?.id) {
    initGoogleButton();
    return;
  }
  const script = document.createElement("script");
  script.src = "https://accounts.google.com/gsi/client";
  script.async = true;
  script.defer = true;
  script.onload = initGoogleButton;
  document.head.appendChild(script);
});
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
        <div class="mb-5 flex rounded-xl bg-slate-100 p-1">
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

        <!-- CHAGUO LA AINA YA AKAUNTI KWA GOOGLE SIGN-IN -->
        <div class="mb-4 rounded-2xl border border-slate-200 bg-slate-50/80 p-3">
          <p class="mb-2 text-xs font-bold text-slate-700">
            {{
              lang === "en"
                ? "1. Choose your role for Google Sign-In (for new accounts):"
                : "1. Chagua aina ya akaunti kwa Google (kwa akaunti mpya):"
            }}
          </p>
          <div class="grid grid-cols-2 gap-2">
            <button
              type="button"
              class="rounded-xl border px-3 py-2 text-xs font-bold transition cursor-pointer"
              :class="
                selectedGoogleRole === 'TENANT'
                  ? 'border-teal-700 bg-teal-800 text-white shadow-2xs'
                  : 'border-slate-200 bg-white text-slate-700 hover:border-teal-600'
              "
              @click="selectRole('TENANT')"
            >
              {{ lang === "en" ? "Tenant (Mpangaji)" : "Mpangaji (Tenant)" }}
            </button>
            <button
              type="button"
              class="rounded-xl border px-3 py-2 text-xs font-bold transition cursor-pointer"
              :class="
                selectedGoogleRole === 'LANDLORD'
                  ? 'border-teal-700 bg-teal-800 text-white shadow-2xs'
                  : 'border-slate-200 bg-white text-slate-700 hover:border-teal-600'
              "
              @click="selectRole('LANDLORD')"
            >
              {{ lang === "en" ? "Landlord (Mwenye Nyumba)" : "Mwenye Nyumba (Landlord)" }}
            </button>
          </div>
        </div>

        <!-- GOOGLE BUTTON -->
        <div v-if="GOOGLE_CLIENT_ID" ref="googleBtnContainer" class="flex justify-center"></div>
        <button
          v-else
          type="button"
          class="flex w-full items-center justify-center gap-3 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 shadow-2xs transition hover:bg-slate-50 cursor-pointer"
          @click="
            notify(
              lang === 'en'
                ? 'Set VITE_GOOGLE_CLIENT_ID in frontend/.env to enable Google Sign-In.'
                : 'Weka VITE_GOOGLE_CLIENT_ID kwenye frontend/.env ili kuwasha Google Sign-In.'
            )
          "
        >
          <svg class="h-5 w-5" viewBox="0 0 24 24">
            <path fill="#4285F4" d="M23.49 12.27c0-.79-.07-1.54-.19-2.27H12v4.51h6.47c-.29 1.48-1.14 2.73-2.4 3.58v3h3.86c2.26-2.09 3.56-5.17 3.56-8.82z"/>
            <path fill="#34A853" d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.86-3c-1.08.72-2.45 1.16-4.07 1.16-3.13 0-5.78-2.11-6.73-4.96H1.29v3.09C3.26 21.3 7.31 24 12 24z"/>
            <path fill="#FBBC05" d="M5.27 14.29c-.25-.72-.38-1.49-.38-2.29s.14-1.57.38-2.29V6.62H1.29C.47 8.24 0 10.06 0 12s.47 3.76 1.29 5.38l3.98-3.09z"/>
            <path fill="#EA4335" d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.31 0 3.26 2.7 1.29 6.62l3.98 3.09c.95-2.85 3.6-4.96 6.73-4.96z"/>
          </svg>
          <span>{{ lang === "en" ? "Continue with Google" : "Endelea na Google (Continue with Google)" }}</span>
        </button>

        <div class="my-5 flex items-center gap-3 text-xs text-slate-400">
          <div class="h-px flex-1 bg-slate-200"></div>
          <span>{{ lang === "en" ? "OR WITH YOUR CREDENTIALS" : "AU KWA TAARIFA ZAKO" }}</span>
          <div class="h-px flex-1 bg-slate-200"></div>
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
                @change="selectRole(signupForm.role)"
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