import uuid
from django.db import models
from tenancies.models import RentalAgreement


class RentPayment(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        CONFIRMED = "CONFIRMED", "Confirmed"
        OVERDUE = "OVERDUE", "Overdue"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    agreement = models.ForeignKey(RentalAgreement, on_delete=models.CASCADE, related_name="payments")
    amount_tzs = models.DecimalField(max_digits=12, decimal_places=2)
    platform_commission_tzs = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    payment_method = models.CharField(max_length=30, default="MOCK_MOBILE_MONEY")
    reference_code = models.CharField(max_length=100, unique=True)
    receipt_number = models.CharField(max_length=50, unique=True)
    due_date = models.DateField()
    paid_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)


class RentReminderLog(models.Model):
    class ReminderType(models.TextChoices):
        DUE_APPROACHING = "DUE_APPROACHING", "Due Date Approaches"
        OVERDUE_NOTICE = "OVERDUE_NOTICE", "Overdue Notice"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    agreement = models.ForeignKey(RentalAgreement, on_delete=models.CASCADE, related_name="reminders")
    payment = models.ForeignKey(RentPayment, on_delete=models.SET_NULL, null=True, blank=True, related_name="reminders")
    reminder_type = models.CharField(max_length=25, choices=ReminderType.choices)
    channel = models.CharField(max_length=20, default="SYSTEM")
    message = models.TextField()
    sent_at = models.DateTimeField(auto_now_add=True)