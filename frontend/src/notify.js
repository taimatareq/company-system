// One place for every user-facing message in the app.
// Pages call notify.success / error / warning / info instead of alert(),
// so all messages share the same look (see AppToaster and theme.css).
import toast from "react-hot-toast";
import i18n from "./i18n";
import { translateServerText } from "./serverMessages";

const DURATION = {
  success: 3500,
  info: 4000,
  warning: 5000,
  error: 6000,
};

const toText = (message) => {
  if (message === null || message === undefined) return "";
  if (typeof message === "string") {
    // A JSON error body passed as text (e.g. new Error(JSON.stringify(data)))
    const trimmed = message.trim();
    if (/^[[{]/.test(trimmed)) {
      try {
        return formatApiError(JSON.parse(trimmed), message);
      } catch {
        return message;
      }
    }
    return message;
  }
  return formatApiError(message);
};

const isArabic = () => (i18n.language || "").startsWith("ar");

const show = (type, message, options = {}) => {
  const raw = toText(message);
  // Server messages arrive in English; show them in Arabic when needed
  const text = isArabic() ? translateServerText(raw) : raw;
  if (!text) return undefined;

  // Same text shown twice in a row replaces the first instead of stacking
  const id = options.id || `${type}:${text}`;

  const toastOptions = {
    id,
    duration: DURATION[type],
    className: `app-toast app-toast-${type}`,
    ariaProps: {
      role: type === "error" || type === "warning" ? "alert" : "status",
      "aria-live": type === "error" || type === "warning" ? "assertive" : "polite",
    },
    ...options,
  };

  if (type === "success") return toast.success(text, toastOptions);
  if (type === "error") return toast.error(text, toastOptions);

  return toast(text, {
    icon: <span className={`app-toast-icon app-toast-icon-${type}`}>{type === "warning" ? "!" : "i"}</span>,
    ...toastOptions,
  });
};

// Turn a DRF error body ({"field": ["msg"]}, {"detail": "msg"}, ["msg"])
// into readable text instead of raw JSON.
export function formatApiError(data, fallback = "") {
  if (data === null || data === undefined || data === "") return fallback;
  if (typeof data === "string") return data;
  if (data instanceof Error) return data.message || fallback;

  if (Array.isArray(data)) {
    return data.map((part) => formatApiError(part)).filter(Boolean).join("\n") || fallback;
  }

  if (typeof data === "object") {
    if (typeof data.detail === "string") return data.detail;

    const parts = Object.entries(data).map(([field, value]) => {
      const text = formatApiError(value);
      if (!text) return "";
      return field === "non_field_errors" ? text : `${field}: ${text}`;
    });

    return parts.filter(Boolean).join("\n") || fallback;
  }

  return String(data) || fallback;
}

const notify = {
  success: (message, options) => show("success", message, options),
  error: (message, options) => show("error", message, options),
  warning: (message, options) => show("warning", message, options),
  info: (message, options) => show("info", message, options),
  apiError: (data, fallback, options) =>
    show("error", formatApiError(data, fallback), options),
  dismiss: (id) => toast.dismiss(id),
};

export default notify;
