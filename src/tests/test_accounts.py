from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework.test import APIClient
from apps.users.models import User
from tests.base import StudyTestCase


class AccountTests(StudyTestCase):
    def setUp(self):
        super().setUp()
        self.public=APIClient()
        cache.clear()

    def test_registration_activates_account_without_email_confirmation_and_hashes_password(self):
        response=self.public.post("/api/auth/register/",{"email":"New@Example.com","first_name":"Иван","password":"NewStudyPassword583!","is_staff":True},format="json")
        self.assertEqual(response.status_code,201,response.data)
        user=User.objects.get(email="new@example.com")
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)
        self.assertTrue(user.check_password("NewStudyPassword583!"))
        self.assertNotEqual(user.password,"NewStudyPassword583!")
        self.assertEqual(len(mail.outbox),0)

    def test_weak_password_and_case_duplicate_email_are_rejected(self):
        self.assertEqual(self.public.post("/api/auth/register/",{"email":"weak@example.com","first_name":"Иван","password":"12345678"},format="json").status_code,400)
        self.assertEqual(self.public.post("/api/auth/register/",{"email":self.user.email.upper(),"first_name":"Иван","password":"Different583!Password"},format="json").status_code,400)

    def test_reset_does_not_disclose_account_and_token_is_single_use(self):
        existing=self.public.post("/api/auth/password-reset/",{"email":self.user.email},format="json")
        unknown=self.public.post("/api/auth/password-reset/",{"email":"nobody@example.com"},format="json")
        self.assertEqual(existing.data,unknown.data)
        self.assertEqual(len(mail.outbox),1)
        token=default_token_generator.make_token(self.user)
        uid=urlsafe_base64_encode(force_bytes(self.user.pk))
        data={"uid":uid,"token":token,"password":"UpdatedStudyPassword584!"}
        self.assertEqual(self.public.post("/api/auth/password-reset/confirm/",data,format="json").status_code,200)
        self.assertEqual(self.public.post("/api/auth/password-reset/confirm/",data,format="json").status_code,400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(data["password"]))

    def test_invalid_timezone_cannot_be_saved(self):
        response=self.api.patch("/api/auth/me/",{"timezone":"Invalid/Zone"},format="json")
        self.assertEqual(response.status_code,400)

    def test_malformed_reset_identifier_is_a_validation_error(self):
        response = self.public.post("/api/auth/password-reset/confirm/", {"uid":"_w", "token":"invalid", "password":"UpdatedStudyPassword584!"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_login_is_rate_limited(self):
        for index in range(15):
            self.public.post("/api/auth/login/",{"email":"wrong@example.com","password":"incorrect"},format="json")
        self.assertEqual(self.public.post("/api/auth/login/",{"email":"wrong@example.com","password":"incorrect"},format="json").status_code,429)
