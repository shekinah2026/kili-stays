import uuid
from django.conf import settings
from django.db import models


class Property(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PENDING_REVIEW = "PENDING_REVIEW", "Pending Review"
        PUBLISHED = "PUBLISHED", "Published"
        OCCUPIED = "OCCUPIED", "Occupied"
        AVAILABLE = "AVAILABLE", "Available"
        REJECTED = "REJECTED", "Rejected"

    class PropertyType(models.TextChoices):
        APARTMENT = "APARTMENT", "Apartment"
        STANDALONE = "STANDALONE", "Standalone House"
        ROOM = "ROOM", "Single / Master Room"
        COMMERCIAL = "COMMERCIAL", "Commercial Space"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    landlord = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="properties")
    title = models.CharField(max_length=200)
    description = models.TextField()
    property_type = models.CharField(max_length=20, choices=PropertyType.choices, default=PropertyType.APARTMENT)
    city = models.CharField(max_length=100, default="Dodoma")
    district = models.CharField(max_length=100)
    ward_or_street = models.CharField(max_length=150)
    bedrooms = models.PositiveSmallIntegerField(default=1)
    bathrooms = models.PositiveSmallIntegerField(default=1)
    monthly_rent_tzs = models.DecimalField(max_digits=12, decimal_places=2)
    min_advance_months = models.PositiveSmallIntegerField(default=3)
    security_deposit_tzs = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    rental_terms = models.TextField(blank=True)
    ownership_doc_ref = models.CharField(max_length=150, blank=True)
    is_ownership_verified = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class PropertyMedia(models.Model):
    class MediaType(models.TextChoices):
        IMAGE = "IMAGE", "Image"
        VIDEO = "VIDEO", "Video"

    class RoomLabel(models.TextChoices):
        EXTERIOR = "EXTERIOR", "Nje / Muonekano wa Nyumba"
        LIVING_ROOM = "LIVING_ROOM", "Sebule"
        MASTER_BEDROOM = "MASTER_BEDROOM", "Master Bedroom"
        BEDROOM = "BEDROOM", "Chumba cha Kulala"
        KITCHEN = "KITCHEN", "Jiko"
        BATHROOM = "BATHROOM", "Bafu / Choo"
        OTHER = "OTHER", "Sehemu Nyingine"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="media")
    file = models.FileField(upload_to="properties/media/")
    media_type = models.CharField(max_length=10, choices=MediaType.choices, default=MediaType.IMAGE)
    room_label = models.CharField(max_length=20, choices=RoomLabel.choices, default=RoomLabel.EXTERIOR)
    is_cover = models.BooleanField(default=False)
    uploaded_at = models.DateTimeField(auto_now_add=True)


class ViewingRequest(models.Model):
    class Status(models.TextChoices):
        REQUESTED = "REQUESTED", "Requested"
        CONFIRMED = "CONFIRMED", "Confirmed"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="viewing_requests")
    tenant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="viewing_requests")
    preferred_datetime = models.DateTimeField()
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.REQUESTED)
    created_at = models.DateTimeField(auto_now_add=True)