<script setup>
import { ref, computed, onMounted, watch } from "vue";
import api from "../api";
import { useNotify } from "../composables/useNotify";
import { useLang } from "../composables/useLang";

const props = defineProps({
  role: { type: String, required: true },
});
const emit = defineEmits(["changed"]);
const { notify, extractError } = useNotify();
const { lang } = useLang();

const BACKEND_ORIGIN = (
  import.meta.env.VITE_API_BASE_URL || "https://stays.kilimanjaroride.site/api"
).replace(/\/api\/?$/, "");

const properties = ref([]);
const loading = ref(false);
const submittingApp = ref(false);
const savingProperty = ref(false);
const uploadingPhotos = ref(false);
const selectedProperty = ref(null);
const activeGalleryIndex = ref(0);

// Toggle drawers for Landlord
const showCreateForm = ref(false);
const showUploadForm = ref(false);

// Search & Filter state (Tenants / Guests / Admin)
const filters = ref({
  search: "",
  city: "",
  property_type: "",
  max_rent: "",
  bedrooms: "",
});

// Landlord Create Property form (all details + photos in one flow)
const newProp = ref({
  title: "",
  property_type: "APARTMENT",
  city: "Dodoma",
  district: "",
  ward_or_street: "",
  bedrooms: 2,
  bathrooms: 2,
  monthly_rent_tzs: 350000,
  min_advance_months: 3,
  security_deposit_tzs: 100000,
  ownership_doc_ref: "",
  description: "",
  rental_terms: "",
});
const newPropRoomLabel = ref("EXTERIOR");
const newPropFiles = ref([]);
const newPropIsCover = ref(true);

// Landlord Multi-Room Photo Upload state (for existing properties)
const uploadForm = ref({
  propertyId: "",
  room_label: "EXTERIOR",
  is_cover: true,
  files: [],
});

// Tenant Application form inside Modal
const appForm = ref({
  intended_move_in: "2026-12-20",
  proposed_months: 6,
  move_in_notes: "Nipo tayari kuanza taratibu za mkataba na malipo.",
});

const roomOptions = [
  { value: "EXTERIOR", labelSw: "Nje / Muonekano wa Nyumba", labelEn: "Exterior / Building View" },
  { value: "LIVING_ROOM", labelSw: "Sebule", labelEn: "Living Room" },
  { value: "MASTER_BEDROOM", labelSw: "Master Bedroom", labelEn: "Master Bedroom" },
  { value: "BEDROOM", labelSw: "Chumba cha Kulala", labelEn: "Bedroom" },
  { value: "KITCHEN", labelSw: "Jiko", labelEn: "Kitchen" },
  { value: "BATHROOM", labelSw: "Bafu / Choo", labelEn: "Bathroom / Toilet" },
  { value: "OTHER", labelSw: "Sehemu Nyingine", labelEn: "Other Area" },
];

function roomLabelText(opt) {
  return lang.value === "en" ? opt.labelEn : opt.labelSw;
}

function mediaUrl(path) {
  if (!path) return "";
  if (path.startsWith("http")) return path;
  return `${BACKEND_ORIGIN}${path.startsWith("/") ? "" : "/"}${path}`;
}

function getCoverMedia(prop) {
  if (!prop?.media?.length) return null;
  return prop.media.find((m) => m.is_cover) || prop.media[0];
}

function formatTzs(amount) {
  return `TZS ${Number(amount || 0).toLocaleString()}`;
}

function initialPackageTzs(prop) {
  const rent = Number(prop.monthly_rent_tzs || 0);
  const months = Number(prop.min_advance_months || 1);
  const deposit = Number(prop.security_deposit_tzs || 0);
  return rent * months + deposit;
}

const kpis = computed(() => {
  const list = properties.value;
  const published = list.filter((p) => ["PUBLISHED", "AVAILABLE"].includes(p.status)).length;
  const pending = list.filter((p) => p.status === "PENDING_REVIEW").length;
  const verified = list.filter((p) => p.is_ownership_verified).length;
  const totalPhotos = list.reduce((acc, p) => acc + (p.media?.length || 0), 0);
  return { total: list.length, published, pending, verified, totalPhotos };
});

function clearFilters() {
  filters.value = {
    search: "",
    city: "",
    property_type: "",
    max_rent: "",
    bedrooms: "",
  };
  loadProperties();
}

async function loadProperties() {
  loading.value = true;
  try {
    const params = {};
    if (props.role === "LANDLORD") params.mine = "true";
    if (props.role !== "LANDLORD") {
      if (filters.value.search.trim()) params.search = filters.value.search.trim();
      if (filters.value.city.trim()) params.city = filters.value.city.trim();
      if (filters.value.property_type) params.property_type = filters.value.property_type;
      if (filters.value.max_rent) params.max_rent = filters.value.max_rent;
      if (filters.value.bedrooms) params.bedrooms = filters.value.bedrooms;
    }

    const res = await api.get("/properties/", { params });
    properties.value = res.data.results || res.data || [];
    if (properties.value.length && !properties.value.some((p) => p.id === uploadForm.value.propertyId)) {
      uploadForm.value.propertyId = properties.value[0].id;
    }
  } catch (err) {
    notify(extractError(err), true);
  } finally {
    loading.value = false;
  }
}

function onNewPropFilesSelected(event) {
  newPropFiles.value = Array.from(event.target.files || []);
}

async function createProperty() {
  if (props.role === "GUEST") {
    emit("changed", { requireAuth: true, action: { type: "tab", tab: "properties" } });
    return;
  }
  savingProperty.value = true;
  try {
    const res = await api.post("/properties/", newProp.value);
    const createdId = res.data.id;
    uploadForm.value.propertyId = createdId;

    if (newPropFiles.value.length > 0) {
      const fd = new FormData();
      for (const f of newPropFiles.value) {
        fd.append("files", f);
      }
      fd.append("room_label", newPropRoomLabel.value);
      fd.append("media_type", "IMAGE");
      fd.append("is_cover", newPropIsCover.value ? "true" : "false");

      await api.post(`/properties/${createdId}/media/`, fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
    }

    newProp.value.title = "";
    newProp.value.district = "";
    newProp.value.ward_or_street = "";
    newProp.value.ownership_doc_ref = "";
    newProp.value.description = "";
    newProp.value.rental_terms = "";
    newPropFiles.value = [];
    newPropRoomLabel.value = "EXTERIOR";
    newPropIsCover.value = true;
    showCreateForm.value = false;

    await loadProperties();
    notify(
      lang.value === "en"
        ? "Property and photos saved! Ready to submit for Admin review."
        : "Nyumba na picha zimehifadhiwa! Tayari kutumwa kwa Admin."
    );
  } catch (err) {
    notify(extractError(err), true);
  } finally {
    savingProperty.value = false;
  }
}

function onFilesSelected(event) {
  uploadForm.value.files = Array.from(event.target.files || []);
}

async function uploadRoomPhotos() {
  if (props.role === "GUEST") {
    emit("changed", { requireAuth: true, action: { type: "tab", tab: "properties" } });
    return;
  }
  if (!uploadForm.value.propertyId || !uploadForm.value.files.length) {
    notify(
      lang.value === "en"
        ? "Select a property and at least one photo before uploading."
        : "Chagua nyumba na picha angalau moja kabla ya kupakia.",
      true
    );
    return;
  }

  const fd = new FormData();
  for (const f of uploadForm.value.files) {
    fd.append("files", f);
  }
  fd.append("room_label", uploadForm.value.room_label);
  fd.append("media_type", "IMAGE");
  fd.append("is_cover", uploadForm.value.is_cover ? "true" : "false");

  uploadingPhotos.value = true;
  try {
    await api.post(`/properties/${uploadForm.value.propertyId}/media/`, fd, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    uploadForm.value.files = [];
    await loadProperties();
    notify(
      lang.value === "en"
        ? "Room and property photos uploaded successfully!"
        : "Picha za nyumba/chumba zimepakiwa kikamilifu!"
    );
  } catch (err) {
    notify(extractError(err), true);
  } finally {
    uploadingPhotos.value = false;
  }
}

async function submitForReview(propId) {
  try {
    await api.post(`/properties/${propId}/submit-review/`);
    await loadProperties();
    notify(
      lang.value === "en"
        ? "Property submitted to Admin for verification and publishing."
        : "Nyumba imetumwa kwa Admin ili ihakikiwe na kuchapishwa."
    );
  } catch (err) {
    notify(extractError(err), true);
  }
}

async function adminDecision(propId, decision) {
  try {
    await api.post(`/properties/${propId}/admin-decision/`, { decision });
    await loadProperties();
    notify(
      lang.value === "en"
        ? `Admin decision saved: ${decision}.`
        : `Uamuzi wa Admin umehifadhiwa: ${decision}.`
    );
  } catch (err) {
    notify(extractError(err), true);
  }
}

function openPropertyModal(prop) {
  selectedProperty.value = prop;
  activeGalleryIndex.value = 0;
  appForm.value.proposed_months = prop.min_advance_months || 3;
}

function promptSignInForApplication(prop) {
  const propId = prop?.id;
  selectedProperty.value = null;
  emit("changed", {
    requireAuth: true,
    action: { type: "open-apply", propertyId: propId },
  });
}

async function applyToRent(propId) {
  if (props.role === "GUEST") {
    promptSignInForApplication({ id: propId });
    return;
  }
  submittingApp.value = true;
  try {
    await api.post("/tenancies/applications/", {
      property: propId,
      intended_move_in: appForm.value.intended_move_in,
      proposed_months: Number(appForm.value.proposed_months),
      move_in_notes: appForm.value.move_in_notes,
    });
    selectedProperty.value = null;
    notify(
      lang.value === "en"
        ? "Your rental application has been submitted! Check Applications & Leases."
        : "Maombi yako ya kupanga yamewasilishwa! Angalia tab ya Maombi & Mikataba."
    );
    emit("changed", "tenancies");
  } catch (err) {
    notify(extractError(err), true);
  } finally {
    submittingApp.value = false;
  }
}

watch(
  () => props.role,
  () => {
    if (props.role !== "LANDLORD") {
      showCreateForm.value = false;
      showUploadForm.value = false;
    }
    loadProperties();
  }
);

onMounted(loadProperties);
defineExpose({ reload: loadProperties });
</script>

<template>
  <section class="space-y-6">
    <!-- HERO & INSTANT SEARCH -->
    <div class="rounded-3xl bg-gradient-to-br from-emerald-950 via-teal-900 to-teal-800 p-6 text-white shadow-xl shadow-teal-950/10 sm:p-8">
      <div class="flex flex-col justify-between gap-4 lg:flex-row lg:items-end">
        <div>
          <span class="inline-flex items-center gap-1.5 rounded-full bg-white/10 px-3 py-1 text-xs font-semibold text-amber-300">
            ★ {{ lang === "en" ? "Kilimanjaro Stays · Verified Homes" : "Kilimanjaro Stays · Makazi Yaliyohakikiwa" }}
          </span>
          <h2 class="mt-3 text-2xl font-extrabold tracking-tight sm:text-3xl">
            {{
              lang === "en"
                ? "Find a Home or Room with Clear Rent & Real Photos"
                : "Chagua Nyumba au Chumba Chenye Picha Halisi & Bei Wazi"
            }}
          </h2>
          <p class="mt-1.5 max-w-2xl text-sm text-teal-100/90">
            {{
              lang === "en"
                ? "Browse exterior, living room, bedrooms, kitchen, and bath before applying directly without brokers."
                : "Kagua muonekano wa nje, sebule, vyumba vya kulala, jiko na bafu kabla ya kuomba kupanga moja kwa moja bila madalali."
            }}
          </p>
        </div>

        <!-- QUICK LANDLORD ACTION BUTTONS -->
        <div v-if="role === 'LANDLORD'" class="flex flex-wrap gap-2.5">
          <button
            type="button"
            class="rounded-xl bg-amber-400 px-4 py-2.5 text-xs font-extrabold text-slate-950 shadow-sm transition hover:bg-amber-300 cursor-pointer"
            @click="showCreateForm = !showCreateForm"
          >
            {{
              showCreateForm
                ? (lang === "en" ? "Hide Add Property" : "Ficha Fomu ya Nyumba")
                : (lang === "en" ? "+ Add Property & Photos" : "+ Sajili Nyumba & Picha")
            }}
          </button>
          <button
            type="button"
            class="rounded-xl border border-white/25 bg-white/10 px-4 py-2.5 text-xs font-bold text-white backdrop-blur-2xs transition hover:bg-white/20 cursor-pointer"
            @click="showUploadForm = !showUploadForm"
          >
            {{
              showUploadForm
                ? (lang === "en" ? "Hide Extra Photos" : "Ficha Picha za Ziada")
                : (lang === "en" ? "Add More Room Photos" : "Ongeza Picha za Vyumba")
            }}
          </button>
        </div>
      </div>

      <!-- SEARCH & FILTER BAR (HIDDEN FOR LANDLORD) -->
      <form
        v-if="role !== 'LANDLORD'"
        @submit.prevent="loadProperties"
        class="mt-6 grid grid-cols-1 gap-3 rounded-2xl bg-white p-3.5 text-slate-800 shadow-lg sm:grid-cols-2 lg:grid-cols-6"
      >
        <input
          v-model="filters.search"
          type="text"
          :placeholder="lang === 'en' ? 'Street, ward or property name...' : 'Mtaa, kata au jina la nyumba...'"
          class="rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-teal-700 focus:outline-none lg:col-span-2"
        />
        <input
          v-model="filters.city"
          type="text"
          :placeholder="lang === 'en' ? 'City (e.g. Dodoma, Arusha)' : 'Mji (mf. Dodoma, Arusha)'"
          class="rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-teal-700 focus:outline-none"
        />
        <select
          v-model="filters.property_type"
          class="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm focus:border-teal-700 focus:outline-none"
        >
          <option value="">{{ lang === "en" ? "All Types" : "Aina Zote" }}</option>
          <option value="APARTMENT">Apartment</option>
          <option value="STANDALONE">Standalone House</option>
          <option value="ROOM">Single / Master Room</option>
          <option value="COMMERCIAL">Commercial Space</option>
        </select>
        <input
          v-model="filters.max_rent"
          type="number"
          min="0"
          :placeholder="lang === 'en' ? 'Max rent / month (TZS)' : 'Bei ya juu / mwezi (TZS)'"
          class="rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-teal-700 focus:outline-none"
        />
        <button
          type="submit"
          class="rounded-xl bg-gradient-to-r from-emerald-900 to-teal-700 px-4 py-2 text-sm font-bold text-white shadow-sm transition hover:opacity-95 cursor-pointer"
        >
          {{ lang === "en" ? "Search Homes" : "Tafuta Nyumba" }}
        </button>
      </form>
    </div>

    <!-- 4 KPI SUMMARY CARDS -->
    <div class="grid grid-cols-2 gap-4 lg:grid-cols-4">
      <div class="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs">
        <div class="text-xs font-semibold text-slate-500">
          {{ lang === "en" ? "Listed Properties" : "Nyumba Zilizoorodheshwa" }}
        </div>
        <div class="mt-1 text-2xl font-extrabold text-slate-900">{{ kpis.total }}</div>
      </div>
      <div class="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs">
        <div class="text-xs font-semibold text-slate-500">
          {{ lang === "en" ? "Published (Live)" : "Zilizochapishwa (Live)" }}
        </div>
        <div class="mt-1 text-2xl font-extrabold text-emerald-700">{{ kpis.published }}</div>
      </div>
      <div class="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs">
        <div class="text-xs font-semibold text-slate-500">
          {{ lang === "en" ? "Verified" : "Zilizohakikiwa (Verified)" }}
        </div>
        <div class="mt-1 text-2xl font-extrabold text-amber-600">{{ kpis.verified }}</div>
      </div>
      <div class="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs">
        <div class="text-xs font-semibold text-slate-500">
          {{ lang === "en" ? "Total Room Photos" : "Jumla ya Picha za Vyumba" }}
        </div>
        <div class="mt-1 text-2xl font-extrabold text-teal-800">{{ kpis.totalPhotos }}</div>
      </div>
    </div>

    <!-- COLLAPSIBLE LANDLORD PANELS -->
    <div v-if="role === 'LANDLORD' && (showCreateForm || showUploadForm)" class="grid grid-cols-1 gap-6 xl:grid-cols-12">
      <!-- 1. COMBINED REGISTER PROPERTY + PHOTOS FORM -->
      <div
        v-if="showCreateForm"
        class="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
        :class="showUploadForm ? 'xl:col-span-7' : 'xl:col-span-12'"
      >
        <div class="mb-4 flex items-center justify-between">
          <h3 class="text-base font-extrabold text-slate-900">
            {{ lang === "en" ? "Register Property, Rent Terms & Photos" : "Sajili Nyumba, Masharti ya Kodi & Picha (Fomu Moja)" }}
          </h3>
          <button type="button" class="text-xs font-bold text-slate-400 hover:text-slate-700 cursor-pointer" @click="showCreateForm = false">
            ✕
          </button>
        </div>
        <form @submit.prevent="createProperty" class="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
          <label class="flex flex-col gap-1 text-xs font-bold text-slate-600 sm:col-span-2">
            {{ lang === "en" ? "Property / Listing Title" : "Jina la Nyumba / Tangazo" }}
            <input v-model="newProp.title" type="text" required placeholder="mf. Apartment 2BR Kisasa - Karibu na Barabara" class="rounded-xl border border-slate-300 px-3 py-2 text-sm font-normal text-slate-900" />
          </label>
          <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
            {{ lang === "en" ? "Property Type" : "Aina ya Makazi" }}
            <select v-model="newProp.property_type" class="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-normal text-slate-900">
              <option value="APARTMENT">Apartment</option>
              <option value="STANDALONE">Standalone House</option>
              <option value="ROOM">Single / Master Room</option>
              <option value="COMMERCIAL">Commercial Space</option>
            </select>
          </label>
          <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
            {{ lang === "en" ? "Region / City" : "Mkoa / Mji" }}
            <input v-model="newProp.city" type="text" required class="rounded-xl border border-slate-300 px-3 py-2 text-sm font-normal text-slate-900" />
          </label>
          <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
            {{ lang === "en" ? "District" : "Wilaya" }}
            <input v-model="newProp.district" type="text" required placeholder="mf. Dodoma Mjini" class="rounded-xl border border-slate-300 px-3 py-2 text-sm font-normal text-slate-900" />
          </label>
          <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
            {{ lang === "en" ? "Ward / Street" : "Kata / Mtaa" }}
            <input v-model="newProp.ward_or_street" type="text" required placeholder="mf. Kisasa B" class="rounded-xl border border-slate-300 px-3 py-2 text-sm font-normal text-slate-900" />
          </label>
          <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
            {{ lang === "en" ? "Monthly Rent (TZS)" : "Kodi ya Mwezi / Chumba (TZS)" }}
            <input v-model="newProp.monthly_rent_tzs" type="number" min="1000" required class="rounded-xl border border-slate-300 px-3 py-2 text-sm font-normal text-slate-900" />
          </label>
          <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
            {{ lang === "en" ? "Minimum Advance Months" : "Miezi ya Kodi ya Awali" }}
            <input v-model="newProp.min_advance_months" type="number" min="1" max="24" required class="rounded-xl border border-slate-300 px-3 py-2 text-sm font-normal text-slate-900" />
          </label>
          <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
            {{ lang === "en" ? "Security Deposit (TZS)" : "Amana ya Uharibifu / Deposit (TZS)" }}
            <input v-model="newProp.security_deposit_tzs" type="number" min="0" class="rounded-xl border border-slate-300 px-3 py-2 text-sm font-normal text-slate-900" />
          </label>
          <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
            {{ lang === "en" ? "Ownership Doc Ref (Optional)" : "Namba ya Hati / Umiliki (Si lazima)" }}
            <input v-model="newProp.ownership_doc_ref" type="text" placeholder="mf. CT-2026-001" class="rounded-xl border border-slate-300 px-3 py-2 text-sm font-normal text-slate-900" />
          </label>
          <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
            {{ lang === "en" ? "Bedrooms / Bathrooms" : "Vyumba vya Kulala / Mabafu" }}
            <div class="grid grid-cols-2 gap-2">
              <input v-model="newProp.bedrooms" type="number" min="0" class="rounded-xl border border-slate-300 px-3 py-2 text-sm font-normal text-slate-900" />
              <input v-model="newProp.bathrooms" type="number" min="0" class="rounded-xl border border-slate-300 px-3 py-2 text-sm font-normal text-slate-900" />
            </div>
          </label>
          <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
            {{ lang === "en" ? "Photo Area Label" : "Sehemu ya Picha za Awali" }}
            <select v-model="newPropRoomLabel" class="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-normal text-slate-900">
              <option v-for="opt in roomOptions" :key="opt.value" :value="opt.value">
                {{ roomLabelText(opt) }}
              </option>
            </select>
          </label>
          <label class="flex flex-col gap-1 text-xs font-bold text-slate-600 sm:col-span-2">
            {{ lang === "en" ? "Property Photos (1 or more)" : "Picha za Nyumba (Chagua 1 au zaidi)" }}
            <input
              type="file"
              accept="image/*"
              multiple
              @change="onNewPropFilesSelected"
              class="rounded-xl border border-dashed border-teal-600/60 bg-teal-50/40 px-3 py-2 text-xs text-slate-700 file:mr-3 file:rounded-lg file:border-0 file:bg-teal-800 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-white"
            />
            <span v-if="newPropFiles.length" class="text-[11px] font-semibold text-teal-700">
              {{ newPropFiles.length }} {{ lang === "en" ? "photo(s) selected" : "picha zimechaguliwa" }}
            </span>
          </label>
          <label class="flex items-center gap-2 text-xs font-semibold text-slate-700 sm:col-span-2">
            <input v-model="newPropIsCover" type="checkbox" class="h-4 w-4 rounded border-slate-300 text-teal-800" />
            {{ lang === "en" ? "Use first photo as Cover Photo" : "Tumia picha ya kwanza kama Picha Kuu (Cover Photo)" }}
          </label>
          <label class="flex flex-col gap-1 text-xs font-bold text-slate-600 sm:col-span-2">
            {{ lang === "en" ? "Property & Room Details (Water, Power, Security)" : "Maelezo ya Nyumba, Huduma (Maji, Umeme, Fensi) na Vyumba" }}
            <textarea v-model="newProp.description" rows="2" required class="rounded-xl border border-slate-300 px-3 py-2 text-sm font-normal text-slate-900"></textarea>
          </label>
          <label class="flex flex-col gap-1 text-xs font-bold text-slate-600 sm:col-span-2">
            {{ lang === "en" ? "Rental Terms (Optional)" : "Masharti ya Upangaji (Si lazima)" }}
            <textarea v-model="newProp.rental_terms" rows="2" class="rounded-xl border border-slate-300 px-3 py-2 text-sm font-normal text-slate-900"></textarea>
          </label>
          <button
            type="submit"
            :disabled="savingProperty"
            class="rounded-xl bg-gradient-to-r from-emerald-900 to-teal-700 px-4 py-2.5 text-sm font-bold text-white shadow-sm hover:opacity-95 disabled:opacity-60 cursor-pointer sm:col-span-2"
          >
            {{
              savingProperty
                ? (lang === "en" ? "Saving..." : "Inahifadhi...")
                : (lang === "en" ? "Save Property & Photos" : "Hifadhi Nyumba & Pakia Picha")
            }}
          </button>
        </form>
      </div>

      <!-- 2. UPLOAD ADDITIONAL ROOM PHOTOS TO EXISTING PROPERTY -->
      <div
        v-if="showUploadForm"
        class="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
        :class="showCreateForm ? 'xl:col-span-5' : 'xl:col-span-12'"
      >
        <div class="mb-4 flex items-center justify-between">
          <h3 class="text-base font-extrabold text-slate-900">
            {{ lang === "en" ? "Add Photos to Existing Property" : "Ongeza Picha Kwenye Nyumba Iliyopo" }}
          </h3>
          <button type="button" class="text-xs font-bold text-slate-400 hover:text-slate-700 cursor-pointer" @click="showUploadForm = false">
            ✕
          </button>
        </div>
        <form @submit.prevent="uploadRoomPhotos" class="space-y-3.5">
          <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
            {{ lang === "en" ? "Select Your Property" : "Chagua Nyumba Yako" }}
            <select v-model="uploadForm.propertyId" required class="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-normal text-slate-900">
              <option value="" disabled>{{ lang === "en" ? "-- Select Property --" : "-- Chagua Nyumba --" }}</option>
              <option v-for="p in properties" :key="p.id" :value="p.id">
                {{ p.title }} ({{ p.ward_or_street }})
              </option>
            </select>
          </label>

          <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
            {{ lang === "en" ? "Room / Area Shown in Photo" : "Sehemu / Chumba Kinachoonekana Kwenye Picha" }}
            <select v-model="uploadForm.room_label" class="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-normal text-slate-900">
              <option v-for="opt in roomOptions" :key="opt.value" :value="opt.value">
                {{ roomLabelText(opt) }}
              </option>
            </select>
          </label>

          <label class="flex flex-col gap-1 text-xs font-bold text-slate-600">
            {{ lang === "en" ? "Choose Photos (1 or more)" : "Chagua Picha (Unaweza kuchagua picha 1 au zaidi)" }}
            <input
              type="file"
              accept="image/*"
              multiple
              @change="onFilesSelected"
              class="rounded-xl border border-dashed border-teal-600/60 bg-teal-50/40 px-3 py-2.5 text-xs text-slate-700 file:mr-3 file:rounded-lg file:border-0 file:bg-teal-800 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-white hover:file:bg-teal-900"
            />
          </label>

          <label class="flex items-center gap-2 text-xs font-semibold text-slate-700">
            <input v-model="uploadForm.is_cover" type="checkbox" class="h-4 w-4 rounded border-slate-300 text-teal-800" />
            {{ lang === "en" ? "Set first photo as Cover Photo" : "Weka picha ya kwanza kuwa Picha Kuu ya Jalada (Cover Photo)" }}
          </label>

          <button
            type="submit"
            :disabled="uploadingPhotos"
            class="w-full rounded-xl bg-amber-600 px-4 py-2.5 text-sm font-bold text-white shadow-sm transition hover:bg-amber-700 disabled:opacity-60 cursor-pointer"
          >
            {{
              uploadingPhotos
                ? (lang === "en" ? "Uploading..." : "Inapakia...")
                : `${lang === "en" ? "Upload Room / Property Photos" : "Pakia Picha za Chumba / Nyumba"} (${uploadForm.files.length})`
            }}
          </button>
        </form>
      </div>
    </div>

    <!-- PROPERTY CARDS GRID -->
    <div>
      <div v-if="loading" class="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
        {{ lang === "en" ? "Loading properties and photos..." : "Inapakia orodha ya nyumba na picha..." }}
      </div>

      <div v-else-if="!properties.length" class="rounded-2xl border border-slate-200 bg-white p-8 text-center">
        <p class="text-sm font-medium text-slate-600">
          {{
            lang === "en"
              ? "No properties match your current search or filters."
              : "Hakuna nyumba zinazolingana na utafutaji au vichujio vyako kwa sasa."
          }}
        </p>
        <button
          v-if="role !== 'LANDLORD'"
          type="button"
          class="mt-3 rounded-xl border border-slate-200 bg-slate-50 px-4 py-2 text-xs font-bold text-slate-700 hover:bg-slate-100 cursor-pointer"
          @click="clearFilters"
        >
          {{ lang === "en" ? "Reset Filters" : "Ondoa Vichujio" }}
        </button>
      </div>

      <div v-else class="grid grid-cols-1 gap-6 md:grid-cols-2 xl:grid-cols-3">
        <article
          v-for="prop in properties"
          :key="prop.id"
          class="group flex flex-col justify-between overflow-hidden rounded-3xl border border-slate-200/90 bg-white shadow-sm transition hover:-translate-y-0.5 hover:shadow-xl"
        >
          <div>
            <!-- COVER PHOTO + BADGES -->
            <div class="relative aspect-[4/3] w-full overflow-hidden bg-slate-100 cursor-pointer" @click="openPropertyModal(prop)">
              <img
                v-if="getCoverMedia(prop)"
                :src="mediaUrl(getCoverMedia(prop).file)"
                :alt="prop.title"
                class="h-full w-full object-cover transition duration-500 group-hover:scale-105"
              />
              <div v-else class="flex h-full w-full flex-col items-center justify-center bg-gradient-to-br from-slate-100 to-slate-200 text-slate-400">
                <span class="text-xs font-semibold">
                  {{ lang === "en" ? "No photos uploaded yet" : "Picha bado hazijapakiwa" }}
                </span>
              </div>

              <div class="absolute left-3 top-3 flex flex-wrap gap-1.5">
                <span class="rounded-full bg-slate-900/75 px-2.5 py-1 text-[11px] font-bold text-white backdrop-blur-2xs">
                  {{ prop.property_type_display || prop.property_type }}
                </span>
                <span
                  v-if="prop.is_ownership_verified"
                  class="rounded-full bg-amber-400 px-2.5 py-1 text-[11px] font-extrabold text-slate-950 shadow-2xs"
                >
                  ✓ {{ lang === "en" ? "Verified" : "Imethibitishwa" }}
                </span>
              </div>

              <div class="absolute bottom-3 right-3 rounded-full bg-black/70 px-2.5 py-1 text-[11px] font-semibold text-white backdrop-blur-2xs">
                {{ prop.media?.length || 0 }} {{ lang === "en" ? "Photos" : "Picha" }}
              </div>
            </div>

            <!-- ROOM THUMBNAILS STRIP -->
            <div v-if="prop.media?.length" class="flex gap-1.5 overflow-x-auto border-b border-slate-100 bg-slate-50/70 px-4 py-2">
              <span
                v-for="m in prop.media.slice(0, 4)"
                :key="m.id"
                class="shrink-0 rounded-md border border-slate-200 bg-white px-2 py-0.5 text-[10px] font-semibold text-slate-600"
              >
                {{ m.room_label_display || m.room_label }}
              </span>
            </div>

            <!-- DETAILS & PRICING -->
            <div class="p-5 pb-3">
              <div class="flex items-start justify-between gap-2">
                <h3 class="line-clamp-1 text-base font-extrabold text-slate-900">{{ prop.title }}</h3>
                <span v-if="role !== 'GUEST'" class="shrink-0 rounded-lg bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-slate-700">
                  {{ prop.status }}
                </span>
              </div>

              <p class="mt-1 text-xs font-medium text-slate-500">
                {{ prop.ward_or_street }}, {{ prop.district }} · {{ prop.city }}
              </p>

              <div class="mt-3 flex items-center gap-3 text-xs font-semibold text-slate-700">
                <span>{{ prop.bedrooms }} {{ lang === "en" ? "Rooms" : "Vyumba" }}</span>
                <span>·</span>
                <span>{{ prop.bathrooms }} {{ lang === "en" ? "Baths" : "Bafu" }}</span>
                <span>·</span>
                <span>Min {{ prop.min_advance_months }} {{ lang === "en" ? "Mos" : "Miezi" }}</span>
              </div>

              <p class="mt-2.5 line-clamp-2 text-xs leading-relaxed text-slate-600">
                {{ prop.description }}
              </p>
            </div>
          </div>

          <div class="px-5 pb-5">
            <div class="mt-1 flex items-end justify-between border-t border-slate-100 pt-3.5">
              <div>
                <div class="text-[11px] font-semibold text-slate-400">
                  {{ lang === "en" ? "Monthly rent" : "Kodi kwa mwezi / chumba" }}
                </div>
                <div class="text-lg font-extrabold text-teal-900">{{ formatTzs(prop.monthly_rent_tzs) }}</div>
                <div class="text-[11px] text-slate-500">
                  {{ lang === "en" ? "Starting from" : "Kuanzia" }}:
                  <strong class="text-slate-700">{{ formatTzs(initialPackageTzs(prop)) }}</strong>
                </div>
              </div>

              <button
                type="button"
                class="rounded-xl bg-teal-800 px-3.5 py-2 text-xs font-bold text-white transition hover:bg-teal-900 cursor-pointer"
                @click="openPropertyModal(prop)"
              >
                {{ lang === "en" ? "Inspect & Apply" : "Kagua & Omba" }}
              </button>
            </div>

            <!-- ROLE ACTIONS FOR LANDLORD & ADMIN -->
            <div v-if="role === 'LANDLORD' && prop.status === 'DRAFT'" class="mt-3 border-t border-slate-100 pt-3">
              <button
                type="button"
                class="w-full rounded-xl bg-amber-600 px-3 py-2 text-xs font-bold text-white hover:bg-amber-700 cursor-pointer"
                @click="submitForReview(prop.id)"
              >
                {{ lang === "en" ? "Submit for Admin Review & Publish" : "Tuma Kwa Admin Uhakiki & Kuchapisha" }}
              </button>
            </div>

            <div v-if="role === 'ADMIN' && prop.status === 'PENDING_REVIEW'" class="mt-3 flex gap-2 border-t border-slate-100 pt-3">
              <button
                type="button"
                class="flex-1 rounded-xl bg-emerald-700 px-3 py-2 text-xs font-bold text-white hover:bg-emerald-800 cursor-pointer"
                @click="adminDecision(prop.id, 'APPROVE')"
              >
                {{ lang === "en" ? "Approve" : "Idhinisha (Publish)" }}
              </button>
              <button
                type="button"
                class="flex-1 rounded-xl bg-red-700 px-3 py-2 text-xs font-bold text-white hover:bg-red-800 cursor-pointer"
                @click="adminDecision(prop.id, 'REJECT')"
              >
                {{ lang === "en" ? "Reject" : "Kataa (Reject)" }}
              </button>
            </div>
          </div>
        </article>
      </div>
    </div>

    <!-- PROPERTY DETAIL & ROOM GALLERY MODAL -->
    <div
      v-if="selectedProperty"
      class="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 p-4 backdrop-blur-2xs"
      @click.self="selectedProperty = null"
    >
      <div class="max-h-[92vh] w-full max-w-4xl overflow-y-auto rounded-3xl bg-white p-6 shadow-2xl sm:p-8">
        <div class="flex items-start justify-between gap-4 border-b border-slate-100 pb-4">
          <div>
            <div class="flex flex-wrap items-center gap-2">
              <span class="rounded-full bg-teal-50 px-3 py-0.5 text-xs font-bold text-teal-800">
                {{ selectedProperty.property_type_display || selectedProperty.property_type }}
              </span>
              <span
                v-if="selectedProperty.is_ownership_verified"
                class="rounded-full bg-amber-400 px-2.5 py-0.5 text-xs font-extrabold text-slate-950"
              >
                ✓ {{ lang === "en" ? "Verified" : "Imethibitishwa" }}
              </span>
            </div>
            <h3 class="mt-2 text-xl font-extrabold text-slate-900">{{ selectedProperty.title }}</h3>
            <p class="mt-0.5 text-xs text-slate-500">
              {{ selectedProperty.ward_or_street }}, {{ selectedProperty.district }} · {{ selectedProperty.city }}
            </p>
          </div>
          <button
            type="button"
            class="rounded-xl bg-slate-100 px-3 py-1.5 text-sm font-bold text-slate-600 hover:bg-slate-200 cursor-pointer"
            @click="selectedProperty = null"
          >
            ✕
          </button>
        </div>

        <!-- GALLERY -->
        <div v-if="selectedProperty.media?.length" class="mt-5 space-y-3">
          <div class="relative aspect-[16/9] w-full overflow-hidden rounded-2xl bg-slate-100">
            <img
              :src="mediaUrl(selectedProperty.media[activeGalleryIndex]?.file)"
              :alt="selectedProperty.title"
              class="h-full w-full object-cover"
            />
            <span class="absolute bottom-3 left-3 rounded-full bg-black/70 px-3 py-1 text-xs font-semibold text-white">
              {{
                selectedProperty.media[activeGalleryIndex]?.room_label_display ||
                selectedProperty.media[activeGalleryIndex]?.room_label
              }}
            </span>
          </div>
          <div class="flex gap-2 overflow-x-auto pb-1">
            <button
              v-for="(m, idx) in selectedProperty.media"
              :key="m.id"
              type="button"
              class="h-16 w-24 shrink-0 overflow-hidden rounded-xl border-2 transition cursor-pointer"
              :class="idx === activeGalleryIndex ? 'border-teal-700' : 'border-transparent opacity-70 hover:opacity-100'"
              @click="activeGalleryIndex = idx"
            >
              <img :src="mediaUrl(m.file)" class="h-full w-full object-cover" />
            </button>
          </div>
        </div>

        <!-- SUMMARY & PRICING -->
        <div class="mt-5 grid grid-cols-1 gap-5 md:grid-cols-12">
          <div class="space-y-3 md:col-span-7">
            <h4 class="text-sm font-extrabold text-slate-900">
              {{ lang === "en" ? "Property Description" : "Maelezo ya Nyumba" }}
            </h4>
            <p class="text-sm leading-relaxed text-slate-600">{{ selectedProperty.description }}</p>
            <div v-if="selectedProperty.rental_terms" class="rounded-2xl bg-slate-50 p-3.5 text-xs text-slate-700">
              <strong class="mb-1 block text-slate-900">{{ lang === "en" ? "Rental Terms:" : "Masharti ya Upangaji:" }}</strong>
              {{ selectedProperty.rental_terms }}
            </div>
          </div>

          <div class="rounded-2xl border border-slate-200 bg-slate-50 p-4 md:col-span-5">
            <div class="text-xs font-semibold text-slate-500">
              {{ lang === "en" ? "Monthly Rent" : "Kodi ya Mwezi" }}
            </div>
            <div class="text-2xl font-extrabold text-teal-900">{{ formatTzs(selectedProperty.monthly_rent_tzs) }}</div>
            <div class="mt-2 space-y-1 border-t border-slate-200 pt-2 text-xs text-slate-600">
              <div class="flex justify-between">
                <span>{{ lang === "en" ? "Min. Advance:" : "Miezi ya Awali:" }}</span>
                <strong>{{ selectedProperty.min_advance_months }}</strong>
              </div>
              <div class="flex justify-between">
                <span>{{ lang === "en" ? "Security Deposit:" : "Amana (Deposit):" }}</span>
                <strong>{{ formatTzs(selectedProperty.security_deposit_tzs) }}</strong>
              </div>
              <div class="flex justify-between border-t border-slate-200 pt-1 text-slate-900">
                <span>{{ lang === "en" ? "Initial Package:" : "Jumla ya Kuanzia:" }}</span>
                <strong>{{ formatTzs(initialPackageTzs(selectedProperty)) }}</strong>
              </div>
            </div>

            <!-- APPLY FORM (TENANT / GUEST) -->
            <form
              v-if="role === 'TENANT' || role === 'GUEST'"
              @submit.prevent="applyToRent(selectedProperty.id)"
              class="mt-4 space-y-2.5 border-t border-slate-200 pt-3"
            >
              <label class="flex flex-col gap-1 text-xs font-bold text-slate-700">
                {{ lang === "en" ? "Intended Move-in Date" : "Tarehe ya Kuhamia" }}
                <input v-model="appForm.intended_move_in" type="date" required class="rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs font-normal" />
              </label>
              <label class="flex flex-col gap-1 text-xs font-bold text-slate-700">
                {{ lang === "en" ? "Months" : "Idadi ya Miezi" }}
                <input v-model="appForm.proposed_months" type="number" min="1" max="36" required class="rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs font-normal" />
              </label>
              <label class="flex flex-col gap-1 text-xs font-bold text-slate-700">
                {{ lang === "en" ? "Notes" : "Maelezo ya Ziada" }}
                <textarea v-model="appForm.move_in_notes" rows="2" class="rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs font-normal"></textarea>
              </label>
              <button
                type="submit"
                :disabled="submittingApp"
                class="w-full rounded-xl bg-teal-800 px-4 py-2.5 text-xs font-bold text-white transition hover:bg-teal-900 disabled:opacity-60 cursor-pointer"
              >
                {{
                  submittingApp
                    ? (lang === "en" ? "Submitting..." : "Inatuma...")
                    : role === "GUEST"
                      ? (lang === "en" ? "Sign In & Apply" : "Ingia & Tuma Maombi")
                      : (lang === "en" ? "Apply to Rent" : "Tuma Maombi ya Kupanga")
                }}
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
