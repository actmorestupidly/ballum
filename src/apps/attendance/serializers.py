from rest_framework import serializers
from apps.academics.models import Discipline
from apps.attendance import services
from apps.attendance.models import Attendance


class AttendanceSerializer(serializers.ModelSerializer):
    discipline_name = serializers.CharField(source="discipline.name", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Attendance
        fields = ["id", "discipline", "discipline_name", "occurred_at", "status", "status_label", "comment"]
        validators = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["discipline"].queryset = Discipline.objects.filter(owner=self.context["request"].user)

    def create(self, validated_data):
        return services.save_attendance(user=self.context["request"].user, data=validated_data)

    def update(self, instance, validated_data):
        return services.save_attendance(user=self.context["request"].user, data=validated_data, instance=instance)
