from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from apps.academics.models import Discipline
from apps.academics.selectors import discipline_for_user
from apps.assignments.models import Assignment


@transaction.atomic
def save_assignment(*, user, data, instance=None):
    obj = Assignment.objects.select_for_update().get(pk=instance.pk, owner=user) if instance else Assignment(owner=user)
    discipline = data.get("discipline", obj.discipline if instance else None)
    if discipline is None:
        raise ValidationError({"discipline": "Выберите дисциплину."})
    discipline = discipline_for_user(user=user, pk=discipline.pk)
    # Serializes all changes to the 100-point budget of this discipline.
    list(Discipline.objects.select_for_update().filter(owner=user, pk__in=sorted({discipline.pk, obj.discipline_id} - {None})).order_by("pk"))
    for key, value in data.items():
        setattr(obj, key, value)
    obj.discipline = discipline
    obj.full_clean()
    planned = Assignment.objects.filter(discipline=discipline).exclude(pk=obj.pk).aggregate(total=Sum("max_score"))["total"] or Decimal("0")
    if planned + (obj.max_score or Decimal("0")) > 100:
        raise ValidationError({"max_score": f"Сумма максимумов работ превышает 100 баллов. Доступно: {100 - planned}."})
    if instance and hasattr(obj, "grade"):
        if obj.max_score is None or obj.grade.score > obj.max_score:
            raise ValidationError({"max_score": "Максимум не может быть меньше уже полученного балла."})
    obj.save()
    return obj


def delete_assignment(*, user, instance):
    Assignment.objects.get(pk=instance.pk, owner=user).delete()
