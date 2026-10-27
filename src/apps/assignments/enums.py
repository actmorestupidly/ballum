from django.db import models


class AssignmentStatus(models.TextChoices):
    TODO = "todo", "Не начато"
    IN_PROGRESS = "in_progress", "В процессе"
    DONE = "done", "Выполнено"


class WorkKind(models.TextChoices):
    HOMEWORK = "homework", "Домашнее задание"
    LAB = "lab", "Лабораторная"
    PRACTICAL = "practical", "Практическая"
    TEST = "test", "Тест"
    CONTROL = "control", "Контрольная"
    EXAM = "exam", "Экзамен"
    OTHER = "other", "Другое"
