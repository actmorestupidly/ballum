from datetime import timedelta
from django.test import Client, override_settings
from django.utils import timezone
from apps.attendance.models import Attendance
from apps.grades.models import Grade
from tests.base import StudyTestCase


class DataIsolationTests(StudyTestCase):
    def test_foreign_records_cannot_be_read_changed_or_deleted(self):
        grade = Grade.objects.create(owner=self.other, assignment=self.other_work, score=5, received_on=timezone.localdate())
        visit = Attendance.objects.create(owner=self.other, discipline=self.other_subject, occurred_at=timezone.now()-timedelta(days=1), status="present")
        for route, obj in (("semesters",self.other_semester),("disciplines",self.other_subject),("assignments",self.other_work),("grades",grade),("attendance",visit)):
            with self.subTest(route=route):
                url=f"/api/{route}/{obj.pk}/"
                self.assertEqual(self.api.get(url).status_code,404)
                self.assertEqual(self.api.patch(url,{},format="json").status_code,404)
                self.assertEqual(self.api.delete(url).status_code,404)
                self.assertNotIn(str(obj.pk),[row["id"] for row in self.api.get(f"/api/{route}/").data])

    def test_foreign_relationships_cannot_be_created_or_assigned(self):
        cases = [
            ("disciplines", {"name":"Попытка", "semester":str(self.other_semester.pk)}),
            ("assignments", self.payload(discipline=str(self.other_subject.pk))),
            ("grades", {"assignment":str(self.other_work.pk),"score":"5","received_on":str(timezone.localdate())}),
            ("attendance", {"discipline":str(self.other_subject.pk),"occurred_at":(timezone.now()-timedelta(days=1)).isoformat(),"status":"present"}),
        ]
        for route,payload in cases:
            with self.subTest(route=route): self.assertEqual(self.api.post(f"/api/{route}/",payload,format="json").status_code,400)
        self.assertEqual(self.api.patch(f"/api/assignments/{self.work.pk}/", {"discipline":str(self.other_subject.pk)},format="json").status_code,400)

    def test_dashboard_and_semester_selection_cannot_leak_data(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(f"/?semester={self.other_semester.pk}").status_code,404)
        self.assertEqual(self.client.get(f"/disciplines/{self.other_subject.pk}/").status_code,404)
        self.assertEqual(self.api.get(f"/api/dashboard/?semester={self.other_semester.pk}").status_code,404)
        self.assertEqual(self.api.get("/api/dashboard/?semester=bad").status_code,400)

    def test_owner_field_from_client_cannot_change_ownership(self):
        response=self.api.post("/api/assignments/",self.payload(owner=str(self.other.pk)),format="json")
        self.assertEqual(response.status_code,201)
        from apps.assignments.models import Assignment
        self.assertEqual(Assignment.objects.get(pk=response.data["id"]).owner_id,self.user.pk)

    def test_unauthenticated_writes_and_login_csrf_are_blocked(self):
        browser=Client(enforce_csrf_checks=True)
        self.assertEqual(browser.post("/api/auth/login/",{"email":self.user.email,"password":"StudyPassword582!"}).status_code,403)
        self.assertEqual(browser.get("/").status_code,302)
        self.assertEqual(browser.post("/api/assignments/",{}).status_code,403)
        browser.get("/login/")
        csrf=browser.cookies["csrftoken"].value
        response=browser.post("/api/auth/login/",{"email":self.user.email,"password":"StudyPassword582!"},HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(response.status_code,200)
        self.assertEqual(browser.post("/api/auth/logout/").status_code,403)
        response=browser.post("/api/auth/logout/",HTTP_X_CSRFTOKEN=browser.cookies["csrftoken"].value)
        self.assertEqual(response.status_code,204)

    def test_templates_escape_user_content(self):
        self.subject.name='<script>alert("xss")</script>'
        self.subject.save()
        self.client.force_login(self.user)
        response=self.client.get("/disciplines/")
        self.assertNotContains(response,self.subject.name)
        self.assertContains(response,"&lt;script&gt;")


class PageTests(StudyTestCase):
    def test_all_pages_render_and_fragment_has_current_data(self):
        self.client.force_login(self.user)
        for path in ("/","/disciplines/",f"/disciplines/{self.subject.pk}/","/assignments/","/grades/","/attendance/","/profile/"):
            with self.subTest(path=path):
                response=self.client.get(path)
                self.assertEqual(response.status_code,200)
                self.assertContains(response,"ballum")
        response=self.client.get("/",HTTP_X_BALLUM_FRAGMENT="1")
        self.assertEqual(response.status_code,200)
        self.assertIn("app-data",response.json()["html"])

    def test_empty_account_has_clear_onboarding(self):
        self.semester.delete()
        self.client.force_login(self.user)
        self.assertContains(self.client.get("/"),"Создать первый семестр")

    def test_public_auth_pages_render(self):
        for path in ("/login/","/register/","/forgot-password/","/reset-password/invalid/token/"):
            self.assertEqual(self.client.get(path).status_code,200)
