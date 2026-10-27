from django.db import transaction
from apps.academics.models import Discipline, Semester
from apps.academics.selectors import discipline_for_user, semester_for_user


@transaction.atomic
def save_semester(*, user, data, instance=None):
    obj = semester_for_user(user=user, pk=instance.pk) if instance else Semester(owner=user)
    for key, value in data.items():
        setattr(obj, key, value)
    obj.full_clean()
    obj.save()
    return obj


@transaction.atomic
def save_discipline(*, user, data, instance=None):
    obj = discipline_for_user(user=user, pk=instance.pk) if instance else Discipline(owner=user)
    if "semester" in data:
        data = {**data, "semester": semester_for_user(user=user, pk=data["semester"].pk)}
    for key, value in data.items():
        setattr(obj, key, value)
    obj.full_clean()
    obj.save()
    return obj


def delete_semester(*, user, instance):
    semester_for_user(user=user, pk=instance.pk).delete()


def delete_discipline(*, user, instance):
    discipline_for_user(user=user, pk=instance.pk).delete()
