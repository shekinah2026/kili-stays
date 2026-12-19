from datetime import date, timedelta
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsTenant, IsLandlord
from core.services import log_audit
from properties.models import Property
from .models import RentalApplication, RentalAgreement
from .serializers import RentalApplicationSerializer, RentalAgreementSerializer


class RentalApplicationListCreateView(generics.ListCreateAPIView):
    serializer_class = RentalApplicationSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsTenant()]
        return super().get_permissions()

    def get_queryset(self):
        user = self.request.user
        qs = RentalApplication.objects.select_related("property", "tenant")
        if user.role == "TENANT":
            return qs.filter(tenant=user).order_by("-created_at")
        if user.role == "LANDLORD":
            return qs.filter(property__landlord=user).order_by("-created_at")
        return qs.order_by("-created_at")

    @transaction.atomic
    def perform_create(self, serializer):
        prop = get_object_or_404(
            Property,
            pk=self.request.data.get("property"),
            status__in=[Property.Status.PUBLISHED, Property.Status.AVAILABLE],
        )
        app = serializer.save(
            tenant=self.request.user,
            property=prop,
            status=RentalApplication.Status.APPROVED,
        )

        start_dt = app.intended_move_in or date.today()
        end_dt = start_dt + timedelta(days=30 * app.proposed_months)
        terms = (
            f"Mkataba wa upangaji wa Kilimanjaro Stays kwa {prop.title} "
            f"kuanzia {start_dt} hadi {end_dt}."
        )

        agreement, created = RentalAgreement.objects.get_or_create(
            application=app,
            defaults={
                "property": prop,
                "landlord": prop.landlord,
                "tenant": self.request.user,
                "start_date": start_dt,
                "end_date": end_dt,
                "monthly_rent_tzs": prop.monthly_rent_tzs,
                "terms_text": terms,
                "status": RentalAgreement.Status.PENDING_SIGNATURES,
            },
        )

        log_audit(
            actor=self.request.user,
            action="RENTAL_APPLICATION_SUBMITTED_AND_LEASE_CREATED",
            entity_type="RentalApplication",
            entity_id=app.id,
            new_state=app.status,
            outcome="SUCCESS",
            metadata={
                "property_id": str(prop.id),
                "agreement_id": str(agreement.id),
                "agreement_created": created,
                "intended_move_in": str(app.intended_move_in),
            },
        )


class LandlordApplicationDecisionView(APIView):
    permission_classes = [IsLandlord]

    @transaction.atomic
    def post(self, request, pk):
        app = get_object_or_404(
            RentalApplication.objects.select_related("property", "tenant"),
            pk=pk,
            property__landlord=request.user,
        )
        decision = request.data.get("decision")  # "APPROVE" au "REJECT"
        old_state = app.status

        if decision == "REJECT":
            app.status = RentalApplication.Status.REJECTED
            app.save(update_fields=["status"])
            log_audit(
                actor=request.user,
                action="RENTAL_APPLICATION_REJECTED",
                entity_type="RentalApplication",
                entity_id=app.id,
                old_state=old_state,
                new_state=app.status,
                outcome="SUCCESS",
            )
            return Response(RentalApplicationSerializer(app).data)

        if decision == "APPROVE":
            app.status = RentalApplication.Status.APPROVED
            app.save(update_fields=["status"])

            start_dt = app.intended_move_in or date.today()
            end_dt = start_dt + timedelta(days=30 * app.proposed_months)
            terms = request.data.get(
                "terms_text",
                f"Mkataba wa upangaji wa Kilimanjaro Stays kwa {app.property.title} kuanzia {start_dt} hadi {end_dt}.",
            )

            agreement, created = RentalAgreement.objects.get_or_create(
                application=app,
                defaults={
                    "property": app.property,
                    "landlord": request.user,
                    "tenant": app.tenant,
                    "start_date": start_dt,
                    "end_date": end_dt,
                    "monthly_rent_tzs": app.property.monthly_rent_tzs,
                    "terms_text": terms,
                    "status": RentalAgreement.Status.PENDING_SIGNATURES,
                },
            )
            log_audit(
                actor=request.user,
                action="RENTAL_APPLICATION_APPROVED",
                entity_type="RentalApplication",
                entity_id=app.id,
                old_state=old_state,
                new_state=app.status,
                outcome="SUCCESS",
                metadata={"agreement_id": str(agreement.id), "created": created},
            )
            return Response(
                {
                    "application": RentalApplicationSerializer(app).data,
                    "agreement": RentalAgreementSerializer(agreement).data,
                }
            )

        return Response(
            {"detail": "Tumia decision='APPROVE' au 'REJECT'."},
            status=status.HTTP_400_BAD_REQUEST,
        )


class RentalAgreementListView(generics.ListAPIView):
    serializer_class = RentalAgreementSerializer

    def get_queryset(self):
        user = self.request.user
        qs = RentalAgreement.objects.select_related("property", "landlord", "tenant")
        if user.role == "TENANT":
            return qs.filter(tenant=user).order_by("-created_at")
        if user.role == "LANDLORD":
            return qs.filter(landlord=user).order_by("-created_at")
        return qs.order_by("-created_at")


class SignAgreementView(APIView):
    def post(self, request, pk):
        agreement = get_object_or_404(RentalAgreement, pk=pk)
        user = request.user
        now = timezone.now()
        old_state = agreement.status

        if user == agreement.tenant:
            agreement.tenant_signed_at = agreement.tenant_signed_at or now
            signer_role = "TENANT"
        elif user == agreement.landlord:
            agreement.landlord_signed_at = agreement.landlord_signed_at or now
            signer_role = "LANDLORD"
        else:
            log_audit(
                actor=user,
                action="AGREEMENT_SIGN_ATTEMPT",
                entity_type="RentalAgreement",
                entity_id=agreement.id,
                old_state=old_state,
                new_state=agreement.status,
                outcome="DENIED",
            )
            return Response(
                {"detail": "Huna ruhusa ya kusaini mkataba huu."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if agreement.tenant_signed_at and agreement.landlord_signed_at:
            agreement.status = RentalAgreement.Status.ACTIVE
            agreement.property.status = Property.Status.OCCUPIED
            agreement.property.save(update_fields=["status", "updated_at"])

        agreement.save()
        log_audit(
            actor=user,
            action="AGREEMENT_SIGNED",
            entity_type="RentalAgreement",
            entity_id=agreement.id,
            old_state=old_state,
            new_state=agreement.status,
            outcome="SUCCESS",
            metadata={"signer_role": signer_role},
        )
        return Response(RentalAgreementSerializer(agreement, context={"request": request}).data)


class UploadAgreementDocumentView(APIView):
    permission_classes = [IsLandlord]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, pk):
        agreement = get_object_or_404(RentalAgreement, pk=pk, landlord=request.user)
        file_obj = request.FILES.get("lease_document")
        if not file_obj:
            return Response(
                {"detail": "Tafadhali chagua faili la mkataba (PDF au Word)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        agreement.lease_document = file_obj
        agreement.save(update_fields=["lease_document"])

        log_audit(
            actor=request.user,
            action="AGREEMENT_DOCUMENT_UPLOADED",
            entity_type="RentalAgreement",
            entity_id=agreement.id,
            old_state=agreement.status,
            new_state=agreement.status,
            outcome="SUCCESS",
        )
        return Response(RentalAgreementSerializer(agreement, context={"request": request}).data)
