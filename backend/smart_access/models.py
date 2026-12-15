import uuid
from django.conf import settings
from django.db import models
from tenancies.models import RentalAgreement


class SmartAccessGrant(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        EXPIRED = "EXPIRED", "Expired"
        REVOKED_LAWFUL = "REVOKED_LAWFUL", "Revoked per Lawful Handover"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    agreement = models.OneToOneField(RentalAgreement, on_delete=models.CASCADE, related_name="access_grant")
    tenant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="access_grants")
    mock_device_id = models.CharField(max_length=64, default="KS-LOCK-001")
    pin_code = models.CharField(max_length=10)
    valid_from = models.DateTimeField()
    valid_until = models.DateTimeField()
    status = models.CharField(max_length=25, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)


class SmartAccessLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    grant = models.ForeignKey(SmartAccessGrant, on_delete=models.CASCADE, related_name="logs")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=30, default="MOCK_UNLOCK")
    was_granted = models.BooleanField(default=True)
    reason = models.CharField(max_length=150, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)


class SmartLockSecurityAlert(models.Model):
    class Severity(models.TextChoices):
        INFO = "INFO", "Info"
        WARNING = "WARNING", "Warning"
        CRITICAL = "CRITICAL", "Critical"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    grant = models.ForeignKey(SmartAccessGrant, on_delete=models.CASCADE, related_name="security_alerts")
    severity = models.CharField(max_length=15, choices=Severity.choices, default=Severity.WARNING)
    alert_type = models.CharField(max_length=60)
    details = models.TextField()
    resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)