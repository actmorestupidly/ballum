from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.academics import selectors as academic_queries
from apps.assignments import selectors as assignment_queries
from apps.assignments.enums import AssignmentStatus
from apps.attendance import selectors as attendance_queries
from apps.attendance.enums import AttendanceStatus
from apps.grades import selectors as grade_queries


def overview(*, user, semester=None):
    subjects = list(academic_queries.disciplines(user=user, semester=semester))
    tasks = assignment_queries.assignments(user=user, semester=semester)
    results = grade_queries.grades(user=user, semester=semester)
    visits = attendance_queries.records(user=user, semester=semester)
    scores = {row["assignment__discipline_id"]: row for row in results.values("assignment__discipline_id").annotate(earned=Sum("score"), assessed_max=Sum("assignment__max_score"))}
    task_totals = {row["discipline_id"]: row for row in tasks.order_by().values("discipline_id").annotate(planned_max=Sum("max_score"), active=Count("id", filter=~Q(status=AssignmentStatus.DONE)))}
    visit_totals = {row["discipline_id"]: row for row in visits.order_by().values("discipline_id").annotate(present=Count("id", filter=Q(status=AttendanceStatus.PRESENT)), absent=Count("id", filter=Q(status=AttendanceStatus.ABSENT)), excused=Count("id", filter=Q(status=AttendanceStatus.EXCUSED)))}
    cards = []
    for subject in subjects:
        score = scores.get(subject.pk, {})
        visits_for_subject = visit_totals.get(subject.pk, {})
        counted = visits_for_subject.get("present", 0) + visits_for_subject.get("absent", 0)
        earned = score.get("earned") or Decimal("0")
        maximum = score.get("assessed_max") or Decimal("0")
        cards.append({"subject": subject, "earned": earned, "progress": earned,
            "assessed_max": maximum, "assessed_percent": round(earned / maximum * 100, 1) if maximum else None,
            "planned_max": task_totals.get(subject.pk, {}).get("planned_max") or Decimal("0"),
            "active": task_totals.get(subject.pk, {}).get("active", 0),
            "attendance": round(visits_for_subject["present"] / counted * 100, 1) if counted else None,
            "present": visits_for_subject.get("present", 0), "absent": visits_for_subject.get("absent", 0),
            "excused": visits_for_subject.get("excused", 0)})
    active = tasks.exclude(status=AssignmentStatus.DONE)
    now = timezone.now()
    attendance = attendance_queries.statistics(visits)
    today = timezone.localdate()
    daily = {row["day"]: row for row in visits.filter(occurred_at__date__gte=today - timedelta(days=6)).annotate(day=TruncDate("occurred_at")).values("day").annotate(present=Count("id", filter=Q(status=AttendanceStatus.PRESENT)), absent=Count("id", filter=Q(status=AttendanceStatus.ABSENT)), excused=Count("id", filter=Q(status=AttendanceStatus.EXCUSED)))}
    week = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        entry = daily.get(day, {})
        present, absent = entry.get("present", 0), entry.get("absent", 0)
        week.append({"date": day, "present": present, "absent": absent, "excused": entry.get("excused", 0),
                     "percent": round(present / (present + absent) * 100) if present + absent else None})
    return {"discipline_cards": cards, "attendance_stats": attendance,
        "discipline_count": len(subjects), "active_count": active.count(),
        "overdue_count": active.filter(deadline__lt=now).count(),
        "completed_count": tasks.filter(status=AssignmentStatus.DONE).count(),
        "upcoming": active.filter(deadline__gte=now).order_by("deadline")[:5],
        "overdue": active.filter(deadline__lt=now).order_by("-deadline")[:3],
        "recent_grades": results[:5], "week": week}
