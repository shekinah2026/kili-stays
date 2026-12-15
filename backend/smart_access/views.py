import random
from datetime import datetime, time
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsLandlord, IsTenant
from core.services import log_audit
from tenancies.models import RentalAgreement
from .models import SmartAccessGrant, SmartAccessLog
from .serializers import SmartAccessGrantSerializer, SmartAccessLogSerializer


class IssueMockAccessGrantView(APIView):
    """Landlord anaidhinisha digital access na mfumo unatengeneza mock PIN ndani ya kipindi cha mkataba."""
    permission_classes = [IsLandlord]

    def post(self, request):
        agreement = get_object_or_404(RentalAgreement, pk=request.data.get("agreement"), landlord=request.user)
        if agreement.status != RentalAgreement.Status.ACTIVE:
            return Response(
                {"detail": "Mkataba lazima uwe ACTIVE kabla ya kutoa smart access."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        tz = timezone.get_current_timezone()
        valid_from = timezone.make_aware(datetime.combine(agreement.start_date, time.min), tz)
        valid_until = timezone.make_aware(datetime.combine(agreement.end_date, time.max), tz)
        pin = f"{random.randint(100000, 999999)}"
        device_id = request.data.get("mock_device_id", f"KS-LOCK-{str(agreement.property.id)[:6].upper()}")

        grant, _ = SmartAccessGrant.objects.update_or_create(
            agreement=agreement,
            defaults={
                "tenant": agreement.tenant,
                "mock_device_id": device_id,
                "pin_code": pin,
                "valid_from": valid_from,
                "valid_until": valid_until,
                "status": SmartAccessGrant.Status.ACTIVE,
            },
        )
        log_audit(
            actor=request.user,
            action="MOCK_SMART_ACCESS_ISSUED",
            entity_type="SmartAccessGrant",
            entity_id=grant.id,
            new_state=grant.status,
            outcome="SUCCESS",
            metadata={"device_id": grant.mock_device_id, "agreement_id": str(agreement.id)},
        )
        return Response(SmartAccessGrantSerializer(grant).data, status=status.HTTP_201_CREATED)


class MyAccessGrantsView(generics.ListAPIView):
    serializer_class = SmartAccessGrantSerializer

    def get_queryset(self):
        user = self.request.user
        qs = SmartAccessGrant.objects.select_related("agreement__property", "tenant")
        if user.role == "TENANT":
            return qs.filter(tenant=user)
        if user.role == "LANDLORD":
            return qs.filter(agreement__landlord=user)
        return qs


class MockUnlockDoorView(APIView):
    """Mpangaji anajaribu kufungua mlango wa majaribio (mock) kwa PIN na muda halali wa mkataba."""
    permission_classes = [IsTenant]

    def post(self, request, pk):
        grant = get_object_or_404(SmartAccessGrant, pk=pk, tenant=request.user)
        provided_pin = str(request.data.get("pin_code", "")).strip()
        now = timezone.now()

        if grant.status != SmartAccessGrant.Status.ACTIVE:
            reason = f"Grant status is {grant.status}"
            granted = False
        elif not (grant.valid_from <= now <= grant.valid_until):
            reason = "Outside lawful rental agreement window"
            granted = False
        elif provided_pin != grant.pin_code:
            reason = "Invalid PIN code"
            granted = False
        else:
            reason = "Authorized mock unlock within lawful tenancy period"
            granted = True

        access_log = SmartAccessLog.objects.create(
            grant=grant,
            actor=request.user,
            action="MOCK_UNLOCK",
            was_granted=granted,
            reason=reason,
        )
        log_audit(
            actor=request.user,
            action="MOCK_DOOR_UNLOCK_ATTEMPT",
            entity_type="SmartAccessGrant",
            entity_id=grant.id,
            old_state=grant.status,
            new_state=grant.status,
            outcome="SUCCESS" if granted else "DENIED",
            metadata={"log_id": str(access_log.id), "reason": reason, "device_id": grant.mock_device_id},
        )
        return Response(
            {
                "granted": granted,
                "reason": reason,
                "log": SmartAccessLogSerializer(access_log).data,
            },
            status=status.HTTP_200_OK if granted else status.HTTP_403_FORBIDDEN,
        )


class SmartAccessLogListView(generics.ListAPIView):
    serializer_class = SmartAccessLogSerializer

    def get_queryset(self):
        user = self.request.user
        qs = SmartAccessLog.objects.select_related("grant__agreement__property", "actor")
        if user.role == "TENANT":
            return qs.filter(grant__tenant=user).order_by("-timestamp")
        if user.role == "LANDLORD":
            return qs.filter(grant__agreement__landlord=user).order_by("-timestamp")
        return qs.order_by("-timestamp")