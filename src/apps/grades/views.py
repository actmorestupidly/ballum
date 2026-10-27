from rest_framework import serializers
from rest_framework.viewsets import ModelViewSet
from apps.academics.selectors import semester_filter
from apps.grades import selectors, services
from apps.grades.serializers import GradeSerializer


class GradeViewSet(ModelViewSet):
    serializer_class = GradeSerializer
    def get_queryset(self):
        discipline = self.request.query_params.get("discipline")
        if discipline:
            discipline = serializers.UUIDField().run_validation(discipline)
        return selectors.grades(user=self.request.user, semester=semester_filter(self.request.query_params), discipline=discipline)

    def perform_destroy(self, instance):
        services.delete_grade(user=self.request.user, instance=instance)
