from django.db.models import Count, Q
from apps.attendance.enums import AttendanceStatus
from apps.attendance.models import Attendance


def records(*, user, semester=None, discipline=None):
    queryset = Attendance.objects.filter(owner=user).select_related("discipline")
    if semester:
        queryset = queryset.filter(discipline__semester_id=semester)
    if discipline:
        queryset = queryset.filter(discipline_id=discipline)
    return queryset


def statistics(queryset):
    counts = queryset.aggregate(
        present=Count("id", filter=Q(status=AttendanceStatus.PRESENT)),
        absent=Count("id", filter=Q(status=AttendanceStatus.ABSENT)),
        excused=Count("id", filter=Q(status=AttendanceStatus.EXCUSED)),
    )
    denominator = counts["present"] + counts["absent"]
    return {**counts, "counted": denominator,
            "percent": round(counts["present"] / denominator * 100, 1) if denominator else None}
