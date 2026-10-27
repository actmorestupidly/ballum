from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.academics.models import Discipline, Semester, StudyProfile
from apps.assignments.models import Assignment
from apps.users.models import User


class StudyTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("student@example.com", "StudyPassword582!", first_name="Анна")
        cls.other = User.objects.create_user("other@example.com", "OtherPassword582!")
        StudyProfile.objects.create(user=cls.user)
        StudyProfile.objects.create(user=cls.other)
        today = timezone.localdate()
        cls.semester = Semester.objects.create(owner=cls.user, name="Текущий семестр", starts_on=today - timedelta(days=60), ends_on=today + timedelta(days=60))
        cls.other_semester = Semester.objects.create(owner=cls.other, name="Чужой семестр", starts_on=today - timedelta(days=60), ends_on=today + timedelta(days=60))
        cls.subject = Discipline.objects.create(owner=cls.user, semester=cls.semester, name="Математика")
        cls.other_subject = Discipline.objects.create(owner=cls.other, semester=cls.other_semester, name="Чужая дисциплина")
        cls.work = Assignment.objects.create(owner=cls.user, discipline=cls.subject, title="Лабораторная", max_score=Decimal("25.00"))
        cls.other_work = Assignment.objects.create(owner=cls.other, discipline=cls.other_subject, title="Чужая работа", max_score=25)

    def setUp(self):
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def payload(self, **changes):
        return {"discipline": str(self.subject.pk), "title": "Новая работа", "max_score": "10.00", **changes}
