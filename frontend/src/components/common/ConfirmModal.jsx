import { useTranslation } from "react-i18next";

// The one confirmation dialog of the app (also used by confirmDialog()).
function ConfirmModal({
  isOpen,
  title,
  message,
  onConfirm,
  onCancel,
  loading = false,
  danger = false,
  confirmLabel,
  children,
}) {
  const { t, i18n } = useTranslation();

  if (!isOpen) return null;

  const isArabic = i18n.language.startsWith("ar");

  return (
    <div className="modal-overlay">
      <div
        className={`modal-content alert-modal app-dialog ${danger ? "app-dialog-danger" : ""}`}
        role="alertdialog"
        aria-modal="true"
      >
        <div className="alert-modal-icon">!</div>

        <h3>{title || t("confirmation")}</h3>

        <p className="alert-modal-message">
          {message}
        </p>
        {children && (
          <div className="confirm-modal-extra">
            {children}
          </div>
        )}
        <div className="modal-actions">
          <button
            type="button"
            className="modal-btn secondary"
            onClick={onCancel}
            disabled={loading}
          >
            {t("cancel")}
          </button>

          <button
            type="button"
            className={`modal-btn ${danger ? "danger" : "primary"}`}
            onClick={onConfirm}
            disabled={loading}
            autoFocus
          >
            {loading
              ? "..."
              : confirmLabel || (isArabic ? "تأكيد" : t("confirm"))}
          </button>
        </div>
      </div>
    </div>
  );
}

export default ConfirmModal;
