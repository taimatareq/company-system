"""
Authentication and user management tests (TEST_CASES AUTH-*, KI-04).

Synthetic accounts only.
"""
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from organizations.models import Organization, OrganizationMembership


User = get_user_model()
PASSWORD = "Synthetic-Pass-123!"


class UserManagementTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(name="Auth Org")
        self.admin = self.make_user("auth_admin", "company_admin")
        self.employee = self.make_user("auth_employee", "user")

    def make_user(self, username, role, active=True):
        user = User.objects.create_user(
            username=username, password=PASSWORD, is_active=active
        )
        OrganizationMembership.objects.create(
            organization=self.organization, user=user, role=role, is_active=True
        )
        return user

    def client_for(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    # ---- login (AUTH-01 / AUTH-02) --------------------------------------

    def test_login_returns_tokens_for_valid_credentials(self):
        response = APIClient().post(
            "/api/token/",
            {"username": "auth_employee", "password": PASSWORD},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_login_rejects_wrong_password_and_inactive_user(self):
        self.make_user("auth_inactive", "user", active=False)
        for username, password in [
            ("auth_employee", "wrong-password"),
            ("auth_inactive", PASSWORD),
        ]:
            with self.subTest(username=username):
                response = APIClient().post(
                    "/api/token/",
                    {"username": username, "password": password},
                    format="json",
                )
                self.assertEqual(response.status_code, 401)

    def test_current_user_reports_role(self):
        response = self.client_for(self.admin).get("/api/users/me/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["role"], "company_admin")

    # ---- user creation (AUTH-03, KI-04) ---------------------------------

    def test_company_admin_creates_employee_in_same_organization(self):
        response = self.client_for(self.admin).post(
            "/api/users/",
            {"username": "new_employee", "password": PASSWORD, "role": "user"},
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        created = User.objects.get(username="new_employee")
        self.assertTrue(created.check_password(PASSWORD))
        self.assertEqual(
            created.organization_membership.organization, self.organization
        )
        self.assertNotIn("password", response.data)

    def test_employee_cannot_create_users(self):
        response = self.client_for(self.employee).post(
            "/api/users/",
            {"username": "sneaky", "password": PASSWORD},
            format="json",
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(User.objects.filter(username="sneaky").exists())

    def test_company_admin_cannot_create_superuser_or_staff(self):
        """KI-04: privilege fields must not be accepted from the client."""
        response = self.client_for(self.admin).post(
            "/api/users/",
            {
                "username": "escalated",
                "password": PASSWORD,
                "is_superuser": True,
                "is_staff": True,
            },
            format="json",
        )
        created = User.objects.filter(username="escalated").first()
        if created is not None:
            self.assertFalse(created.is_superuser, "company admin created a superuser")
            self.assertFalse(created.is_staff, "company admin created a staff user")

    def test_employee_list_is_limited_to_own_organization(self):
        other_org = Organization.objects.create(name="Other Org")
        outsider = User.objects.create_user(username="outsider", password=PASSWORD)
        OrganizationMembership.objects.create(
            organization=other_org, user=outsider, role="user", is_active=True
        )
        response = self.client_for(self.admin).get("/api/users/")
        self.assertEqual(response.status_code, 200)
        rows = response.data["results"] if isinstance(response.data, dict) else response.data
        usernames = {row["username"] for row in rows}
        self.assertIn("auth_employee", usernames)
        self.assertNotIn("outsider", usernames)

    # ---- user update ---------------------------------------------------

    def test_company_admin_can_deactivate_an_employee(self):
        response = self.client_for(self.admin).patch(
            f"/api/users/{self.employee.id}/", {"is_active": False}, format="json"
        )
        self.assertEqual(response.status_code, 200, getattr(response, "data", None))
        self.employee.refresh_from_db()
        self.assertFalse(self.employee.is_active)

    def test_employee_cannot_update_other_users(self):
        response = self.client_for(self.employee).patch(
            f"/api/users/{self.admin.id}/", {"is_active": False}, format="json"
        )
        self.assertEqual(response.status_code, 403)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_admin_cannot_deactivate_own_account(self):
        staff_admin = self.make_user("auth_staff_admin", "company_admin")
        staff_admin.is_staff = True
        staff_admin.save()
        response = self.client_for(staff_admin).patch(
            f"/api/users/{staff_admin.id}/", {"is_active": False}, format="json"
        )
        self.assertEqual(response.status_code, 400)
        staff_admin.refresh_from_db()
        self.assertTrue(staff_admin.is_active)


    def test_company_admin_creates_another_company_admin(self):
        response = self.client_for(self.admin).post(
            "/api/users/",
            {"username": "new_admin", "password": PASSWORD,
             "role": "company_admin"},
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        created = User.objects.get(username="new_admin")
        self.assertEqual(created.organization_membership.role, "company_admin")
        self.assertFalse(created.is_superuser)


class PasswordTests(TestCase):
    """Own password needs the current one; admins can set others' passwords."""

    def setUp(self):
        self.organization = Organization.objects.create(name="Password Org")
        self.admin = self.make_user("pw_admin", "company_admin")
        self.other_admin = self.make_user("pw_other_admin", "company_admin")
        self.employee = self.make_user("pw_employee", "user")

    def make_user(self, username, role):
        user = User.objects.create_user(username=username, password=PASSWORD)
        OrganizationMembership.objects.create(
            organization=self.organization, user=user, role=role, is_active=True
        )
        return user

    def client_for(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def change_own(self, user, current, new):
        return self.client_for(user).post(
            "/api/users/me/change-password/",
            {"current_password": current, "new_password": new},
            format="json",
        )

    def set_for(self, actor, target, new):
        return self.client_for(actor).post(
            f"/api/users/{target.id}/set-password/",
            {"new_password": new},
            format="json",
        )

    def assert_password(self, user, password):
        user.refresh_from_db()
        self.assertTrue(user.check_password(password))

    # ---- own password ----------------------------------------------------

    def test_user_changes_own_password_with_current_password(self):
        response = self.change_own(self.employee, PASSWORD, "Brand-New-Pass-456!")
        self.assertEqual(response.status_code, 200, response.data)
        self.assert_password(self.employee, "Brand-New-Pass-456!")

    def test_wrong_current_password_is_rejected(self):
        response = self.change_own(self.employee, "not-it", "Brand-New-Pass-456!")
        self.assertEqual(response.status_code, 400)
        self.assertIn("current_password", response.data)
        self.assert_password(self.employee, PASSWORD)

    def test_weak_or_unchanged_new_password_is_rejected(self):
        for weak in ["", "123", "12345678", "password", PASSWORD]:
            with self.subTest(weak=weak):
                response = self.change_own(self.employee, PASSWORD, weak)
                self.assertEqual(response.status_code, 400)
                self.assertIn("new_password", response.data)
        self.assert_password(self.employee, PASSWORD)

    def test_google_account_has_no_password_to_change(self):
        self.employee.set_unusable_password()
        self.employee.save()
        response = self.change_own(self.employee, "", "Brand-New-Pass-456!")
        self.assertEqual(response.status_code, 400)

    def test_change_password_requires_login(self):
        response = APIClient().post(
            "/api/users/me/change-password/",
            {"current_password": PASSWORD, "new_password": "Brand-New-Pass-456!"},
            format="json",
        )
        self.assertEqual(response.status_code, 401)

    # ---- an admin sets another user's password ---------------------------

    def test_admin_sets_another_admins_password_and_it_is_logged(self):
        from django.contrib.admin.models import LogEntry

        response = self.set_for(self.admin, self.other_admin, "Temporary-Pass-789!")
        self.assertEqual(response.status_code, 200, response.data)
        self.assert_password(self.other_admin, "Temporary-Pass-789!")
        entry = LogEntry.objects.get(object_id=str(self.other_admin.id))
        self.assertEqual(entry.user, self.admin)
        self.assertNotIn("Temporary-Pass-789!", entry.change_message)
        self.assertNotIn("password", response.data)

    def test_admin_cannot_set_own_password_without_current_one(self):
        response = self.set_for(self.admin, self.admin, "Temporary-Pass-789!")
        self.assertEqual(response.status_code, 400)
        self.assert_password(self.admin, PASSWORD)

    def test_non_admin_cannot_set_passwords(self):
        response = self.set_for(self.employee, self.admin, "Temporary-Pass-789!")
        self.assertEqual(response.status_code, 403)
        self.assert_password(self.admin, PASSWORD)

    def test_company_admin_cannot_touch_system_administrator(self):
        root = User.objects.create_superuser(username="pw_root", password=PASSWORD)
        OrganizationMembership.objects.create(
            organization=self.organization, user=root, role="company_admin",
            is_active=True,
        )
        response = self.set_for(self.admin, root, "Temporary-Pass-789!")
        self.assertEqual(response.status_code, 403)
        self.assert_password(root, PASSWORD)
        update = self.client_for(self.admin).patch(
            f"/api/users/{root.id}/", {"is_active": False}, format="json"
        )
        self.assertEqual(update.status_code, 403)

    def test_weak_password_rejected_when_setting_or_creating(self):
        response = self.set_for(self.admin, self.other_admin, "123")
        self.assertEqual(response.status_code, 400)
        self.assert_password(self.other_admin, PASSWORD)
        create = self.client_for(self.admin).post(
            "/api/users/", {"username": "weak_new", "password": "123"},
            format="json",
        )
        self.assertEqual(create.status_code, 400)
        self.assertFalse(User.objects.filter(username="weak_new").exists())



class GoogleLoginDisabledTests(TestCase):
    """Owner decision 2026-12-22: Google sign-in is refused by the server."""

    def test_google_login_is_refused_without_creating_users(self):
        users_before = User.objects.count()
        response = APIClient().post(
            "/api/users/google-login/",
            {"credential": "synthetic-credential"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.data["detail"], "Google login is temporarily disabled."
        )
        self.assertNotIn("access", response.data)
        self.assertEqual(User.objects.count(), users_before)
