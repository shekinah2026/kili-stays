import uuid
from django.conf import settings
from django.db import models
from properties.models import Property


class RentalApplication(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Submitted"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="applications")
    tenant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="applications")
    intended_move_in = models.DateField()
    proposed_months = models.PositiveSmallIntegerField(default=6)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SUBMITTED)
    created_at = models.DateTimeField(auto_now_add=True)


class RentalAgreement(models.Model):
    class Status(models.TextChoices):
        PENDING_SIGNATURES = "PENDING_SIGNATURES", "Pending Signatures"
        ACTIVE = "ACTIVE", "Active"
        MOVE_OUT_NOTICE = "MOVE_OUT_NOTICE", "Move-Out Notice Submitted"
        RENEWED = "RENEWED", "Renewed"
        ENDED = "ENDED", "Ended"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.OneToOneField(RentalApplication, on_delete=models.CASCADE, related_name="agreement")
    property = models.ForeignKey(Property, on_delete=models.PROTECT, related_name="agreements")
    landlord = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="landlord_agreements")
    tenant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="tenant_agreements")
    start_date = models.DateField()
    end_date = models.DateField()
    monthly_rent_tzs = models.DecimalField(max_digits=12, decimal_places=2)
    security_deposit_tzs = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    terms_text = models.TextField()
    lease_document = models.FileField(upload_to="agreements/", null=True, blank=True)
    tenant_signed_at = models.DateTimeField(null=True, blank=True)
    landlord_signed_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=25, choices=Status.choices, default=Status.PENDING_SIGNATURES)
    created_at = models.DateTimeField(auto_now_add=True)


class MoveOutSettlement(models.Model):
    class Status(models.TextChoices):
        INITIATED = "INITIATED", "Initiated"
        INSPECTED = "INSPECTED", "Inspected"
        SETTLED = "SETTLED", "Settled & Completed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    agreement = models.OneToOneField(RentalAgreement, on_delete=models.CASCADE, related_name="move_out_settlement")
    move_out_notice_date = models.DateField()
    agreed_handover_at = models.DateTimeField()
    termination_confirmed_by_landlord = models.BooleanField(default=False)
    inspection_completed = models.BooleanField(default=False)
    inspection_notes = models.TextField(blank=True)
    outstanding_rent_tzs = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    agreed_charges_tzs = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    deposit_refund_tzs = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.INITIATED)
    completed_at = models.DateTimeField(null=True, blank=True)
