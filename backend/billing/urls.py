from django.urls import path
from .views import (
    ConfirmPaymentView,
    MockPaymentInitiateView,
    RentPaymentListView,
    TrivaPesaCollectionView,
    TrivaPesaStatusCheckView,
    TrivaPesaWebhookView,
)

urlpatterns = [
    path("payments/", RentPaymentListView.as_view(), name="payments-list"),
    path("payments/mock-initiate/", MockPaymentInitiateView.as_view(), name="mock-payment-initiate"),
    path("payments/<uuid:pk>/confirm/", ConfirmPaymentView.as_view(), name="payment-confirm"),
    path("trivapesa/collect/", TrivaPesaCollectionView.as_view(), name="trivapesa-collect"),
    path("trivapesa/payments/<uuid:pk>/verify/", TrivaPesaStatusCheckView.as_view(), name="trivapesa-verify"),
    path("trivapesa/webhook/", TrivaPesaWebhookView.as_view(), name="trivapesa-webhook"),
]