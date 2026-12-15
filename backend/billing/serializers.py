from rest_framework import serializers
from .models import RentPayment


class RentPaymentSerializer(serializers.ModelSerializer):
    property_title = serializers.CharField(source="agreement.property.title", read_only=True)
    tenant_username = serializers.CharField(source="agreement.tenant.username", read_only=True)

    class Meta:
        model = RentPayment
        fields = [
            "id",
            "agreement",
            "property_title",
            "tenant_username",
            "amount_tzs",
            "payment_method",
            "reference_code",
            "receipt_number",
            "due_date",
            "paid_at",
            "status",
        ]
        read_only_fields = ["id", "receipt_number", "paid_at", "status"]