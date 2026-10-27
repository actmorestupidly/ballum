from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from apps.academics.selectors import discipline_for_user
from apps.attendance.models import Attendance


@transaction.atomic
def save_attendance(*, user, data, instance=None):
    obj = get_object_or_404(Attendance.objects.filter(owner=user), pk=instance.pk) if instance else Attendance(owner=user)
    if "discipline" in data:
        data = {**data, "discipline": discipline_for_user(user=user, pk=data["discipline"].pk)}
    for key, value in data.items():
        setattr(obj, key, value)
    if obj.occurred_at > timezone.now():
        raise ValidationError({"occurred_at": "Отмечать посещение будущих занятий пока нельзя."})
    obj.full_clean()
    obj.save()
    return obj


def delete_attendance(*, user, instance):
    Attendance.objects.get(pk=instance.pk, owner=user).delete()
