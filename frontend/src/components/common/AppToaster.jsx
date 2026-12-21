import { Toaster } from "react-hot-toast";

// The single place where app messages are rendered. Mounted once in App.
// Styling lives in theme.css under "Toasts".
function AppToaster() {
  return (
    <Toaster
      position="top-center"
      gutter={10}
      containerClassName="app-toaster"
      toastOptions={{
        className: "app-toast",
        style: {
          maxWidth: 460,
        },
        success: {
          className: "app-toast app-toast-success",
          iconTheme: { primary: "#0e7885", secondary: "#ffffff" },
        },
        error: {
          className: "app-toast app-toast-error",
          iconTheme: { primary: "#c2412d", secondary: "#ffffff" },
        },
      }}
    />
  );
}

export default AppToaster;
