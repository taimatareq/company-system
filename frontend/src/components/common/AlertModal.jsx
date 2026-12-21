import { useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";
import notify from "../../notify";

// Kept for existing pages: by default the message is shown as the app's
// standard notification (notify) and closed right away.
// Pass requireAction when something must happen on a real click
// (e.g. opening a print window), and it renders as a dialog instead.
function AlertModal({
  isOpen,
  message,
  onClose,
  title,
  type = "warning",
  requireAction = false,
  actionLabel,
}) {
  const { t } = useTranslation();
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;

  useEffect(() => {
    if (!isOpen || requireAction) return;

    notify[type] ? notify[type](message) : notify.warning(message);

    if (onCloseRef.current) onCloseRef.current();
  }, [isOpen, message, type, requireAction]);

  if (!isOpen || !requireAction) return null;

  return (
    <div className="modal-overlay">
      <div
        className={`modal-content alert-modal app-dialog app-dialog-${type}`}
        role="alertdialog"
        aria-modal="true"
      >
        <div className="alert-modal-icon">{type === "success" ? "✓" : "!"}</div>

        <h3>{title || t("alert")}</h3>

        <p className="alert-modal-message">
          {message}
        </p>

        <div className="modal-actions">
          <button
            type="button"
            className="modal-btn primary"
            onClick={onClose}
            autoFocus
          >
            {actionLabel || t("ok")}
          </button>
        </div>
      </div>
    </div>
  );
}

export default AlertModal;
