from django.urls import path
from .views import (
    IssueMockAccessGrantView,
    MyAccessGrantsView,
    MockUnlockDoorView,
    SmartAccessLogListView,
)

urlpatterns = [
    path("grants/", MyAccessGrantsView.as_view(), name="access-grants-list"),
    path("grants/issue-mock/", IssueMockAccessGrantView.as_view(), name="access-grant-issue-mock"),
    path("grants/<uuid:pk>/mock-unlock/", MockUnlockDoorView.as_view(), name="access-grant-mock-unlock"),
    path("logs/", SmartAccessLogListView.as_view(), name="access-logs-list"),
]