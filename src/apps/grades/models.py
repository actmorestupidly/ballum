from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from core.models import OwnedModel


class Grade(OwnedModel):
    owner_relation_fields = ("assignment",)
    assignment = models.OneToOneField("assignments.Assignment", on_delete=models.CASCADE, related_name="grade")
    score = models.DecimalField(max_digits=5, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(100)])
    received_on = models.DateField()
    comment = models.TextField(blank=True, max_length=2000)

    class Meta:
        ordering = ["-received_on", "-created_at"]
        constraints = [models.CheckConstraint(condition=models.Q(score__gte=0, score__lte=100), name="grade_score_range")]

    def clean(self):
        super().clean()
        if self.assignment_id and (self.assignment.max_score is None or self.score > self.assignment.max_score):
            raise ValidationError({"score": "Балл не может превышать максимум работы. Укажите максимум в задании."})
