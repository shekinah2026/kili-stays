from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsLandlord, IsAdmin
from core.services import log_audit
from .models import Property, PropertyMedia
from .serializers import PropertySerializer, PropertyMediaSerializer


class PropertyListCreateView(generics.ListCreateAPIView):
    serializer_class = PropertySerializer

    def get_permissions(self):
        if self.request.method == "GET":
            return [permissions.AllowAny()]
        return [IsLandlord()]

    def get_queryset(self):
        user = self.request.user
        qs = Property.objects.select_related("landlord").prefetch_related("media")

        if user.is_authenticated and user.role == "ADMIN":
            status_param = self.request.query_params.get("status")
            if status_param:
                qs = qs.filter(status=status_param)
        elif user.is_authenticated and user.role == "LANDLORD" and self.request.query_params.get("mine") == "true":
            qs = qs.filter(landlord=user)
        else:
            qs = qs.filter(status__in=[Property.Status.PUBLISHED, Property.Status.AVAILABLE])

        city = self.request.query_params.get("city")
        district = self.request.query_params.get("district")
        property_type = self.request.query_params.get("property_type")
        bedrooms = self.request.query_params.get("bedrooms")
        min_rent = self.request.query_params.get("min_rent")
        max_rent = self.request.query_params.get("max_rent")
        search = self.request.query_params.get("search")

        if city:
            qs = qs.filter(city__iexact=city)
        if district:
            qs = qs.filter(district__icontains=district)
        if property_type:
            qs = qs.filter(property_type=property_type)
        if bedrooms:
            qs = qs.filter(bedrooms__gte=bedrooms)
        if min_rent:
            qs = qs.filter(monthly_rent_tzs__gte=min_rent)
        if max_rent:
            qs = qs.filter(monthly_rent_tzs__lte=max_rent)
        if search:
            qs = qs.filter(
                Q(title__icontains=search)
                | Q(description__icontains=search)
                | Q(ward_or_street__icontains=search)
                | Q(district__icontains=search)
            )

        return qs.order_by("-created_at")

    def perform_create(self, serializer):
        prop = serializer.save(landlord=self.request.user, status=Property.Status.DRAFT)
        log_audit(
            actor=self.request.user,
            action="PROPERTY_CREATED",
            entity_type="Property",
            entity_id=prop.id,
            new_state=prop.status,
            outcome="SUCCESS",
            metadata={"title": prop.title, "city": prop.city, "monthly_rent_tzs": str(prop.monthly_rent_tzs)},
        )


class PropertyDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = PropertySerializer
    queryset = Property.objects.select_related("landlord").prefetch_related("media")

    def get_permissions(self):
        if self.request.method == "GET":
            return [permissions.AllowAny()]
        return [IsLandlord()]

    def perform_update(self, serializer):
        prop = self.get_object()
        if prop.landlord != self.request.user:
            self.permission_denied(self.request, message="Unaweza kuhariri nyumba yako pekee.")
        old_status = prop.status
        updated = serializer.save()
        log_audit(
            actor=self.request.user,
            action="PROPERTY_UPDATED",
            entity_type="Property",
            entity_id=updated.id,
            old_state=old_status,
            new_state=updated.status,
            outcome="SUCCESS",
        )


class PropertyMediaUploadView(APIView):
    permission_classes = [IsLandlord]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, pk):
        prop = get_object_or_404(Property, pk=pk, landlord=request.user)
        files = request.FILES.getlist("files") or ([request.FILES["file"]] if "file" in request.FILES else [])
        if not files:
            return Response({"detail": "Chagua angalau picha moja (file au files)."}, status=status.HTTP_400_BAD_REQUEST)

        room_label = request.data.get("room_label", PropertyMedia.RoomLabel.EXTERIOR)
        media_type = request.data.get("media_type", PropertyMedia.MediaType.IMAGE)
        is_cover_raw = str(request.data.get("is_cover", "false")).lower() in ("true", "1", "yes")

        created_items = []
        for idx, f in enumerate(files):
            make_cover = is_cover_raw and idx == 0
            if make_cover:
                PropertyMedia.objects.filter(property=prop, is_cover=True).update(is_cover=False)
            media = PropertyMedia.objects.create(
                property=prop,
                file=f,
                media_type=media_type,
                room_label=room_label,
                is_cover=make_cover or (not PropertyMedia.objects.filter(property=prop, is_cover=True).exists() and idx == 0),
            )
            created_items.append(media)
            log_audit(
                actor=request.user,
                action="PROPERTY_MEDIA_UPLOADED",
                entity_type="Property",
                entity_id=prop.id,
                old_state=prop.status,
                new_state=prop.status,
                outcome="SUCCESS",
                metadata={"media_id": str(media.id), "room_label": media.room_label, "media_type": media.media_type},
            )

        return Response(PropertyMediaSerializer(created_items, many=True).data, status=status.HTTP_201_CREATED)


class PropertySubmitForReviewView(APIView):
    permission_classes = [IsLandlord]

    def post(self, request, pk):
        prop = get_object_or_404(Property, pk=pk, landlord=request.user)
        old_state = prop.status
        prop.status = Property.Status.PENDING_REVIEW
        prop.save(update_fields=["status", "updated_at"])
        log_audit(
            actor=request.user,
            action="PROPERTY_SUBMITTED_FOR_VERIFICATION",
            entity_type="Property",
            entity_id=prop.id,
            old_state=old_state,
            new_state=prop.status,
            outcome="SUCCESS",
        )
        return Response(PropertySerializer(prop).data)


class AdminPropertyDecisionView(APIView):
    permission_classes = [IsAdmin]

    def post(self, request, pk):
        prop = get_object_or_404(Property, pk=pk)
        decision = request.data.get("decision")
        reason = request.data.get("reason", "")
        old_state = prop.status

        if decision == "APPROVE":
            prop.is_ownership_verified = True
            prop.status = Property.Status.PUBLISHED
            action = "PROPERTY_APPROVED_AND_PUBLISHED"
        elif decision == "REJECT":
            prop.status = Property.Status.REJECTED
            action = "PROPERTY_REJECTED"
        else:
            return Response({"detail": "Tumia decision='APPROVE' au 'REJECT'."}, status=status.HTTP_400_BAD_REQUEST)

        prop.save(update_fields=["is_ownership_verified", "status", "updated_at"])
        log_audit(
            actor=request.user,
            action=action,
            entity_type="Property",
            entity_id=prop.id,
            old_state=old_state,
            new_state=prop.status,
            outcome="SUCCESS",
            metadata={"reason": reason},
        )
        return Response(PropertySerializer(prop).data)