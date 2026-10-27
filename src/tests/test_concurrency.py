from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.core.exceptions import ValidationError
from django.db import close_old_connections
from django.db.models import Sum
from django.test import TransactionTestCase

from apps.academics.models import Discipline, Semester
from apps.assignments.models import Assignment
from apps.assignments.services import save_assignment
from apps.users.models import User


class PointBudgetConcurrencyTests(TransactionTestCase):
    def test_parallel_creations_cannot_overdraw_the_discipline_budget(self):
        user = User.objects.create_user("concurrency@example.com", "TestOnlyPassword582!")
        semester = Semester.objects.create(owner=user, name="Семестр", starts_on="2026-09-01", ends_on="2027-01-31")
        subject = Discipline.objects.create(owner=user, semester=semester, name="Предмет")
        Assignment.objects.create(owner=user, discipline=subject, title="Основная работа", max_score=80)
        barrier = Barrier(2)

        def create(index):
            close_old_connections()
            try:
                worker_user = User.objects.get(pk=user.pk)
                worker_subject = Discipline.objects.get(pk=subject.pk)
                barrier.wait(timeout=5)
                save_assignment(user=worker_user, data={"discipline": worker_subject, "title": f"Работа {index}", "max_score": 15})
                return "created"
            except ValidationError:
                return "rejected"
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(create, (1, 2)))
        self.assertCountEqual(results, ["created", "rejected"])
        self.assertEqual(Assignment.objects.filter(discipline=subject).aggregate(total=Sum("max_score"))["total"], 95)
