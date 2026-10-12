from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.test import TestCase
from rest_framework.test import APIClient

User = get_user_model()


class FastAuthTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_register_returns_session_without_second_login(self):
        response = self.client.post("/api/auth/register/", {
            "username": "newperson", "email": "new@example.com",
            "password": "Strong-pass-123", "password_confirm": "Strong-pass-123",
        }, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["user"]["username"], "newperson")
        self.assertNotIn("password", response.data["user"])
        me = self.client.get("/api/auth/me/", HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        self.assertEqual(me.status_code, 200)

    def test_new_passwords_use_argon2id(self):
        user = User.objects.create_user("argon", "a@example.com", "Strong-pass-123")
        self.assertTrue(user.password.startswith("argon2$argon2id$v=19$m=19456,t=2,p=1$"))

    def test_login_returns_user_and_upgrades_old_pbkdf2_hash(self):
        user = User.objects.create(username="legacy", email="l@example.com",
                                   password=make_password("Strong-pass-123", hasher="pbkdf2_sha256"))
        self.assertTrue(user.password.startswith("pbkdf2_sha256$"))
        response = self.client.post("/api/auth/login/", {"username": "legacy", "password": "Strong-pass-123"}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["user"]["username"], "legacy")
        user.refresh_from_db()
        self.assertTrue(user.password.startswith("argon2$"))

    def test_wrong_password_still_rejected(self):
        User.objects.create_user("someone", "s@example.com", "Strong-pass-123")
        response = self.client.post("/api/auth/login/", {"username": "someone", "password": "wrong"}, format="json")
        self.assertEqual(response.status_code, 401)


class HealthCorsTests(TestCase):
    def test_health_check_answers_cross_origin_preflight(self):
        from django.test import override_settings

        with override_settings(CORS_ALLOWED_ORIGINS=["https://frontend.example"]):
            preflight = self.client.options(
                "/api/health/",
                HTTP_ORIGIN="https://frontend.example",
                HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",
                HTTP_ACCESS_CONTROL_REQUEST_HEADERS="content-type",
            )
            self.assertEqual(preflight["Access-Control-Allow-Origin"], "https://frontend.example")
            response = self.client.get("/api/health/", HTTP_ORIGIN="https://frontend.example")
            self.assertEqual(response["Access-Control-Allow-Origin"], "https://frontend.example")
