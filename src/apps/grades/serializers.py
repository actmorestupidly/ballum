from rest_framework import serializers
from apps.assignments.models import Assignment
from apps.grades import services
from apps.grades.models import Grade


class GradeSerializer(serializers.ModelSerializer):
    title = serializers.CharField(source="assignment.title", read_only=True)
    discipline_name = serializers.CharField(source="assignment.discipline.name", read_only=True)
    max_score = serializers.DecimalField(source="assignment.max_score", max_digits=5, decimal_places=2, read_only=True)
    kind_label = serializers.CharField(source="assignment.get_kind_display", read_only=True)

    class Meta:
        model = Grade
        fields = ["id", "assignment", "title", "discipline_name", "max_score", "kind_label", "score", "received_on", "comment"]
        extra_kwargs = {"assignment": {"validators": []}}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["assignment"].queryset = Assignment.objects.filter(owner=self.context["request"].user)

    def create(self, validated_data):
        return services.save_grade(user=self.context["request"].user, data=validated_data)

    def update(self, instance, validated_data):
        return services.save_grade(user=self.context["request"].user, data=validated_data, instance=instance)
