from rest_framework import serializers
from .models import SmartAccessGrant, SmartAccessLog


class SmartAccessGrantSerializer(serializers.ModelSerializer):
    property_title = serializers.CharField(source="agreement.property.title", read_only=True)
    tenant_username = serializers.CharField(source="tenant.username", read_only=True)

    class Meta:
        model = SmartAccessGrant
        fields = [
            "id",
            "agreement",
            "property_title",
            "tenant",
            "tenant_username",
            "mock_device_id",
            "pin_code",
            "valid_from",
            "valid_until",
            "status",
        ]
        read_only_fields = ["id", "tenant", "pin_code", "status"]


class SmartAccessLogSerializer(serializers.ModelSerializer):
    actor_username = serializers.CharField(source="actor.username", read_only=True)

    class Meta:
        model = SmartAccessLog
        fields = [
            "id",
            "grant",
            "actor",
            "actor_username",
            "action",
            "was_granted",
            "reason",
            "timestamp",
        ]