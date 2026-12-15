import hashlib
import hmac
import json
import time
import uuid

from django.conf import settings
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
import requests
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import IsLandlord, IsTenant
from core.services import log_audit
from tenancies.models import RentalAgreement
from .models import RentPayment
from .serializers import RentPaymentSerializer


def _trivapesa_headers():
    return {
        "x-api-key": settings.TRIVAPESA_API_KEY,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def _normalize_tz_phone(phone: str) -> str:
    cleaned = "".join(ch for ch in (phone or "") if ch.isdigit())
    if cleaned.startswith("0") and len(cleaned) == 10:
        return "255" + cleaned[1:]
    return cleaned


def _verify_trivapesa_signature(raw_body: bytes, sig_header: str, secret: str, tolerance: int = 300) -> bool:
    if not secret or not sig_header:
        return False
    parts = {}
    for item in sig_header.split(","):
        if "=" in item:
            k, v = item.strip().split("=", 1)
            parts[k.strip()] = v.strip()
    try:
        timestamp = int(parts.get("t", "0"))
    except ValueError:
        return False
    v1 = parts.get("v1", "")
    if not timestamp or not v1:
        return False
    if abs(int(time.time()) - timestamp) > tolerance:
        return False

    signed_payload = f"{timestamp}.{raw_body.decode('utf-8')}".encode("utf-8")
    expected = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, v1)


def _mark_payment_confirmed(payment: RentPayment, actor=None, external_ref: str = ""):
    if external_ref and payment.reference_code != external_ref:
        payment.reference_code = external_ref
    if payment.status != RentPayment.Status.CONFIRMED:
        old_state = payment.status
        payment.status = RentPayment.Status.CONFIRMED
        payment.paid_at = timezone.now()
        payment.save(update_fields=["reference_code", "status", "paid_at"])
        log_audit(
            actor=actor,
            action="TRIVAPESA_PAYMENT_CONFIRMED",
            entity_type="RentPayment",
            entity_id=payment.id,
            old_state=old_state,
            new_state=payment.status,
            outcome="SUCCESS",
            metadata={
                "receipt_number": payment.receipt_number,
                "reference_code": payment.reference_code,
                "amount_tzs": str(payment.amount_tzs),
            },
        )


class RentPaymentListView(generics.ListAPIView):
    serializer_class = RentPaymentSerializer

    def get_queryset(self):
        user = self.request.user
        qs = RentPayment.objects.select_related("agreement__property", "agreement__tenant")
        if user.role == "TENANT":
            return qs.filter(agreement__tenant=user)
        if user.role == "LANDLORD":
            return qs.filter(agreement__landlord=user)
        return qs


class MockPaymentInitiateView(APIView):
    """Mpangaji anaanzisha malipo ya majaribio (mock/sandbox) na kupata record ya malipo."""
    permission_classes = [IsTenant]

    def post(self, request):
        agreement = get_object_or_404(RentalAgreement, pk=request.data.get("agreement"), tenant=request.user)
        amount_tzs = request.data.get("amount_tzs", agreement.monthly_rent_tzs)
        due_date = request.data.get("due_date", agreement.start_date)
        payment_method = request.data.get("payment_method", "MOCK_MOBILE_MONEY")
        ref_code = request.data.get("reference_code") or f"MOCK-{uuid.uuid4().hex[:10].upper()}"
        receipt_no = f"KS-RCPT-{uuid.uuid4().hex[:8].upper()}"

        payment = RentPayment.objects.create(
            agreement=agreement,
            amount_tzs=amount_tzs,
            payment_method=payment_method,
            reference_code=ref_code,
            receipt_number=receipt_no,
            due_date=due_date,
            status=RentPayment.Status.PENDING,
        )
        log_audit(
            actor=request.user,
            action="MOCK_PAYMENT_INITIATED",
            entity_type="RentPayment",
            entity_id=payment.id,
            new_state=payment.status,
            outcome="SUCCESS",
            metadata={"amount_tzs": str(payment.amount_tzs), "receipt_number": payment.receipt_number},
        )
        return Response(RentPaymentSerializer(payment).data, status=status.HTTP_201_CREATED)


class TrivaPesaCollectionView(APIView):
    """Mpangaji analipa kupitia TrivaPesa (USSD push Tanzania / TZS)."""
    permission_classes = [IsTenant]

    def post(self, request):
        if not settings.TRIVAPESA_API_KEY:
            return Response(
                {"detail": "TRIVAPESA_API_KEY haijawekwa kwenye backend settings."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        agreement = get_object_or_404(RentalAgreement, pk=request.data.get("agreement"), tenant=request.user)
        phone = _normalize_tz_phone(
            request.data.get("customer_phone") or getattr(request.user, "phone_number", "")
        )
        if not phone:
            return Response(
                {"detail": "Namba ya simu (customer_phone) inahitajika, mfano 255712345678."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        raw_amount = request.data.get("amount_tzs", agreement.monthly_rent_tzs)
        amount_value = int(float(raw_amount))
        due_date = request.data.get("due_date", agreement.start_date)
        external_id = f"KS-{uuid.uuid4().hex[:12].upper()}"
        receipt_no = f"KS-RCPT-{uuid.uuid4().hex[:8].upper()}"

        payload = {
            "amount": amount_value,
            "customer_phone": phone,
            "external_id": external_id,
            "customer_name": request.user.get_full_name() or request.user.username,
            "metadata": {
                "agreement_id": str(agreement.id),
                "property_title": agreement.property.title,
                "receipt_number": receipt_no,
            },
        }
        callback_url = request.data.get("callback_url") or settings.TRIVAPESA_WEBHOOK_URL
        if callback_url:
            payload["callback_url"] = callback_url

        url = f"{settings.TRIVAPESA_BASE_URL.rstrip('/')}/api/v1/payments/collections/tanzania"
        try:
            resp = requests.post(url, json=payload, headers=_trivapesa_headers(), timeout=25)
            body = resp.json() if resp.content else {}
        except requests.RequestException as exc:
            return Response(
                {"detail": f"Imeshindikana kuwasiliana na TrivaPesa: {str(exc)}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        if resp.status_code >= 400 or body.get("success") is False:
            return Response(
                {"detail": "TrivaPesa ilikataa ombi la malipo.", "provider_response": body},
                status=status.HTTP_400_BAD_REQUEST,
            )

        provider_data = body.get("data") if isinstance(body.get("data"), dict) else body
        trv_reference = provider_data.get("reference") or external_id

        payment = RentPayment.objects.create(
            agreement=agreement,
            amount_tzs=amount_value,
            payment_method="TRIVAPESA_MOBILE_MONEY",
            reference_code=trv_reference,
            receipt_number=receipt_no,
            due_date=due_date,
            status=RentPayment.Status.PENDING,
        )

        log_audit(
            actor=request.user,
            action="TRIVAPESA_COLLECTION_INITIATED",
            entity_type="RentPayment",
            entity_id=payment.id,
            new_state=payment.status,
            outcome="SUCCESS",
            metadata={
                "external_id": external_id,
                "trivapesa_reference": trv_reference,
                "amount_tzs": str(payment.amount_tzs),
                "customer_phone": phone,
            },
        )

        return Response(
            {
                "message": "Ombi la USSD push limetumwa kwenye simu ya mpangaji kupitia TrivaPesa.",
                "external_id": external_id,
                "trivapesa": provider_data,
                "payment": RentPaymentSerializer(payment).data,
            },
            status=status.HTTP_201_CREATED,
        )


class TrivaPesaStatusCheckView(APIView):
    """Inahakiki hali halisi ya muamala kutoka TrivaPesa na kuthibitisha malipo ikikamilika."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        payment = get_object_or_404(
            RentPayment.objects.select_related("agreement__tenant", "agreement__landlord", "agreement__property"),
            pk=pk,
        )
        user = request.user
        is_owner_tenant = user.role == "TENANT" and payment.agreement.tenant == user
        is_owner_landlord = user.role == "LANDLORD" and payment.agreement.landlord == user
        if not (is_owner_tenant or is_owner_landlord or user.role == "ADMIN"):
            return Response({"detail": "Huna ruhusa ya kukagua malipo haya."}, status=status.HTTP_403_FORBIDDEN)

        if not settings.TRIVAPESA_API_KEY:
            return Response(
                {"detail": "TRIVAPESA_API_KEY haijawekwa kwenye backend settings."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        ref = payment.reference_code
        url = f"{settings.TRIVAPESA_BASE_URL.rstrip('/')}/api/v1/transactions/{ref}"
        try:
            resp = requests.get(url, headers=_trivapesa_headers(), timeout=20)
            body = resp.json() if resp.content else {}
        except requests.RequestException as exc:
            return Response(
                {"detail": f"Hitilafu wakati wa kukagua hali TrivaPesa: {str(exc)}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        if resp.status_code >= 400:
            return Response(
                {"detail": "Imeshindikana kupata hali ya muamala TrivaPesa.", "provider_response": body},
                status=resp.status_code,
            )

        tx_data = body.get("data") if isinstance(body.get("data"), dict) else body
        tx_status = str(tx_data.get("status", "")).upper()
        if tx_status == "SUCCESS":
            _mark_payment_confirmed(payment, actor=user, external_ref=tx_data.get("reference") or ref)

        return Response(
            {
                "provider_status": tx_status,
                "provider_data": tx_data,
                "payment": RentPaymentSerializer(payment).data,
            }
        )


@method_decorator(csrf_exempt, name="dispatch")
class TrivaPesaWebhookView(APIView):
    """Inapokea webhook events kutoka TrivaPesa na kuthibitisha HMAC-SHA256 signature."""
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def post(self, request):
        sig_header = request.headers.get("X-TrivaPesa-Signature") or request.headers.get("X-TrivaPay-Signature") or ""
        if settings.TRIVAPESA_WEBHOOK_SECRET:
            if not _verify_trivapesa_signature(request.body, sig_header, settings.TRIVAPESA_WEBHOOK_SECRET):
                return Response({"detail": "Invalid webhook signature."}, status=status.HTTP_401_UNAUTHORIZED)

        try:
            payload = json.loads(request.body.decode("utf-8")) if request.body else {}
        except ValueError:
            return Response({"detail": "Invalid JSON payload."}, status=status.HTTP_400_BAD_REQUEST)

        event_name = str(payload.get("event", "")).lower()
        data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
        tx_status = str(data.get("status", "")).upper()
        reference = data.get("reference") or ""
        external_id = data.get("external_id") or ""

        payment = None
        if reference:
            payment = RentPayment.objects.filter(reference_code=reference).first()
        if not payment and external_id:
            payment = RentPayment.objects.filter(reference_code=external_id).first()

        if payment and (event_name == "collection.success" or tx_status == "SUCCESS"):
            _mark_payment_confirmed(payment, actor=None, external_ref=reference or payment.reference_code)

        return Response({"received": True, "event": event_name}, status=status.HTTP_200_OK)


class ConfirmPaymentView(APIView):
    """Landlord (au Admin) anathibitisha malipo na kutoa risiti rasmi ya MVP."""
    def post(self, request, pk):
        payment = get_object_or_404(RentPayment.objects.select_related("agreement"), pk=pk)
        user = request.user
        if user.role not in ["LANDLORD", "ADMIN"] or (user.role == "LANDLORD" and payment.agreement.landlord != user):
            log_audit(
                actor=user,
                action="PAYMENT_CONFIRM_ATTEMPT",
                entity_type="RentPayment",
                entity_id=payment.id,
                old_state=payment.status,
                new_state=payment.status,
                outcome="DENIED",
            )
            return Response({"detail": "Huna ruhusa ya kuthibitisha malipo haya."}, status=status.HTTP_403_FORBIDDEN)

        old_state = payment.status
        payment.status = RentPayment.Status.CONFIRMED
        payment.paid_at = timezone.now()
        payment.save(update_fields=["status", "paid_at"])

        log_audit(
            actor=user,
            action="PAYMENT_CONFIRMED_RECEIPT_ISSUED",
            entity_type="RentPayment",
            entity_id=payment.id,
            old_state=old_state,
            new_state=payment.status,
            outcome="SUCCESS",
            metadata={"receipt_number": payment.receipt_number, "amount_tzs": str(payment.amount_tzs)},
        )
        return Response(
            {
                "receipt": {
                    "receipt_number": payment.receipt_number,
                    "reference_code": payment.reference_code,
                    "amount_tzs": str(payment.amount_tzs),
                    "payment_method": payment.payment_method,
                    "paid_at": payment.paid_at,
                    "property_title": payment.agreement.property.title,
                    "tenant": payment.agreement.tenant.username,
                },
                "payment": RentPaymentSerializer(payment).data,
            }
        )