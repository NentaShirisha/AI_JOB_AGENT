from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.models import GoogleAccount
from candidates.models import Candidate

User = get_user_model()
URL = "/api/auth/google/"


def claims(**extra):
    return {"sub": "google-123", "email": "Asha.Rao@gmail.com", "email_verified": True,
            "given_name": "Asha", "family_name": "Rao", **extra}


@override_settings(GOOGLE_CLIENT_ID="test-client.apps.googleusercontent.com")
class GoogleSignInTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def post(self):
        return self.client.post(URL, {"credential": "header.payload.signature"}, format="json")

    def test_config_exposes_only_the_public_client_id(self):
        self.assertEqual(self.client.get(URL).data, {"client_id": "test-client.apps.googleusercontent.com"})

    @patch("google.oauth2.id_token.verify_oauth2_token")
    def test_first_sign_in_creates_account(self, verify):
        verify.return_value = claims()
        response = self.post()
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(response.data["created"])
        self.assertIn("access", response.data)
        user = User.objects.get(email="asha.rao@gmail.com")
        self.assertEqual((user.username, user.first_name, user.last_name), ("asha.rao", "Asha", "Rao"))
        self.assertFalse(user.has_usable_password())
        self.assertTrue(Candidate.objects.filter(user=user).exists())
        # The audience check uses our client ID.
        self.assertEqual(verify.call_args.args[2], "test-client.apps.googleusercontent.com")

    @patch("google.oauth2.id_token.verify_oauth2_token")
    def test_next_sign_in_returns_same_user(self, verify):
        verify.return_value = claims()
        first = self.post()
        second = self.post()
        self.assertEqual(second.status_code, 200)
        self.assertFalse(second.data["created"])
        self.assertEqual(first.data["user"]["id"], second.data["user"]["id"])
        self.assertEqual(User.objects.count(), 1)

    @patch("google.oauth2.id_token.verify_oauth2_token")
    def test_links_to_existing_password_account_with_same_email(self, verify):
        existing = User.objects.create_user("asha", "asha.rao@gmail.com", "Strong-pass-123")
        verify.return_value = claims()
        response = self.post()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["user"]["id"], existing.id)
        self.assertTrue(GoogleAccount.objects.filter(user=existing, sub="google-123").exists())
        existing.refresh_from_db()
        self.assertTrue(existing.check_password("Strong-pass-123"))  # password sign-in still works

    @patch("google.oauth2.id_token.verify_oauth2_token")
    def test_unverified_email_is_refused(self, verify):
        verify.return_value = claims(email_verified=False)
        self.assertEqual(self.post().status_code, 400)
        self.assertEqual(User.objects.count(), 0)

    @patch("google.oauth2.id_token.verify_oauth2_token", side_effect=ValueError("Token expired"))
    def test_invalid_token_is_refused_with_friendly_message(self, verify):
        response = self.post()
        self.assertEqual(response.status_code, 400)
        self.assertNotIn("expired", response.data["detail"].lower())

    @override_settings(GOOGLE_CLIENT_ID="")
    def test_not_configured(self):
        self.assertEqual(self.client.get(URL).data, {"client_id": ""})
        self.assertEqual(self.post().status_code, 400)

    def test_username_clash_gets_a_suffix(self):
        from accounts.google import user_from_google

        User.objects.create_user("asha.rao", "someone-else@example.com", "x-Strong-pass-1")
        user, created = user_from_google(claims())
        self.assertTrue(created)
        self.assertEqual(user.username, "asha.rao2")
