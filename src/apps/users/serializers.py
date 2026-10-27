from rest_framework import serializers

from apps.users.models import User


class RegisterSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)


class UserSerializer(serializers.ModelSerializer):
    group_name = serializers.CharField(source="study_profile.group_name", read_only=True)
    course = serializers.IntegerField(source="study_profile.course", read_only=True)

    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name", "timezone", "group_name", "course"]


class ProfileSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150, allow_blank=True)
    timezone = serializers.CharField(max_length=64)
    group_name = serializers.CharField(max_length=80, allow_blank=True)
    course = serializers.IntegerField(min_value=1, max_value=8)


class ResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField(max_length=100)
    token = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)
