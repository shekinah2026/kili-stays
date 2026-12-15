from rest_framework import serializers
from .models import Property, PropertyMedia


class PropertyMediaSerializer(serializers.ModelSerializer):
    room_label_display = serializers.CharField(source="get_room_label_display", read_only=True)

    class Meta:
        model = PropertyMedia
        fields = ["id", "file", "media_type", "room_label", "room_label_display", "is_cover"]
        read_only_fields = ["id"]


class PropertySerializer(serializers.ModelSerializer):
    landlord_username = serializers.CharField(source="landlord.username", read_only=True)
    property_type_display = serializers.CharField(source="get_property_type_display", read_only=True)
    media = PropertyMediaSerializer(many=True, read_only=True)

    class Meta:
        model = Property
        fields = [
            "id",
            "landlord",
            "landlord_username",
            "title",
            "description",
            "property_type",
            "property_type_display",
            "city",
            "district",
            "ward_or_street",
            "bedrooms",
            "bathrooms",
            "monthly_rent_tzs",
            "min_advance_months",
            "security_deposit_tzs",
            "rental_terms",
            "ownership_doc_ref",
            "is_ownership_verified",
            "status",
            "media",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "landlord", "is_ownership_verified", "status", "created_at", "updated_at"]