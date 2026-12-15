import { ref } from "vue";

const statusMessage = ref("");
const errorMessage = ref("");

export function useNotify() {
  function notify(msg, isError = false) {
    if (isError) {
      errorMessage.value = msg;
      statusMessage.value = "";
    } else {
      statusMessage.value = msg;
      errorMessage.value = "";
    }
  }

  function clearNotify() {
    statusMessage.value = "";
    errorMessage.value = "";
  }

  function extractError(err) {
    if (err.response?.data) {
      return typeof err.response.data === "string"
        ? err.response.data
        : JSON.stringify(err.response.data);
    }
    return err.message || "Hitilafu isiyotarajiwa imetokea.";
  }

  return {
    statusMessage,
    errorMessage,
    notify,
    clearNotify,
    extractError,
  };
}