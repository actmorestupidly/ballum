from django.db import models
from apps.attendance.enums import AttendanceStatus
from core.models import OwnedModel


class Attendance(OwnedModel):
    owner_relation_fields = ("discipline",)
    discipline = models.ForeignKey("academics.Discipline", on_delete=models.CASCADE, related_name="attendance_records")
    occurred_at = models.DateTimeField(db_index=True)
    status = models.CharField(max_length=16, choices=AttendanceStatus.choices)
    comment = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ["-occurred_at"]
        constraints = [models.UniqueConstraint(fields=["discipline", "occurred_at"], name="unique_discipline_lesson")]
