// Promise-based replacement for window.confirm(), rendered by <DialogHost />
// with the shared ConfirmModal, so confirmations look the same everywhere.
//
//   if (!(await confirmDialog({ message: "...", danger: true }))) return;

let listener = null;

export function subscribeConfirmDialog(fn) {
  listener = fn;
  return () => {
    if (listener === fn) listener = null;
  };
}

export function confirmDialog(options) {
  const request = typeof options === "string" ? { message: options } : options || {};

  if (!listener) {
    // Host not mounted (should not happen inside the app): fall back safely
    return Promise.resolve(window.confirm(request.message || ""));
  }

  return new Promise((resolve) => {
    listener({ ...request, resolve });
  });
}

export default confirmDialog;
