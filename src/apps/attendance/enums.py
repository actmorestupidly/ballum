from django.db import models


class AttendanceStatus(models.TextChoices):
    PRESENT = "present", "Присутствовал"
    ABSENT = "absent", "Пропуск"
    EXCUSED = "excused", "Пропуск со справкой"
