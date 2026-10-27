from decimal import Decimal
from django.db.models import Sum
from apps.grades.models import Grade


def grades(*, user, semester=None, discipline=None):
    queryset = Grade.objects.filter(owner=user).select_related("assignment__discipline")
    if semester:
        queryset = queryset.filter(assignment__discipline__semester_id=semester)
    if discipline:
        queryset = queryset.filter(assignment__discipline_id=discipline)
    return queryset


def discipline_progress(*, user, discipline):
    queryset = grades(user=user, discipline=discipline.pk)
    totals = queryset.aggregate(earned=Sum("score"), assessed_max=Sum("assignment__max_score"))
    earned = totals["earned"] or Decimal("0")
    maximum = totals["assessed_max"] or Decimal("0")
    planned = discipline.assignments.aggregate(total=Sum("max_score"))["total"] or Decimal("0")
    return {"earned": earned, "assessed_max": maximum, "planned_max": planned,
            "progress": earned, "assessed_percent": round(earned / maximum * 100, 1) if maximum else None}
