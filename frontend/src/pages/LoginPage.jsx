import { useState } from "react";
import { useTranslation } from "react-i18next";
import {
  FaBoxes,
  FaChartLine,
  FaCheckCircle,
  FaFileInvoiceDollar,
  FaLock,
  FaUser,
} from "react-icons/fa";

import emesaLogo from "../assets/emesa-log.png";

import notify from "../notify";
import { GoogleLogin } from "@react-oauth/google";

const API_URL = "http://127.0.0.1:8000/api";

// Google sign-in is disabled for the current single-company client.
// Keep the code for a future SaaS release; set to true to show it.
const GOOGLE_LOGIN_ENABLED = false;

function LoginPage({ onLogin }) {
  const { t, i18n } = useTranslation();

  const isArabic = i18n.language?.startsWith("ar");

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);

  // =========================
  // CHANGE LANGUAGE
  // =========================

  const toggleLanguage = () => {
    i18n.changeLanguage(isArabic ? "en" : "ar");
  };

  // =========================
  // NORMAL LOGIN
  // =========================

  const handleLogin = () => {
    if (
      username.trim() === "" ||
      password.trim() === ""
    ) {
      notify.error(t("please_fill_all_fields"));
      return;
    }

    setLoading(true);

    fetch(`${API_URL}/token/`, {
      method: "POST",

      headers: {
        "Content-Type": "application/json",
      },

      body: JSON.stringify({
        username,
        password,
      }),
    })
      .then((res) => res.json())
      .then((data) => {
        if (!data.access) {
          notify.error(
            t("invalid_username_or_password")
          );

          return;
        }

       sessionStorage.setItem(
          "access_token",
          data.access
        );

        sessionStorage.setItem(
          "refresh_token",
          data.refresh
        );

        notify.success(
          t("login_successful")
        );

        // onLogin();
      
        onLogin();
      })
      .catch((err) => {
        console.error(err);

        notify.error(
          t("login_failed")
        );
      })
      .finally(() => {
        setLoading(false);
      });
  };

  // =========================
  // GOOGLE LOGIN
  // =========================

  const handleGoogleLogin = async (
    credentialResponse
  ) => {
    console.log(
      "GOOGLE SUCCESS",
      credentialResponse
    );

    try {
      setLoading(true);

      const response = await fetch(
        `${API_URL}/users/google-login/`,
        {
          method: "POST",

          headers: {
            "Content-Type": "application/json",
          },

          body: JSON.stringify({
            credential:
              credentialResponse.credential,
          }),
        }
      );

      console.log(
        "GOOGLE BACKEND STATUS:",
        response.status
      );

      const data = await response.json();

      if (!response.ok) {
        console.error(
          "Google backend error:",
          data
        );

        notify.error(
          data.detail ||
            t("google_login_failed")
        );

        return;
      }

     sessionStorage.setItem(
        "access_token",
        data.access
      );
      console.log("LOGIN STORAGE DEBUG:", {
        tokenSaved: !!sessionStorage.getItem("access_token"),
        tokenLength: sessionStorage.getItem("access_token")?.length || 0
      });

      sessionStorage.setItem(
        "refresh_token",
        data.refresh
      );

      notify.success(
        t("login_successful")
      );

      onLogin();

    } catch (error) {
      console.error(
        "Google login error:",
        error
      );

      notify.error(
        t("google_login_failed")
      );

    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className="login-page"
      dir={isArabic ? "rtl" : "ltr"}
    >
      {/* ANIMATED BACKGROUND */}

      <div className="login-aurora" aria-hidden="true">
        <span className="login-blob login-blob-1" />
        <span className="login-blob login-blob-2" />
        <span className="login-blob login-blob-3" />
        <span className="login-blob login-blob-4" />
      </div>

      {/* PRODUCT PREVIEW (decorative) */}

      <section className="login-stage">
        <div className="login-stage-header">
          <div className="login-stage-logo">
            <img src={emesaLogo} alt="EMESA BUSINESS" />
          </div>

          <p className="login-stage-name">
            EMESA BUSINESS
          </p>
        </div>

        <div className="login-stage-copy">
          <h2 className="login-stage-title">
            {t("login_showcase_title")}
          </h2>

          <p className="login-stage-subtitle">
            {t("login_showcase_subtitle")}
          </p>
        </div>

        <div className="login-preview" aria-hidden="true">
          <div className="login-glass login-glass-sales">
            <div className="login-glass-head">
              <span className="login-glass-icon">
                <FaChartLine />
              </span>
              <span>{t("login_preview_sales")}</span>
            </div>

            <div className="login-glass-value">
              <strong>$12,480</strong>
              <span className="login-glass-trend">+18%</span>
            </div>

            <div className="login-bars">
              <span style={{ "--h": "38%" }} />
              <span style={{ "--h": "55%" }} />
              <span style={{ "--h": "46%" }} />
              <span style={{ "--h": "70%" }} />
              <span style={{ "--h": "62%" }} />
              <span style={{ "--h": "84%" }} />
              <span style={{ "--h": "100%" }} />
            </div>
          </div>

          <div className="login-glass login-glass-invoice">
            <div className="login-glass-head">
              <span className="login-glass-icon">
                <FaFileInvoiceDollar />
              </span>
              <span>{t("login_preview_invoice")}</span>
            </div>

            <div className="login-invoice-row">
              <span className="login-invoice-number">SI-0124</span>
              <strong>$92.41</strong>
            </div>

            <span className="login-badge">
              <FaCheckCircle />
              {t("login_preview_paid")}
            </span>
          </div>

          <div className="login-glass login-glass-stock">
            <span className="login-glass-icon login-glass-icon-warn">
              <FaBoxes />
            </span>

            <div>
              <strong>{t("login_preview_stock")}</strong>
              <p>{t("login_preview_stock_detail")}</p>
            </div>
          </div>
        </div>
      </section>

      {/* FORM PANEL */}

      <main className="login-form-panel">
      {/* LANGUAGE */}

      <button
        type="button"
        className="login-language-btn"
        onClick={toggleLanguage}
      >
        {isArabic ? "EN" : "العربية"}
      </button>

      {/* LOGIN FORM */}

      <form
        className="login-card"
        dir={isArabic ? "rtl" : "ltr"}
        onSubmit={(e) => {
          e.preventDefault();
          handleLogin();
        }}
      >
        {/* LOGO + TITLE */}

        <div className="login-brand">
          <img
            src={emesaLogo}
            alt="EMESA Analytica"
            className="login-emesa-logo"
          />

          <h1 className="login-title">
            {t("welcome_back")}
          </h1>

          <p className="login-subtitle">
            {t("sign_in_to_continue")}
          </p>
        </div>

        {/* USERNAME */}

        <fieldset className="login-input-group">
          <legend>
            {t("username")}
          </legend>

          <FaUser />

          <input
            id="username"
            name="username"
            type="text"
            autoComplete="username"
            value={username}
            onChange={(e) =>
              setUsername(e.target.value)
            }
          />
        </fieldset>

        {/* PASSWORD */}

        <fieldset className="login-input-group">
          <legend>
            {t("password")}
          </legend>

          <FaLock />

          <input
            id="password"
            name="password"
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(e) =>
              setPassword(e.target.value)
            }
          />
        </fieldset>

        {/* LOGIN BUTTON */}

        <button
          type="submit"
          className="login-btn"
          disabled={loading}
        >
          {loading
            ? t("signing_in")
            : t("login")}
        </button>

        {GOOGLE_LOGIN_ENABLED && (
          <>
            {/* OR */}

            <div className="login-divider">
              <span>{t("or")}</span>
            </div>

            {/* GOOGLE LOGIN */}

            <GoogleLogin
              onSuccess={handleGoogleLogin}
              onError={() => {
                console.log(
                  "GOOGLE LOGIN ERROR"
                );

                notify.error(
                  t("google_login_failed")
                );
              }}
            />
          </>
        )}
      </form>
      </main>
    </div>
  );
}

export default LoginPage;