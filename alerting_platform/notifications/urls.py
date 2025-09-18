from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AlertViewSet, MyAlertsView, ReadAlertView, SnoozeAlertView

router = DefaultRouter()
router.register(r'alerts', AlertViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('my-alerts/', MyAlertsView.as_view(), name='my-alerts'),
    path('my-alerts/<int:pk>/read/', ReadAlertView.as_view(), name='read-alert'),
    path('my-alerts/<int:pk>/snooze/', SnoozeAlertView.as_view(), name='snooze-alert'),
]