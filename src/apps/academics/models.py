from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from core.models import OwnedModel


class StudyProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="study_profile")
    group_name = models.CharField(max_length=80, blank=True)
    course = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(8)])


class Semester(OwnedModel):
    name = models.CharField(max_length=100)
    course = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(8)])
    starts_on = models.DateField()
    ends_on = models.DateField()

    class Meta:
        ordering = ["-starts_on", "-created_at"]
        constraints = [models.CheckConstraint(condition=models.Q(ends_on__gte=models.F("starts_on")), name="semester_dates_order")]

    def __str__(self):
        return self.name


class Discipline(OwnedModel):
    owner_relation_fields = ("semester",)
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name="disciplines")
    name = models.CharField(max_length=150)
    teacher = models.CharField(max_length=150, blank=True)
    description = models.TextField(blank=True, max_length=3000)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["semester", "name"], name="unique_discipline_in_semester")]

    def __str__(self):
        return self.name
