import { ref } from "vue";

const STORAGE_KEY = "ks_lang";

const messages = {
  sw: {
    brandName: "Kilimanjaro Stays",
    brandBadge: "SMART PROPTECH",
    brandTagline: "Makazi Salama · Mikataba ya Kidijitali · Smart Access",
    logout: "Toka (Logout)",
    tabProperties: "Nyumba (Properties)",
    tabTenancies: "Maombi & Mikataba",
    tabBilling: "Malipo & Risiti",
    welcomeBack: "Karibu tena kwenye Kilimanjaro Stays!",
    payTitle: "Lipa Kodi / Amana kwa Simu (TrivaPesa)",
    payHint:
      "Weka namba yako ya simu (mfano 2557XXXXXXXX au 07XXXXXXXX), kisha tuma ombi. Angalia simu yako kuweka PIN na kubofya Hakiki TrivaPesa.",
    agreementLabel: "Mkataba / Nyumba",
    selectAgreement: "-- Chagua Mkataba --",
    phoneLabel: "Namba ya Simu (255...)",
    amountLabel: "Kiasi (TZS)",
    channelLabel: "Njia ya Malipo",
    channelTrivapesa: "TrivaPesa (USSD Push)",
    channelMock: "Mock / Sandbox",
    sendPayment: "Tuma Ombi la Malipo",
    sendingPayment: "Inatuma Ombi...",
    paymentsTitle: "Malipo & Risiti (Payments & Receipts)",
    verifyTrivapesa: "Hakiki TrivaPesa",
    confirmPayment: "Thibitisha & Risiti",
    receiptTitle: "Risiti Rasmi",
    close: "Funga",
    dueLabel: "Mwisho / Tarehe",
    statusConfirmed: "IMELIPWA",
    statusPending: "INAHAKIKIWA / PIN",
    statusFailed: "IMEKATALIWA / HAIJAJIBIWA",
  },
  en: {
    brandName: "Kilimanjaro Stays",
    brandBadge: "SMART PROPTECH",
    brandTagline: "Safe Homes · Digital Leases · Smart Access",
    logout: "Logout",
    tabProperties: "Properties",
    tabTenancies: "Applications & Leases",
    tabBilling: "Payments & Receipts",
    welcomeBack: "Welcome back to Kilimanjaro Stays!",
    payTitle: "Pay Rent / Deposit via Mobile Money (TrivaPesa)",
    payHint:
      "Enter your mobile number (e.g. 2557XXXXXXXX or 07XXXXXXXX), send the prompt, enter your PIN on your phone, then click Verify TrivaPesa.",
    agreementLabel: "Agreement / Property",
    selectAgreement: "-- Select Agreement --",
    phoneLabel: "Phone Number (255...)",
    amountLabel: "Amount (TZS)",
    channelLabel: "Payment Method",
    channelTrivapesa: "TrivaPesa (USSD Push)",
    channelMock: "Mock / Sandbox",
    sendPayment: "Send Payment Request",
    sendingPayment: "Sending Request...",
    paymentsTitle: "Payments & Receipts",
    verifyTrivapesa: "Verify TrivaPesa",
    confirmPayment: "Confirm & Receipt",
    receiptTitle: "Official Receipt",
    close: "Close",
    dueLabel: "Due",
    statusConfirmed: "PAID",
    statusPending: "PENDING PIN",
    statusFailed: "FAILED",
  },
};

const savedLang = typeof window !== "undefined" ? localStorage.getItem(STORAGE_KEY) : null;
const lang = ref(savedLang === "en" ? "en" : "sw");

export function useLang() {
  function setLang(nextLang) {
    const normalized = nextLang === "en" ? "en" : "sw";
    lang.value = normalized;
    if (typeof window !== "undefined") {
      localStorage.setItem(STORAGE_KEY, normalized);
    }
  }

  function t(key) {
    return messages[lang.value]?.[key] ?? messages.sw[key] ?? key;
  }

  return {
    lang,
    setLang,
    t,
  };
}