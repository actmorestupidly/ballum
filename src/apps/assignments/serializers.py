from rest_framework import serializers
from apps.academics.models import Discipline
from apps.assignments import services
from apps.assignments.models import Assignment


class AssignmentSerializer(serializers.ModelSerializer):
    discipline_name = serializers.CharField(source="discipline.name", read_only=True)
    kind_label = serializers.CharField(source="get_kind_display", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    is_overdue = serializers.BooleanField(read_only=True)

    class Meta:
        model = Assignment
        fields = ["id", "discipline", "discipline_name", "title", "description", "kind", "kind_label", "max_score", "deadline", "status", "status_label", "is_overdue"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["discipline"].queryset = Discipline.objects.filter(owner=self.context["request"].user)

    def create(self, validated_data):
        return services.save_assignment(user=self.context["request"].user, data=validated_data)

    def update(self, instance, validated_data):
        return services.save_assignment(user=self.context["request"].user, data=validated_data, instance=instance)
