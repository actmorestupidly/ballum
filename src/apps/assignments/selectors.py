from datetime import timedelta
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from apps.academics.selectors import semester_filter
from apps.assignments.enums import AssignmentStatus
from apps.assignments.models import Assignment


def assignments(*, user, semester=None):
    queryset = Assignment.objects.filter(owner=user).select_related("discipline", "grade")
    return queryset.filter(discipline__semester_id=semester) if semester else queryset


def assignment_for_user(*, user, pk):
    return get_object_or_404(assignments(user=user), pk=pk)


def filtered_assignments(*, user, params):
    queryset = assignments(user=user, semester=semester_filter(params))
    if params.get("discipline"):
        pk = serializers.UUIDField().run_validation(params["discipline"])
        queryset = queryset.filter(discipline_id=pk)
    if params.get("status"):
        status = serializers.ChoiceField(choices=AssignmentStatus.choices).run_validation(params["status"])
        queryset = queryset.filter(status=status)
    if params.get("q"):
        queryset = queryset.filter(title__icontains=params["q"][:200])
    if params.get("deadline") == "overdue":
        queryset = queryset.exclude(status=AssignmentStatus.DONE).filter(deadline__lt=timezone.now())
    elif params.get("deadline") == "soon":
        queryset = queryset.exclude(status=AssignmentStatus.DONE).filter(deadline__gte=timezone.now(), deadline__lte=timezone.now() + timedelta(days=3))
    ordering = {"deadline": "deadline", "-deadline": "-deadline", "newest": "-created_at", "title": "title"}.get(params.get("ordering"), "deadline")
    return queryset.order_by(ordering, "-created_at")
