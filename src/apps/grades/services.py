from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from apps.assignments.enums import AssignmentStatus
from apps.assignments.models import Assignment
from apps.grades.models import Grade


@transaction.atomic
def save_grade(*, user, data, instance=None):
    from django.shortcuts import get_object_or_404

    obj = get_object_or_404(Grade.objects.filter(owner=user), pk=instance.pk) if instance else Grade(owner=user)
    assignment = data.get("assignment", obj.assignment if instance else None)
    if assignment is None:
        raise ValidationError({"assignment": "Выберите работу."})
    assignment = get_object_or_404(Assignment.objects.select_for_update().filter(owner=user), pk=assignment.pk)
    for key, value in data.items():
        setattr(obj, key, value)
    obj.assignment = assignment
    if obj.received_on > timezone.localdate():
        raise ValidationError({"received_on": "Дата результата не может быть в будущем."})
    obj.full_clean()
    obj.save()
    if assignment.status != AssignmentStatus.DONE:
        assignment.status = AssignmentStatus.DONE
        assignment.save(update_fields=["status", "updated_at"])
    return obj


def delete_grade(*, user, instance):
    Grade.objects.get(pk=instance.pk, owner=user).delete()
