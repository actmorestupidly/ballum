from django.shortcuts import get_object_or_404
from rest_framework.exceptions import ValidationError

from apps.academics.models import Discipline, Semester


def semesters(*, user):
    return Semester.objects.filter(owner=user)


def semester_for_user(*, user, pk):
    return get_object_or_404(semesters(user=user), pk=pk)


def disciplines(*, user, semester=None):
    queryset = Discipline.objects.filter(owner=user).select_related("semester")
    if semester:
        queryset = queryset.filter(semester_id=semester)
    return queryset


def discipline_for_user(*, user, pk):
    return get_object_or_404(disciplines(user=user), pk=pk)


def semester_filter(params):
    import uuid

    value = params.get("semester")
    if not value:
        return None
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValidationError({"semester": "Некорректный семестр."}) from exc
