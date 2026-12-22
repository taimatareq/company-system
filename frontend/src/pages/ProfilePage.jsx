import { useEffect, useState } from "react";
import { apiFetch } from "../api";
import notify from "../notify";
import { useTranslation } from "react-i18next";

const EMPTY_PASSWORDS = { current: "", next: "", confirm: "" };

function ProfilePage() {
  const { t } = useTranslation();
  const [user, setUser] = useState(null);
  const [passwords, setPasswords] = useState(EMPTY_PASSWORDS);
  const [changingPassword, setChangingPassword] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [phone, setPhone] = useState("");
  const [profileImage, setProfileImage] = useState(null);
    const [previewImage, setPreviewImage] = useState(null);

  useEffect(() => {
    apiFetch("/users/me/")
      .then((res) => res.json())
      .then((data) => {
        setUser(data);

        setFirstName(data.first_name || "");
        setLastName(data.last_name || "");
        setPhone(data.phone || "");
      })
      .catch((error) => {
        console.error(
          "Profile loading error:",
          error
        );

        notify.error(t("failed_to_load_profile"));
      })
      .finally(() => {
        setLoading(false);
      });
  }, [t]);

  const handleChangePassword = async () => {
    if (!passwords.current || !passwords.next || !passwords.confirm) {
      notify.warning(t("fill_all_password_fields"));
      return;
    }
    if (passwords.next !== passwords.confirm) {
      notify.warning(t("passwords_do_not_match"));
      return;
    }
    try {
      setChangingPassword(true);
      const response = await apiFetch("/users/me/change-password/", {
        method: "POST",
        body: JSON.stringify({
          current_password: passwords.current,
          new_password: passwords.next,
        }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        notify.apiError(data, t("failed_to_update_profile"));
        return;
      }
      setPasswords(EMPTY_PASSWORDS);
      notify.success(t("password_changed"));
    } catch (error) {
      console.error("Password change error:", error);
      notify.error(t("failed_to_update_profile"));
    } finally {
      setChangingPassword(false);
    }
  };

  const handleSave = async () => {
  try {
    setSaving(true);

    const formData = new FormData();

    formData.append(
      "first_name",
      firstName
    );

    formData.append(
      "last_name",
      lastName
    );

    formData.append(
      "phone",
      phone
    );

    if (profileImage) {
      formData.append(
        "profile_image",
        profileImage
      );
    }

    const response = await apiFetch(
      "/users/me/",
      {
        method: "PATCH",
        body: formData,
      }
    );

    const data = await response.json();

      if (!response.ok) {
        console.error(
          "Profile update error:",
          data
        );

        notify.apiError(data, t("failed_to_update_profile"));

        return;
      }

      setUser((previousUser) => ({
        ...previousUser,
        first_name: data.first_name,
        last_name: data.last_name,
        phone: data.phone,
      }));

      notify.success(t("profile_updated"));
      window.dispatchEvent(
        new Event("profileUpdated")
      );
    } catch (error) {
      console.error(
        "Profile update error:",
        error
      );

      notify.error(t("failed_to_update_profile"));

    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="profile-page">
        {t("loading")}
      </div>
    );
  }

  if (!user) {
    return (
      <div className="profile-page">
        {t("failed_to_load_profile")}
      </div>
    );
  }

  return (
    <div className="profile-page">

      <h1>{t("my_profile")}</h1>

      <div className="profile-card">

        <div className="profile-avatar-wrapper">

  <label htmlFor="profile-image-input">

    {previewImage || user.profile_image ? (
      <img
        src={previewImage || user.profile_image}
        alt="Profile"
        className="profile-avatar"
      />
    ) : (
      <div className="profile-avatar-placeholder">
        {firstName
          ? firstName.charAt(0).toUpperCase()
          : user.username.charAt(0).toUpperCase()}
      </div>
    )}

    <div className="profile-avatar-edit">
      ✎
    </div>

  </label>

  <input
    id="profile-image-input"
    type="file"
    accept="image/*"
    hidden
    onChange={(e) => {
  const file = e.target.files[0];

  if (!file) return;

  const allowedTypes = [
    "image/jpeg",
    "image/png",
    "image/webp",
  ];

  if (!allowedTypes.includes(file.type)) {
    notify.error(t("image_type_not_allowed"));
    e.target.value = "";
    return;
  }

  const maxSize = 5 * 1024 * 1024;

  if (file.size > maxSize) {
    notify.error(t("image_too_large"));
    e.target.value = "";
    return;
  }

  setProfileImage(file);

  setPreviewImage(
    URL.createObjectURL(file)
  );
}}
  />

</div>

        <div className="profile-details">

          <div>
            <strong>{t("first_name")}</strong>

            <input
              type="text"
              value={firstName}
              onChange={(e) =>
                setFirstName(e.target.value)
              }
            />
          </div>

          <div>
            <strong>{t("last_name")}</strong>

            <input
              type="text"
              value={lastName}
              onChange={(e) =>
                setLastName(e.target.value)
              }
            />
          </div>

          <div>
            <strong>{t("email")}</strong>

            <input
              type="email"
              value={user.email}
              disabled
            />
          </div>

          <div>
            <strong>{t("phone")}</strong>

            <input
              type="text"
              value={phone}
              onChange={(e) =>
                setPhone(e.target.value)
              }
              placeholder={t("enter_phone_number")}
            />
          </div>

        </div>

        <div className="profile-actions">
          <button
            className="profile-save-btn"
            onClick={handleSave}
            disabled={saving}
          >
            {saving
              ? t("saving")
              : t("save_changes")}
          </button>
        </div>

      </div>

      {user.auth_provider !== "google" && (
        <div className="profile-card profile-password-card">
          <h2>{t("change_password")}</h2>
          <p className="profile-password-hint">{t("password_rules_hint")}</p>

          <div className="profile-details">
            <div>
              <strong>{t("current_password")}</strong>
              <input
                type="password"
                autoComplete="current-password"
                value={passwords.current}
                onChange={(e) =>
                  setPasswords({ ...passwords, current: e.target.value })
                }
              />
            </div>
            <div />
            <div>
              <strong>{t("new_password")}</strong>
              <input
                type="password"
                autoComplete="new-password"
                value={passwords.next}
                onChange={(e) =>
                  setPasswords({ ...passwords, next: e.target.value })
                }
              />
            </div>
            <div>
              <strong>{t("confirm_new_password")}</strong>
              <input
                type="password"
                autoComplete="new-password"
                value={passwords.confirm}
                onChange={(e) =>
                  setPasswords({ ...passwords, confirm: e.target.value })
                }
              />
            </div>
          </div>

          <div className="profile-actions">
            <button
              className="profile-save-btn"
              onClick={handleChangePassword}
              disabled={changingPassword}
            >
              {changingPassword ? t("saving") : t("change_password")}
            </button>
          </div>
        </div>
      )}

    </div>
  );
}

export default ProfilePage;