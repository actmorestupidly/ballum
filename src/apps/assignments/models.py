from decimal import Decimal
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.utils import timezone
from apps.assignments.enums import AssignmentStatus, WorkKind
from core.models import OwnedModel


class Assignment(OwnedModel):
    owner_relation_fields = ("discipline",)
    discipline = models.ForeignKey("academics.Discipline", on_delete=models.CASCADE, related_name="assignments")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, max_length=5000)
    kind = models.CharField(max_length=20, choices=WorkKind.choices, default=WorkKind.HOMEWORK)
    max_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal("0.01")), MaxValueValidator(100)])
    deadline = models.DateTimeField(null=True, blank=True, db_index=True)
    status = models.CharField(max_length=20, choices=AssignmentStatus.choices, default=AssignmentStatus.TODO, db_index=True)

    class Meta:
        ordering = [models.F("deadline").asc(nulls_last=True), "-created_at"]
        constraints = [models.CheckConstraint(condition=models.Q(max_score__isnull=True) | (models.Q(max_score__gt=0) & models.Q(max_score__lte=100)), name="assignment_max_score_range")]

    @property
    def is_overdue(self):
        return self.status != AssignmentStatus.DONE and self.deadline is not None and self.deadline < timezone.now()

    def __str__(self):
        return self.title
