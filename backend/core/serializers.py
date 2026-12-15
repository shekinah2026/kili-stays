from django.contrib.auth import get_user_model
from rest_framework import serializers
from .models import AuditLog

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = User
        fields = ["id", "username", "email", "password", "role", "phone_number", "nida_or_id_number"]

    def validate_role(self, value):
        if value == User.Role.ADMIN:
            raise serializers.ValidationError("Self-registration as ADMIN is not allowed.")
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "role", "phone_number", "nida_or_id_number", "is_kyc_verified"]
        read_only_fields = ["id", "role", "is_kyc_verified"]


class AuditLogSerializer(serializers.ModelSerializer):
    actor_username = serializers.CharField(source="actor.username", read_only=True, default="SYSTEM")

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "actor",
            "actor_username",
            "actor_role",
            "action",
            "entity_type",
            "entity_id",
            "old_state",
            "new_state",
            "outcome",
            "metadata",
            "created_at",
        ]