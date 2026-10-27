from rest_framework import serializers
from rest_framework.viewsets import ModelViewSet
from apps.academics.selectors import semester_filter
from apps.attendance import selectors, services
from apps.attendance.serializers import AttendanceSerializer


class AttendanceViewSet(ModelViewSet):
    serializer_class = AttendanceSerializer
    def get_queryset(self):
        discipline = self.request.query_params.get("discipline")
        if discipline:
            discipline = serializers.UUIDField().run_validation(discipline)
        return selectors.records(user=self.request.user, semester=semester_filter(self.request.query_params), discipline=discipline)

    def perform_destroy(self, instance):
        services.delete_attendance(user=self.request.user, instance=instance)
