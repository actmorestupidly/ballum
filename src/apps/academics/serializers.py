from rest_framework import serializers
from apps.academics import services
from apps.academics.models import Discipline, Semester


class SemesterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Semester
        fields = ["id", "name", "course", "starts_on", "ends_on"]

    def create(self, validated_data):
        return services.save_semester(user=self.context["request"].user, data=validated_data)

    def update(self, instance, validated_data):
        return services.save_semester(user=self.context["request"].user, data=validated_data, instance=instance)


class DisciplineSerializer(serializers.ModelSerializer):
    class Meta:
        model = Discipline
        fields = ["id", "semester", "name", "teacher", "description"]
        validators = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["semester"].queryset = Semester.objects.filter(owner=self.context["request"].user)

    def create(self, validated_data):
        return services.save_discipline(user=self.context["request"].user, data=validated_data)

    def update(self, instance, validated_data):
        return services.save_discipline(user=self.context["request"].user, data=validated_data, instance=instance)
