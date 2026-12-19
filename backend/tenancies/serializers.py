from rest_framework import serializers
from .models import RentalApplication, RentalAgreement


class RentalApplicationSerializer(serializers.ModelSerializer):
    tenant_username = serializers.CharField(source="tenant.username", read_only=True)
    property_title = serializers.CharField(source="property.title", read_only=True)

    class Meta:
        model = RentalApplication
        fields = [
            "id",
            "property",
            "property_title",
            "tenant",
            "tenant_username",
            "intended_move_in",
            "proposed_months",
            "message",
            "status",
            "created_at",
        ]
        read_only_fields = ["id", "tenant", "status", "created_at"]


class RentalAgreementSerializer(serializers.ModelSerializer):
    property_title = serializers.CharField(source="property.title", read_only=True)
    landlord_username = serializers.CharField(source="landlord.username", read_only=True)
    tenant_username = serializers.CharField(source="tenant.username", read_only=True)

    class Meta:
        model = RentalAgreement
        fields = [
            "id",
            "application",
            "property",
            "property_title",
            "landlord",
            "landlord_username",
            "tenant",
            "tenant_username",
            "start_date",
            "end_date",
            "monthly_rent_tzs",
            "terms_text",
            "lease_document",
            "tenant_signed_at",
            "landlord_signed_at",
            "status",
        ]
        read_only_fields = [
            "id",
            "application",
            "property",
            "landlord",
            "tenant",
            "monthly_rent_tzs",
            "lease_document",
            "tenant_signed_at",
            "landlord_signed_at",
            "status",
        ]
