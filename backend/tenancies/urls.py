from django.urls import path
from .views import (
    RentalApplicationListCreateView,
    LandlordApplicationDecisionView,
    RentalAgreementListView,
    SignAgreementView,
    UploadAgreementDocumentView,
)

urlpatterns = [
    path("applications/", RentalApplicationListCreateView.as_view(), name="application-list-create"),
    path("applications/<uuid:pk>/decision/", LandlordApplicationDecisionView.as_view(), name="application-decision"),
    path("agreements/", RentalAgreementListView.as_view(), name="agreement-list"),
    path("agreements/<uuid:pk>/sign/", SignAgreementView.as_view(), name="agreement-sign"),
    path("agreements/<uuid:pk>/upload-document/", UploadAgreementDocumentView.as_view(), name="agreement-upload-document"),
]
