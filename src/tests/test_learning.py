from datetime import timedelta
from decimal import Decimal

from django.utils import timezone

from apps.academics.models import Discipline, Semester
from apps.assignments.models import Assignment
from apps.attendance.models import Attendance
from apps.grades.models import Grade
from tests.base import StudyTestCase


class LearningWorkflowTests(StudyTestCase):
    def add_grade(self, score="18.25"):
        return self.api.post("/api/grades/", {"assignment": str(self.work.pk), "score": score, "received_on": str(timezone.localdate())}, format="json")

    def test_decimal_points_update_and_delete_recalculate_progress(self):
        response = self.add_grade()
        self.assertEqual(response.status_code, 201, response.data)
        self.work.refresh_from_db()
        self.assertEqual(self.work.status, "done")
        overview = self.api.get(f"/api/dashboard/?semester={self.semester.pk}").data
        self.assertEqual(overview["disciplines"][0]["earned"], "18.25")
        self.assertEqual(overview["disciplines"][0]["assessed_percent"], Decimal("73.0"))
        self.assertIsNone(overview["academic_rating"])
        grade_id = response.data["id"]
        self.assertEqual(self.api.patch(f"/api/grades/{grade_id}/", {"score": "20.50"}, format="json").status_code, 200)
        self.assertEqual(self.api.get("/api/dashboard/").data["disciplines"][0]["earned"], "20.50")
        self.assertEqual(self.api.delete(f"/api/grades/{grade_id}/").status_code, 204)
        self.assertEqual(Decimal(self.api.get("/api/dashboard/").data["disciplines"][0]["earned"]), 0)

    def test_zero_is_a_real_result(self):
        self.assertEqual(self.add_grade("0.00").status_code, 201)
        self.assertEqual(Grade.objects.get(assignment=self.work).score, Decimal("0.00"))

    def test_result_cannot_exceed_work_maximum(self):
        self.assertEqual(self.add_grade("25.01").status_code, 400)
        self.assertFalse(Grade.objects.filter(assignment=self.work).exists())

    def test_maximum_cannot_drop_below_existing_result(self):
        self.add_grade()
        response = self.api.patch(f"/api/assignments/{self.work.pk}/", {"max_score": "10"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.work.refresh_from_db()
        self.assertEqual(self.work.max_score, Decimal("25"))

    def test_discipline_budget_is_one_hundred_points(self):
        self.assertEqual(self.api.post("/api/assignments/", self.payload(max_score="75.00"), format="json").status_code, 201)
        response = self.api.post("/api/assignments/", self.payload(title="Лишний балл", max_score="0.01"), format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Assignment.objects.filter(owner=self.user).count(), 2)

    def test_ungraded_tasks_do_not_consume_points(self):
        response = self.api.post("/api/assignments/", self.payload(max_score=None), format="json")
        self.assertEqual(response.status_code, 201, response.data)

    def test_one_result_per_work_and_no_future_result(self):
        self.add_grade()
        self.assertEqual(self.add_grade().status_code, 400)
        self.api.delete(f"/api/grades/{Grade.objects.get(assignment=self.work).pk}/")
        response = self.api.post("/api/grades/", {"assignment": str(self.work.pk), "score": "5", "received_on": str(timezone.localdate()+timedelta(days=1))}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_completed_tasks_are_never_overdue(self):
        for status in ("todo", "in_progress", "done"):
            Assignment.objects.create(owner=self.user, discipline=self.subject, title=status, status=status, deadline=timezone.now()-timedelta(days=1))
        data = self.api.get("/api/dashboard/").data
        self.assertEqual(data["overdue_count"], 2)
        self.assertEqual(data["completed_count"], 1)
        filtered = self.api.get("/api/assignments/?deadline=overdue").data
        self.assertEqual(len(filtered), 2)

    def test_assignment_filters_and_sorting(self):
        self.api.post("/api/assignments/", self.payload(title="Алгоритмы", status="in_progress"), format="json")
        rows = self.api.get("/api/assignments/?status=in_progress&q=Алго&ordering=title").data
        self.assertEqual([row["title"] for row in rows], ["Алгоритмы"])
        self.assertEqual(self.api.get("/api/assignments/?status=invalid").status_code, 400)

    def test_semester_date_order_is_validated(self):
        response = self.api.post("/api/semesters/", {"name":"Ошибочный", "starts_on":"2026-12-01", "ends_on":"2026-01-01", "course":1}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_semester_filter_keeps_old_results_separate(self):
        self.add_grade()
        second = Semester.objects.create(owner=self.user, name="Другой", starts_on="2025-01-01", ends_on="2025-06-30")
        Discipline.objects.create(owner=self.user, semester=second, name="Другой предмет")
        data = self.api.get(f"/api/dashboard/?semester={second.pk}").data
        self.assertEqual(data["discipline_count"], 1)
        self.assertEqual(Decimal(data["disciplines"][0]["earned"]), 0)


class AttendanceRulesTests(StudyTestCase):
    def record(self, status, days=1, subject=None):
        return Attendance.objects.create(owner=self.user, discipline=subject or self.subject, occurred_at=timezone.now()-timedelta(days=days), status=status)

    def test_medical_excuse_is_excluded_from_denominator(self):
        for index,status in enumerate(("present","present","absent","excused","excused"), 1):
            self.record(status, index)
        result = self.api.get("/api/dashboard/").data["attendance"]
        self.assertEqual(result["percent"], 66.7)
        self.assertEqual(result["counted"], 3)
        self.assertEqual(result["excused"], 2)

    def test_only_excused_or_no_records_has_no_percentage(self):
        self.assertIsNone(self.api.get("/api/dashboard/").data["attendance"]["percent"])
        self.record("excused")
        self.assertIsNone(self.api.get("/api/dashboard/").data["attendance"]["percent"])

    def test_marking_certificate_recalculates_attendance_without_penalty(self):
        self.record("present", 1)
        absence = self.record("absent", 2)
        self.assertEqual(self.api.get("/api/dashboard/").data["attendance"]["percent"], 50)
        response = self.api.patch(f"/api/attendance/{absence.pk}/", {"status":"excused"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.api.get("/api/dashboard/").data["attendance"]["percent"], 100)

    def test_semester_percentage_is_weighted_by_lesson_counts(self):
        second = Discipline.objects.create(owner=self.user, semester=self.semester, name="Физика")
        self.record("present", 1)
        self.record("absent", 2)
        for index in range(10): self.record("present" if index<9 else "absent", index+3, second)
        self.assertEqual(self.api.get("/api/dashboard/").data["attendance"]["percent"], 83.3)

    def test_future_attendance_and_duplicate_lesson_rejected(self):
        payload = {"discipline":str(self.subject.pk), "occurred_at":(timezone.now()+timedelta(days=1)).isoformat(), "status":"present"}
        self.assertEqual(self.api.post("/api/attendance/", payload, format="json").status_code, 400)
        payload["occurred_at"] = (timezone.now()-timedelta(hours=1)).isoformat()
        self.assertEqual(self.api.post("/api/attendance/", payload, format="json").status_code, 201)
        self.assertEqual(self.api.post("/api/attendance/", payload, format="json").status_code, 400)
