from django.urls import path
from .views import (
    PropertyListCreateView,
    PropertyDetailView,
    PropertyMediaUploadView,
    PropertySubmitForReviewView,
    AdminPropertyDecisionView,
)

urlpatterns = [
    path("", PropertyListCreateView.as_view(), name="property-list-create"),
    path("<uuid:pk>/", PropertyDetailView.as_view(), name="property-detail"),
    path("<uuid:pk>/media/", PropertyMediaUploadView.as_view(), name="property-media-upload"),
    path("<uuid:pk>/submit-review/", PropertySubmitForReviewView.as_view(), name="property-submit-review"),
    path("<uuid:pk>/admin-decision/", AdminPropertyDecisionView.as_view(), name="admin-property-decision"),
]