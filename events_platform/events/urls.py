from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import EventViewSet, UpcomingEnrollmentsView, PastEnrollmentsView

router = DefaultRouter()
router.register(r'events', EventViewSet, basename='event')

urlpatterns = [
    path('', include(router.urls)),
    path('enrollments/upcoming/', UpcomingEnrollmentsView.as_view(), name='upcoming-enrollments'),
    path('enrollments/past/', PastEnrollmentsView.as_view(), name='past-enrollments'),
]

