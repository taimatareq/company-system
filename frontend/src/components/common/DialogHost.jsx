import { useEffect, useState } from "react";
import ConfirmModal from "./ConfirmModal.jsx";
import { subscribeConfirmDialog } from "../../confirmDialog";

// Renders confirmations requested through confirmDialog(). Mounted once in App.
function DialogHost() {
  const [request, setRequest] = useState(null);

  useEffect(
    () =>
      subscribeConfirmDialog((next) => {
        // A new request while one is open cancels the older one
        setRequest((current) => {
          if (current) current.resolve(false);
          return next;
        });
      }),
    []
  );

  const close = (answer) => {
    if (request) request.resolve(answer);
    setRequest(null);
  };

  return (
    <ConfirmModal
      isOpen={!!request}
      title={request?.title}
      message={request?.message}
      confirmLabel={request?.confirmLabel}
      danger={!!request?.danger}
      onConfirm={() => close(true)}
      onCancel={() => close(false)}
    />
  );
}

export default DialogHost;
