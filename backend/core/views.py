from rest_framework import generics, permissions
from .models import AuditLog
from .permissions import IsAdmin
from .serializers import AuditLogSerializer, RegisterSerializer, UserProfileSerializer
from .services import log_audit


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def perform_create(self, serializer):
        user = serializer.save()
        log_audit(
            actor=user,
            action="USER_REGISTERED",
            entity_type="User",
            entity_id=user.id,
            new_state=user.role,
            outcome="SUCCESS",
            metadata={"username": user.username, "phone_number": user.phone_number},
        )


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer

    def get_object(self):
        return self.request.user


class AuditLogListView(generics.ListAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [IsAdmin]

    def get_queryset(self):
        qs = AuditLog.objects.select_related("actor").all()
        entity_type = self.request.query_params.get("entity_type")
        action = self.request.query_params.get("action")
        if entity_type:
            qs = qs.filter(entity_type=entity_type)
        if action:
            qs = qs.filter(action=action)
        return qs